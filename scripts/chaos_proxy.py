"""A per-pipe UDP chaos proxy for CHHK mesh battle tests.

One ChaosPipe is one DIRECTIONAL link. You point a relay's peer list at the
proxy's listen port; the proxy forwards to the real relay and applies a
configurable amount of damage on the way through:

    loss      X% of datagrams are dropped
    dup       Y% are delivered twice
    reorder   held and released late, so ordering is not preserved
    truncate  the datagram is cut short
    jitter    every datagram is delayed by a random 0..N seconds
    corrupt   random bytes inside the datagram are flipped

Every pipe is bidirectional in practice: the first peer that speaks is the
"client", the configured target is the "server", and packets from either side
are forwarded to the other (with chaos applied in both directions). That lets a
single proxy sit in the middle of a relay-to-relay link without the relays
knowing it exists.

A pipe can also be BLOCKED, which drops everything in both directions: that is
how mesh_sim.py cuts a partition and heals it.

Pure stdlib: socket, threading, random, time, heapq. Standalone use:

    python3 scripts/chaos_proxy.py --listen 19000 --target 19002 --loss 0.2
"""
import argparse
import heapq
import random
import socket
import threading
import time
from collections import Counter

DEFAULTS = {
    "loss": 0.0,          # probability a datagram is dropped
    "dup": 0.0,           # probability of a second copy
    "reorder": 0.0,       # probability of a hold-and-release delay
    "reorder_hold_s": 0.10,
    "truncate": 0.0,      # probability of cutting the datagram short
    "corrupt": 0.0,       # probability of flipping bytes
    "corrupt_bytes": 3,   # max bytes flipped when corruption fires
    "jitter_s": 0.0,      # uniform extra delay on every datagram
}


def _config(config):
    c = dict(DEFAULTS)
    c.update(config or {})
    for k in ("loss", "dup", "reorder", "truncate", "corrupt"):
        v = float(c[k])
        if not 0.0 <= v <= 1.0:
            raise ValueError(f"{k} must be 0..1 (got {v})")
    for k in ("reorder_hold_s", "jitter_s"):
        if float(c[k]) < 0:
            raise ValueError(f"{k} must be >= 0")
    c["corrupt_bytes"] = max(1, int(c["corrupt_bytes"]))
    return c


def config_from_severity(severity, rng):
    """Translate one 0..1 severity dial into a randomized per-pipe recipe.

    The mix is deliberately asymmetric: loss dominates (the failure that
    actually costs mail), duplication/reordering/corruption are rarer, and
    jitter stays small enough that a 60 s battle is still watchable.
    """
    sev = max(0.0, min(1.0, float(severity)))
    if sev == 0.0:
        return _config({})
    return _config({
        "loss": min(0.45, sev * rng.uniform(0.50, 1.25)),
        "dup": min(0.15, sev * 0.15),
        "reorder": min(0.20, sev * 0.12),
        "reorder_hold_s": min(0.30, 0.04 + sev * 0.20),
        "truncate": min(0.08, sev * 0.05),
        "corrupt": min(0.08, sev * 0.06),
        "jitter_s": min(0.25, sev * 0.15),
    })


class _DelayedSender:
    """One thread per pipe that releases held/delayed datagrams on time.

    Using a single scheduler instead of a thread per packet matters: a voice
    mail is 150 datagrams and a 12-node battle is thousands of packets, so a
    thread-per-delay design melts the interpreter.
    """

    def __init__(self, sock):
        self.sock = sock
        self._heap = []
        self._cv = threading.Condition()
        self._seq = 0
        self._stop = False
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def put(self, delay, data, addr):
        with self._cv:
            self._seq += 1
            heapq.heappush(self._heap, (time.monotonic() + max(0.0, delay),
                                        self._seq, data, addr))
            self._cv.notify()

    def stop(self):
        with self._cv:
            self._stop = True
            self._cv.notify()

    def _run(self):
        while True:
            with self._cv:
                if self._stop and not self._heap:
                    return
                if not self._heap:
                    self._cv.wait(0.2)
                    continue
                due, seq, data, addr = self._heap[0]
                now = time.monotonic()
                if due > now:
                    self._cv.wait(min(0.2, due - now))
                    continue
                heapq.heappop(self._heap)
            try:
                self.sock.sendto(data, addr)
            except OSError:
                pass


class ChaosPipe:
    """A bidirectional UDP link with damage, blockable for partitions."""

    def __init__(self, target_port, config=None, host="127.0.0.1", seed=None,
                 bind_port=0):
        self.host = host
        self.target = (host, int(target_port))
        self.config = _config(config)
        self.rng = random.Random(seed)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 2 * 1024 * 1024)
        except OSError:
            pass
        self.sock.bind((host, int(bind_port)))
        self.port = self.sock.getsockname()[1]
        self.client = None
        self.blocked = False
        self._stop = False
        self._lock = threading.Lock()
        self._stats = Counter()
        self._delayed = _DelayedSender(self.sock)
        self.thread = threading.Thread(target=self._listen, daemon=True)
        self.thread.start()

    # -- control ---------------------------------------------------------
    def set_blocked(self, blocked):
        self.blocked = bool(blocked)

    def stop(self):
        self._stop = True
        self._delayed.stop()
        try:
            self.sock.close()
        except OSError:
            pass
        self.thread.join(timeout=1.0)

    def stats(self):
        with self._lock:
            return dict(self._stats)

    def _bump(self, key, n=1):
        with self._lock:
            self._stats[key] += n

    # -- wire ------------------------------------------------------------
    def _listen(self):
        while not self._stop:
            try:
                data, addr = self.sock.recvfrom(65535)
            except OSError:
                return
            if not data:
                continue
            self._bump("in")
            if self.blocked:
                self._bump("blocked_drop")
                continue
            self._route(data, addr)

    def _route(self, data, addr):
        if addr == self.target:
            with self._lock:
                peer = self.client
            direction = "to_client"
        else:
            with self._lock:
                if self.client is None:
                    self.client = addr
                elif addr != self.client:
                    # A second speaker on a dedicated pipe: treat it as noise.
                    self._stats["foreign"] += 1
                    return
                peer = self.target
            direction = "to_server"
        if peer is None:
            self._bump("no_peer")
            return
        self._emit(data, peer, direction)

    def _emit(self, data, peer, direction):
        c = self.config
        r = self.rng
        self._bump("fwd_" + direction)

        if r.random() < c["loss"]:
            self._bump("dropped")
            return

        wire = data
        if r.random() < c["truncate"] and len(wire) > 2:
            keep = r.randint(1, len(wire) - 1)
            wire = wire[:keep]
            self._bump("truncated")
        if r.random() < c["corrupt"] and len(wire) > 1:
            b = bytearray(wire)
            for _ in range(r.randint(1, c["corrupt_bytes"])):
                i = r.randrange(len(b))
                b[i] ^= (1 << r.randrange(8))
            wire = bytes(b)
            self._bump("corrupted")

        base_delay = 0.0
        if c["jitter_s"] > 0:
            base_delay = r.uniform(0.0, c["jitter_s"])
            if base_delay > 0:
                self._bump("jittered")

        if r.random() < c["reorder"]:
            base_delay += r.uniform(0.005, c["reorder_hold_s"])
            self._bump("reordered")

        copies = 1
        if r.random() < c["dup"]:
            copies = 2
            self._bump("duplicated")

        if base_delay > 0:
            for _ in range(copies):
                self._delayed.put(base_delay, wire, peer)
            return
        for i in range(copies):
            if i == 1:
                # a duplicate is not simultaneous: a tiny gap makes it a real
                # retransmission rather than a frame the kernel coalesces
                self._delayed.put(r.uniform(0.002, 0.02), wire, peer)
            else:
                try:
                    self.sock.sendto(wire, peer)
                except OSError:
                    pass


def main(argv=None):
    ap = argparse.ArgumentParser(description="CHHK per-pipe UDP chaos proxy")
    ap.add_argument("--listen", type=int, default=0, help="listen port (0 = pick)")
    ap.add_argument("--target", type=int, required=True, help="target UDP port")
    ap.add_argument("--loss", type=float, default=0.0)
    ap.add_argument("--dup", type=float, default=0.0)
    ap.add_argument("--reorder", type=float, default=0.0)
    ap.add_argument("--truncate", type=float, default=0.0)
    ap.add_argument("--corrupt", type=float, default=0.0)
    ap.add_argument("--jitter", type=float, default=0.0, dest="jitter_s")
    args = ap.parse_args(argv)
    pipe = ChaosPipe(args.target, {
        "loss": args.loss, "dup": args.dup, "reorder": args.reorder,
        "truncate": args.truncate, "corrupt": args.corrupt,
        "jitter_s": args.jitter_s,
    }, bind_port=args.listen)
    print(f"chaos pipe :{pipe.port} -> :{args.target} "
          f"loss={args.loss} dup={args.dup} corrupt={args.corrupt}")
    try:
        while True:
            time.sleep(1.0)
            print(pipe.stats())
    except KeyboardInterrupt:
        pipe.stop()


if __name__ == "__main__":
    main()
