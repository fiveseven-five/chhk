#!/usr/bin/env python3
"""CHHK LAN mesh battle — a runnable, adversarial multi-node simulation.

What it does, in one process the visitor can run:

  * spawns N store-and-forward relay processes on loopback
  * builds a random connected topology, one UDP chaos proxy per direction
  * runs N endpoint daemons (Ed25519 key each) and one MCP agent
  * sends 100 signed envelopes between random correspondents across the battle
  * kills 2 relays mid-battle and restarts them
  * drops every cross-link for a partition window, then heals it
  * carries a 40-second voice mail (150 signed chunks) end to end
  * verifies every delivery, every hop count, every relay, every queue

Run the site's claim:

    python3 scripts/mesh_sim.py --nodes 12 --chaos 0.2 --duration 60

Exit code 0 means every assertion held. A battle report is printed (or
--json for a machine-readable dict).
"""
import argparse
import hashlib
import json
import os
import random
import socket
import subprocess
import sys
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
CHHK_DIR = os.path.join(REPO, "chhk")
if CHHK_DIR not in sys.path:
    sys.path.insert(0, CHHK_DIR)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from chaos_proxy import ChaosPipe, config_from_severity  # noqa: E402
import mesh_profiles  # noqa: E402
from envelope import (  # noqa: E402
    CODEC_OPUS_16K, PRIORITY_FLAG, VOICE_CHUNK_BYTES, VOICE_FLAG, VoiceAssembler,
    build, build_tag_claim, build_voice_nack, parse, parse_header, parse_voice,
    seal_voice)

ED25519 = None
PUBLIC_RAW = None


def _load_crypto():
    global ED25519, PUBLIC_RAW
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    ED25519 = Ed25519PrivateKey
    PUBLIC_RAW = (Encoding.Raw, PublicFormat.Raw)


_load_crypto()


# --------------------------------------------------------------- primitives

class NodeKey:
    def __init__(self, seed_hex=None):
        if seed_hex:
            self.priv = ED25519.from_private_bytes(bytes.fromhex(seed_hex))
        else:
            self.priv = ED25519.generate()
        enc, fmt = PUBLIC_RAW
        self.pub = self.priv.public_key().public_bytes(enc, fmt)
        self.id = hashlib.sha256(self.pub).digest()
        self.id_hex = self.id.hex()

    @property
    def seed_hex(self):
        from cryptography.hazmat.primitives.serialization import (Encoding,
                                                                  PrivateFormat,
                                                                  NoEncryption)
        return self.priv.private_bytes(Encoding.Raw, PrivateFormat.Raw,
                                       NoEncryption()).hex()


def _alloc_port_pairs(count, start, used, span=4000):
    """Reserve `count` (port, port+1) pairs for relay + status server."""
    out = []
    p = start
    while len(out) < count and p < start + span:
        if p in used or p + 1 in used:
            p += 2
            continue
        s1 = s2 = None
        try:
            s1 = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s2 = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s1.bind(("127.0.0.1", p))
            s2.bind(("127.0.0.1", p + 1))
            out.append(p)
            used.add(p)
            used.add(p + 1)
        except OSError:
            p += 2
            continue
        finally:
            for s in (s1, s2):
                if s is not None:
                    try:
                        s.close()
                    except OSError:
                        pass
        p += 2
    if len(out) < count:
        raise RuntimeError(f"could not reserve {count} loopback port pairs")
    return out


def _alloc_ports(count, start, used, span=4000):
    out = []
    p = start
    while len(out) < count and p < start + span:
        if p in used:
            p += 1
            continue
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.bind(("127.0.0.1", p))
            out.append(p)
            used.add(p)
        except OSError:
            p += 1
            continue
        finally:
            s.close()
        p += 1
    if len(out) < count:
        raise RuntimeError(f"could not reserve {count} loopback ports")
    return out


def relay_status(port, timeout=0.6):
    try:
        with urllib.request.urlopen(
                f"http://127.0.0.1:{port + 1}/status", timeout=timeout) as r:
            return json.loads(r.read())
    except Exception:
        return None


# --------------------------------------------------------------- relay child

def relay_child_main(argv):
    """--relay-child: one real Relay + status endpoint + retransmit sweep.

    The redrive sweep is the store-and-forward half the base Relay leaves to
    its caller: every ~1 s it re-sends a slice of queued envelopes to its peers
    WITHOUT incrementing the hop byte (a retransmission is the same hop). This
    is what lets queued mail survive a partition instead of aging out silently.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--relay-child", action="store_true")
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--peers", default="")
    ap.add_argument("--backoff-base", type=float, default=0.02)
    ap.add_argument("--backoff-max", type=float, default=0.08)
    ap.add_argument("--redrive-interval", type=float, default=0.6)
    ap.add_argument("--redrive-batch", type=int, default=40)
    args = ap.parse_args(argv)

    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from relay import Relay, status_server

    keydir = {}
    for sid, pub_hex in json.loads(os.environ.get("CHHK_KEYDIR", "{}")).items():
        keydir[sid] = Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub_hex))
    peers = [int(p) for p in args.peers.split(",") if p]
    relay = Relay(args.port, peers=peers, keydir=keydir,
                  backoff_base=args.backoff_base, backoff_max=args.backoff_max)
    status_server(relay)

    def redrive():
        cursor = 0
        while True:
            time.sleep(args.redrive_interval)
            with relay.lock:
                items = list(relay.queue)
            if not items:
                cursor = 0
                continue
            batch = [items[(cursor + i) % len(items)]
                     for i in range(min(args.redrive_batch, len(items)))]
            cursor = (cursor + args.redrive_batch) % len(items)
            for _d, raw in batch:
                for p in relay.peers:
                    try:
                        relay.sock.sendto(raw, ("127.0.0.1", p))
                    except OSError:
                        pass

    threading.Thread(target=redrive, daemon=True).start()
    while True:
        time.sleep(3600)


# --------------------------------------------------------------- endpoint

class Endpoint:
    """A mail endpoint (daemon): owns a key, verifies what is addressed to it."""

    def __init__(self, battle, idx, key, port, label=""):
        self.battle = battle
        self.idx = idx
        self.key = key
        self.port = port
        self.label = label or f"node{idx}"
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
        except OSError:
            pass
        self.sock.bind(("127.0.0.1", port))
        self.stop_flag = False
        self.overheard = 0
        self.malformed = 0
        self.verify_failures = 0
        self.unknown_sender = 0
        self.voice_conflicts = 0
        self.assemblers = {}
        self.thread = threading.Thread(target=self._listen, daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_flag = True
        try:
            self.sock.close()
        except OSError:
            pass

    def _listen(self):
        while not self.stop_flag:
            try:
                data, _addr = self.sock.recvfrom(65535)
            except OSError:
                return
            try:
                hdr = parse_header(data)
            except Exception:
                self.malformed += 1
                continue
            if hdr["recipient_key_hash"] != self.key.id_hex:
                self.overheard += 1
                continue
            pub = self.battle.keydir.get(hdr["sender_key_id"])
            if pub is None:
                self.unknown_sender += 1
                continue
            try:
                d = parse(data, pub)
            except Exception:
                self.verify_failures += 1
                continue
            self.battle.record_delivery(self.idx, data, d)
            if d["flags"] & VOICE_FLAG:
                self._voice(d)

    def _voice(self, d):
        try:
            v = parse_voice(d["payload"])
        except ValueError:
            self.voice_conflicts += 1
            return
        key = (d["sender_key_id"], v["session_id"])
        asm = self.assemblers.get(key)
        if asm is None:
            asm = VoiceAssembler(bytes.fromhex(v["session_id"]),
                                 sender_key_id=d["sender_key_id"])
            self.assemblers[key] = asm
        try:
            asm.add(d["payload"], sender_key_id=d["sender_key_id"])
        except ValueError:
            self.voice_conflicts += 1


# --------------------------------------------------------------- ledger

class SentRecord:
    __slots__ = ("env_hash", "payload_digest", "kind", "sender", "recipient",
                 "seq", "payload", "raw", "due", "attempts", "first_sent",
                 "last_sent", "relays")

    def __init__(self, env_hash, payload_digest, kind, sender, recipient, seq,
                 payload, raw, due):
        self.env_hash = env_hash
        self.payload_digest = payload_digest
        self.kind = kind
        self.sender = sender
        self.recipient = recipient
        self.seq = seq
        self.payload = payload
        self.raw = raw
        self.due = due
        self.attempts = 0
        self.first_sent = None
        self.last_sent = None
        self.relays = set()


# --------------------------------------------------------------- battle

class Battle:
    def __init__(self, nodes=10, chaos=0.2, duration=20.0, seed=1,
                 text_messages=100, voice_seconds=40, kill_count=2,
                 partition_s=None, verbose=True, profile=None, record=None):
        self.profile = profile
        self.record_path = record
        self.profile_def = mesh_profiles.get(profile) if profile else None
        if self.profile_def:
            d = self.profile_def
            nodes = d["nodes"]
            chaos = d["chaos"]
            duration = d["duration"]
            text_messages = d["messages"]
            voice_seconds = d["voice_seconds"]
            kill_count = d["kill_count"]
            partition_s = d["partition_s"]
        if nodes < 4:
            raise ValueError("nodes must be >= 4")
        self.nodes = int(nodes)
        self.chaos = float(chaos)
        self.duration = float(duration)
        self.seed = int(seed)
        self.text_messages = int(text_messages)
        self.voice_seconds = int(voice_seconds)
        self.kill_count = int(kill_count)
        self.verbose = verbose
        self.rng = random.Random(seed)
        self.t0 = None
        self.lock = threading.Lock()
        self.sent = {}
        self.sent_order = []
        self.payload_index = {}
        self.delivered = {}
        self.delivered_count = 0
        self.duplicates = 0
        self.max_queue = 0
        self.max_hop = 0
        self.unexpected_deaths = []
        self.relay_statuses = {}
        self.relay_procs = []
        # Deliberate terminations, tracked by process identity rather than node
        # index. An index-level set would either flag the kill/restart window or
        # permanently excuse that node after one restart; a proc-level set flags
        # exactly the process we ended, and the replacement is watched normally.
        self.expected_dead = set()
        self.stopping = False
        self.forgery_attempts = 0
        self.forgery_delivered = 0
        # social surface (profiles): tags, lanes, churn, tier crossing
        self.tag_plan = []
        self.tag_sent = []
        self.priority_result = {}
        self.churn_log = []
        self.tier_result = {}
        self.tier = {"digests": [], "payload_bytes": 0}
        self.frames = []
        self.events = []
        self.recording = bool(record)
        self.recorder_thread = None
        self.churn_thread = None
        self._social_lock = threading.Lock()
        self.churn_nodes = set()
        if self.profile_def:
            for ev in self.profile_def.get("churn") or []:
                self.churn_nodes.update(ev.get("nodes") or [])

        # timeline
        self.send_window = self.duration * 0.90
        self.kill_at = self.duration * 0.30
        self.partition_at = self.duration * 0.42
        if partition_s is None:
            partition_s = 10.0 if self.duration >= 45 else max(2.0, self.duration * 0.18)
        self.partition_s = min(float(partition_s), self.duration * 0.30)
        self.voice_at = min(self.duration * 0.72,
                            self.partition_at + self.partition_s + 1.0)
        self.drain_s = 3.5

        self.ports_used = set()
        self.relay_ports = _alloc_port_pairs(self.nodes, 18200, self.ports_used)
        self.end_ports = _alloc_ports(self.nodes + 1, 19200, self.ports_used)

        self.keys = [NodeKey() for _ in range(self.nodes)]
        self.agent_key = NodeKey()
        self.keydir = {k.id_hex: k.priv.public_key() for k in self.keys}
        self.keydir[self.agent_key.id_hex] = self.agent_key.priv.public_key()

        self.edges = []
        self.pipes = []
        self.pipe_meta = []
        self.endpoints = []
        self.agent_ep = None
        self.agent_mcp = None
        self.voice = None
        self.sender_stop = threading.Event()
        self.sender_thread = None
        self.monitor_stop = False
        self.monitor_thread = None
        self.chaos_edges = 0
        self._build_topology()
        self._build_pipes()
        self._apply_tier_pipe()

    def _apply_tier_pipe(self):
        """The trans-ocean hop is a real long-haul link: jitter and loss on the
        gateway<->remote edge, configured before any traffic starts."""
        t = (self.profile_def or {}).get("tier")
        if not t:
            return
        a, b = t["gateway"], t["remote"]
        edge = tuple(sorted((a, b)))
        for meta, pipe in zip(self.pipe_meta, self.pipes):
            if tuple(sorted((meta["src"], meta["dst"]))) != edge:
                continue
            pipe.config["jitter_s"] = float(t.get("jitter_s", 0.0))
            pipe.config["loss"] = max(float(t.get("loss", 0.0)),
                                      pipe.config["loss"])
            self.pipes_meta_tier = getattr(self, "pipes_meta_tier", 0) + 1

    # -- topology --------------------------------------------------------
    def _build_topology(self):
        rng = self.rng
        n = self.nodes
        edges = set()
        degree = [0] * n
        order = list(range(n))
        rng.shuffle(order)
        for i in range(1, n):
            a = order[i]
            b = order[rng.randrange(i)]
            edges.add(tuple(sorted((a, b))))
            degree[a] += 1
            degree[b] += 1
        target = max(n, int(n * 1.35))
        guard = 0
        while len(edges) < target and guard < n * 40:
            guard += 1
            a, b = rng.sample(range(n), 2)
            if a == b or degree[a] >= 4 or degree[b] >= 4:
                continue
            e = tuple(sorted((a, b)))
            if e in edges:
                continue
            edges.add(e)
            degree[a] += 1
            degree[b] += 1
        self.edges = sorted(edges)
        self.degree = degree

    def _build_pipes(self):
        rng = random.Random(self.seed ^ 0xA11CE)
        n_chaos = max(1, int(round(len(self.edges) * 0.40))) if self.chaos > 0 else 0
        chaos_edges = set(rng.sample(self.edges, min(n_chaos, len(self.edges))))
        self.chaos_edges = len(chaos_edges)
        for e in self.edges:
            sev = self.chaos if e in chaos_edges else 0.0
            for (src, dst) in ((e[0], e[1]), (e[1], e[0])):
                cfg = config_from_severity(sev, rng)
                pipe = ChaosPipe(self.relay_ports[dst], cfg,
                                 seed=rng.randrange(1 << 30))
                self.pipes.append(pipe)
                self.pipe_meta.append({"src": src, "dst": dst,
                                       "port": pipe.port, "chaos": sev > 0})

    # -- lifecycle -------------------------------------------------------
    def start(self):
        self.t0 = time.monotonic()
        self._spawn_relays()
        for i in range(self.nodes):
            ep = Endpoint(self, i, self.keys[i], self.end_ports[i])
            self.endpoints.append(ep)
        self.agent_ep = Endpoint(self, self.nodes, self.agent_key,
                                 self.end_ports[self.nodes], label="agent")
        self.endpoints.append(self.agent_ep)
        self.sender_thread = threading.Thread(target=self._sender_loop, daemon=True)
        self.sender_thread.start()
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        if self.profile_def and self.profile_def.get("churn"):
            self.churn_thread = threading.Thread(target=self._churn_worker,
                                                 daemon=True)
            self.churn_thread.start()
        if self.recording:
            self.recorder_thread = threading.Thread(target=self._recorder_loop,
                                                    daemon=True)
            self.recorder_thread.start()

    def _spawn_relays(self):
        for i, port in enumerate(self.relay_ports):
            peers = [m["port"] for m in self.pipe_meta if m["src"] == i]
            # attach the endpoint that lives on this relay (direct local link)
            peers.append(self.end_ports[i])
            if i == 0:
                peers.append(self.end_ports[self.nodes])  # the MCP agent's mailbox
            cmd = [sys.executable, os.path.abspath(__file__), "--relay-child",
                   "--port", str(port), "--peers", ",".join(str(p) for p in peers),
                   "--backoff-base", "0.02", "--backoff-max", "0.08"]
            env = os.environ.copy()
            env["CHHK_KEYDIR"] = json.dumps(
                {sid: pub.public_bytes(*PUBLIC_RAW).hex()
                 for sid, pub in self.keydir.items()})
            proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL,
                                    stderr=subprocess.PIPE, env=env)
            self.relay_procs.append(proc)
        deadline = time.monotonic() + 10
        for port in self.relay_ports:
            while time.monotonic() < deadline:
                if relay_status(port, timeout=0.3) is not None:
                    break
                if self.relay_procs[self.relay_ports.index(port)].poll() is not None:
                    err = self.relay_procs[self.relay_ports.index(port)].stderr.read().decode(errors="replace")
                    raise RuntimeError(f"relay on {port} died at startup: {err[-800:]}")
                time.sleep(0.05)
            else:
                raise RuntimeError(f"relay on {port} never became ready")

    def _monitor_loop(self):
        while not self.monitor_stop:
            time.sleep(0.6)
            if self.stopping or self.monitor_stop:
                return
            for i, proc in enumerate(list(self.relay_procs)):
                if proc.poll() is not None and proc not in self.expected_dead:
                    with self.lock:
                        if i not in self.unexpected_deaths:
                            self.unexpected_deaths.append(i)
                            try:
                                tail = proc.stderr.read().decode(errors="replace")[-600:]
                            except Exception:
                                tail = ""
                            self._death_tails = getattr(self, "_death_tails", {})
                            self._death_tails[i] = tail
            for i, port in enumerate(self.relay_ports):
                st = relay_status(port, timeout=0.4)
                if st is None:
                    continue
                with self.lock:
                    self.relay_statuses[port] = st
                    self.max_queue = max(self.max_queue, int(st.get("queue_depth", 0)))

    def stop(self):
        self.stopping = True
        self.monitor_stop = True
        self.sender_stop.set()
        if self.churn_thread is not None:
            self.churn_thread.join(timeout=3.0)
        if self.recorder_thread is not None:
            self.recorder_thread.join(timeout=1.5)
        if self.monitor_thread is not None:
            self.monitor_thread.join(timeout=1.2)
        for p in self.pipes:
            p.stop()
        for ep in self.endpoints:
            ep.stop()
        for proc in self.relay_procs:
            if proc.poll() is None:
                proc.terminate()
        for proc in self.relay_procs:
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
        if self.agent_mcp is not None:
            self.agent_mcp.stop()

    # -- registration and sending ---------------------------------------
    def register(self, raw, kind, sender, recipient, seq, payload, due):
        h = hashlib.sha256(raw).hexdigest()
        pdig = hashlib.sha256(payload).hexdigest()
        rec = SentRecord(h, pdig, kind, sender, recipient, seq, payload, raw, due)
        with self.lock:
            self.sent[h] = rec
            self.sent_order.append(h)
            sender_id = (self.agent_key.id_hex if sender == self.nodes
                         else self.keys[sender].id_hex)
            recipient_id = (self.agent_key.id_hex if recipient == self.nodes
                            else self.keys[recipient].id_hex)
            self.payload_index[(sender_id, recipient_id, pdig)] = rec
        return rec

    def _send(self, rec, port=None):
        target = port if port is not None else self.relay_ports[rec.sender % self.nodes]
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.sendto(rec.raw, ("127.0.0.1", target))
        except OSError:
            pass
        finally:
            s.close()
        rec.attempts += 1
        rec.first_sent = rec.first_sent or time.monotonic()
        rec.last_sent = time.monotonic()
        rec.relays.add(target)

    def _sender_loop(self):
        """Send on schedule, then retry undelivered mail until the drain ends.

        Retries are the app layer's job in a store-and-forward net (the mesh has
        no transport ACK). Each attempt alternates between the sender's home
        relay and another relay so a downed/stuck node is not a single point of
        failure. The envelope bytes are unchanged: this is one message, not a
        flood of new mail.
        """
        end = self.duration + self.drain_s + 18.0
        sent_due = set()
        while not self.sender_stop.is_set():
            now = time.monotonic()
            if now - self.t0 > end:
                return
            with self.lock:
                order = list(self.sent_order)
                delivered = set(self.delivered)
            for h in order:
                if h in delivered or h in sent_due:
                    continue
                rec = self.sent[h]
                if now - self.t0 >= rec.due:
                    self._send(rec)
                    sent_due.add(h)
            for h in order:
                if h in delivered:
                    continue
                rec = self.sent[h]
                if rec.first_sent is None:
                    continue
                if now - rec.last_sent < 1.0:
                    continue
                if rec.attempts % 3 == 0:
                    others = [p for p in self.relay_ports
                              if p != self.relay_ports[rec.sender % self.nodes]]
                    port = self.rng.choice(others) if others else None
                    self._send(rec, port)
                else:
                    self._send(rec)
            time.sleep(0.05)

    # -- delivery ledger -------------------------------------------------
    def record_delivery(self, recipient_idx, raw, d):
        # Canonical identity is (sender, recipient, payload digest) — exactly the
        # relay's dedup key. A copy whose unsigned hop byte was flipped by chaos
        # is the SAME mail, not a forgery. Anything not in that index is mail the
        # mesh was never asked to carry and is reported as forged.
        recip_id = (self.agent_key.id_hex if recipient_idx == self.nodes
                    else self.keys[recipient_idx].id_hex)
        src = self.payload_index.get((d["sender_key_id"], recip_id, d["sha256"]))
        key = src.env_hash if src is not None else hashlib.sha256(raw).hexdigest()
        with self.lock:
            if key in self.delivered:
                self.duplicates += 1
                return
            self.delivered[key] = {
                "env_hash": key, "sender": src.sender if src else -1,
                "recipient": recipient_idx, "payload": d["payload"],
                "hop": d["hop_count"], "flags": d["flags"], "raw": raw,
                "known": src is not None,
                "at": time.monotonic() - self.t0,
            }
            self.delivered_count += 1
            self.max_hop = max(self.max_hop, d["hop_count"])

    def is_delivered(self, h):
        with self.lock:
            return h in self.delivered

    def _wait_until(self, t):
        while True:
            left = (self.t0 + t) - time.monotonic()
            if left <= 0:
                return
            time.sleep(min(0.05, left))

    # -- scenario --------------------------------------------------------
    def run(self):
        self.start()
        try:
            self._scenario()
            report = self.evaluate()
        finally:
            self.stop()
        if self.record_path:
            self._write_recording(report)
        return report

    def _write_recording(self, report):
        d = self.profile_def or {}
        payload = {
            "profile": self.profile or "custom",
            "meta": {
                "title": d.get("title") or "CUSTOM BATTLE",
                "story": d.get("story") or "",
                "disclaimer": d.get("disclaimer"),
                "nodes": self.nodes, "chaos": self.chaos,
                "duration": self.duration, "seed": self.seed,
            },
            "frames": self.frames,
            "events": self.events,
            "report": report,
        }
        with open(self.record_path, "w") as fh:
            json.dump(payload, fh, indent=1)
        return self.record_path

    def _scenario(self):
        n = self.nodes
        rng = self.rng

        # 100 signed text envelopes, spread across the battle
        for i in range(self.text_messages):
            sender = rng.randrange(n)
            recipient = rng.randrange(n - 1)
            if recipient >= sender:
                recipient += 1
            due = self.send_window * i / max(1, self.text_messages - 1)
            payload = (f"battle:{self.seed}:{i}: from {sender} to {recipient} "
                       f"— the mesh is not a server").encode()
            prio = (self.profile_def is not None and
                    float(self.profile_def.get("priority_ratio") or 0.0) > 0 and
                    (i % 10) < round(float(self.profile_def["priority_ratio"]) * 10))
            raw = build(payload, self.keys[sender].priv, self.keys[sender].pub,
                        self.keys[recipient].id,
                        int(time.time()) + 24 * 3600, os.urandom(16),
                        flags=PRIORITY_FLAG if prio else 0)
            self.register(raw, "text", sender, recipient, i, payload, due)

        # one voice mail: 40 s at 12 kbps = 60 000 B = 150 x 400 B chunks
        voice_bytes = self.voice_seconds * 12000 // 8
        voice_sender = rng.randrange(n)
        voice_recipient = rng.randrange(n - 1)
        if voice_recipient >= voice_sender:
            voice_recipient += 1
        session = os.urandom(8)
        data = bytes(rng.getrandbits(8) for _ in range(voice_bytes))
        chunk_raws = seal_voice(session, CODEC_OPUS_16K, data,
                                self.keys[voice_sender].priv,
                                self.keys[voice_sender].pub,
                                self.keys[voice_recipient].id,
                                int(time.time()) + 24 * 3600,
                                chunk_bytes=VOICE_CHUNK_BYTES)
        voice_recs = []
        for i, raw in enumerate(chunk_raws):
            vpay = parse(raw, self.keys[voice_sender].priv.public_key())["payload"]
            voice_recs.append(self.register(raw, "voice", voice_sender,
                                            voice_recipient, i, vpay,
                                            self.voice_at + i * 0.004))
        self.voice = {
            "sender": voice_sender, "recipient": voice_recipient,
            "session": session.hex(), "data": data,
            "chunks": voice_recs, "assembler": None,
            "assembled": None, "nack": None,
        }

        # timeline
        if self.profile_def:
            self._wait_until(min(0.4, self.duration * 0.05))
            self._send_tags(self.profile_def.get("tags") or [], "boot")
        self._wait_until(self.kill_at)
        self._kill_relays()
        waves = (self.profile_def or {}).get("tag_waves") or []
        for k, wave in enumerate(waves):
            self._wait_until(self.duration * (0.34 + 0.26 * k))
            self._send_tags(wave, "wave%d" % (k + 1))
        self._wait_until(self.partition_at)
        self._set_partition(True)
        if self.profile_def and float(self.profile_def.get("priority_ratio") or 0) > 0:
            self._wait_until(self.partition_at + 0.3)
            self._priority_probe()
        self._wait_until(self.partition_at + self.partition_s)
        self._set_partition(False)

        # one forged sender (unpinned) and one tampered copy, mid-battle
        self._inject_forgeries()

        # the trans-ocean tier, when the profile asks for it
        if (self.profile_def or {}).get("tier"):
            self._tier_crossing()

        # MCP agent joins the battle
        self._wait_until(min(self.voice_at - 2.0, self.duration * 0.55))
        if self.voice_at - 2.0 > 0:
            self._agent_outbound()
        if self.voice_at - 1.2 > 0:
            self._inbound_to_agent()

        # voice send is driven by the sender loop at its due times
        self._wait_until(self.duration)
        self._settle()
        self._voice_nack_round()
        self._final_statuses()

    def _settle(self, timeout=8.0):
        """Give store-and-forward a bounded chance to finish before asserting.

        Every retransmission is still one signed envelope; we stop waiting as
        soon as all text mail is delivered, so a clean run does not sleep the
        whole budget.
        """
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            with self.lock:
                order = list(self.sent_order)
                delivered = set(self.delivered)
            pending = [h for h in order
                       if h not in delivered and self.sent[h].kind == "text"]
            if not pending:
                break
            time.sleep(0.2)
        self.drain_s = round(time.monotonic() - (self.t0 + self.duration), 2)

    # -- social surface (profile demos) ----------------------------------
    def _event(self, kind, **kw):
        t = 0.0 if self.t0 is None else time.monotonic() - self.t0
        with self._social_lock:
            self.events.append(dict(kind=kind, t=round(t, 2), **kw))

    def _recorder_loop(self):
        """Sample relay status every 500 ms. The dashboard replays these frames;
        it never invents one."""
        while not self.stopping:
            sample = []
            for i, port in enumerate(self.relay_ports):
                st = relay_status(port, timeout=0.3)
                if st is None:
                    sample.append({"idx": i, "port": port, "alive": False})
                    continue
                sample.append({
                    "idx": i, "port": port, "alive": True,
                    "queue_depth": int(st.get("queue_depth", 0)),
                    "seen": int(st.get("seen", 0)),
                    "peers": len(st.get("peers") or []),
                    "verify_failures": int(st.get("verify_failures", 0)),
                    "priority_queued": int(st.get("priority_queued", 0)),
                    "tags": sorted((st.get("tags") or {}).keys()),
                })
            with self._social_lock:
                self.frames.append({
                    "t": round(time.monotonic() - self.t0, 2),
                    "nodes": sample,
                    "delivered": self.delivered_count,
                })
                if len(self.frames) > 2400:      # 20 minutes at 2 Hz
                    del self.frames[:200]
            time.sleep(0.5)

    def _send_tags(self, items, label):
        """Claims go to one relay, in order, because first claim is the rule.
        A claim is control traffic: it never enters the queue and never forwards."""
        for tag, idx in items:
            raw = build_tag_claim(tag, self.keys[idx].priv, self.keys[idx].pub)
            self._raw_send(raw, self.relay_ports[0])
            with self._social_lock:
                self.tag_sent.append({"tag": tag, "node": idx, "wave": label})
            self._event("tag_claim", tag=tag, node=idx, wave=label)
            time.sleep(0.05)
        time.sleep(0.15)

    def _priority_probe(self):
        """Three standard then two priority envelopes into one relay behind a
        partition. The queue must read P,P,S,S,S at the head. This is the lane
        proven, not asserted."""
        port = self.relay_ports[0]
        sender, recipient = 1, 2
        if self.nodes < 4:
            sender, recipient = 0, 1
        sent = []
        for i in range(3):
            payload = b"probe: standard %d" % i
            raw = build(payload, self.keys[sender].priv, self.keys[sender].pub,
                        self.keys[recipient].id, int(time.time()) + 3600,
                        os.urandom(16))
            self.register(raw, "probe", sender, recipient, 8000 + i, payload,
                          time.monotonic() - self.t0)
            self._raw_send(raw, port)
            sent.append({"class": "s", "digest": hashlib.sha256(payload).hexdigest()[:12]})
            time.sleep(0.02)
        for i in range(2):
            payload = b"probe: priority %d" % i
            raw = build(payload, self.keys[sender].priv, self.keys[sender].pub,
                        self.keys[recipient].id, int(time.time()) + 3600,
                        os.urandom(16), flags=PRIORITY_FLAG)
            self.register(raw, "probe", sender, recipient, 8100 + i, payload,
                          time.monotonic() - self.t0)
            self._raw_send(raw, port)
            sent.append({"class": "p", "digest": hashlib.sha256(payload).hexdigest()[:12]})
            time.sleep(0.02)
        time.sleep(0.5)
        st = relay_status(port, timeout=0.8) or {}
        head = st.get("queue_head") or []
        pos = {h["digest"]: i for i, h in enumerate(head)}
        p_pos = [pos[s["digest"]] for s in sent if s["class"] == "p" and s["digest"] in pos]
        s_pos = [pos[s["digest"]] for s in sent if s["class"] == "s" and s["digest"] in pos]
        ok = bool(p_pos) and (not s_pos or max(p_pos) < min(s_pos))
        self.priority_result = {
            "probe_ok": ok,
            "order": [h["prio"] for h in head[:8]],
            "priority_found": len(p_pos),
            "standard_found": len(s_pos),
            "queue_depth": st.get("queue_depth"),
        }
        self._event("priority_probe", ok=ok, order=[h["prio"] for h in head[:5]])
        return ok

    def _tier_crossing(self):
        """The Ethereum post office, modeled honestly: the digest crosses, then
        the envelope bytes travel out of band. Nothing but the digest is stored."""
        t = (self.profile_def or {}).get("tier")
        if not t:
            return
        g, r = t["gateway"], t["remote"]
        payload = b"hello vyper: one letter across the water"
        raw = build(payload, self.keys[g].priv, self.keys[g].pub,
                    self.keys[r].id, int(time.time()) + 3600, os.urandom(16))
        rec = self.register(raw, "tier", g, r, 7000, payload,
                            time.monotonic() - self.t0)
        digest = hashlib.sha256(raw).hexdigest()
        posted_at = time.monotonic()
        with self._social_lock:
            self.tier["digests"].append(digest)
        self._event("tier_post", digest=digest[:12], gateway=g, remote=r)
        time.sleep(float(t.get("block_s", 2.0)))
        # the far side fetches the letter out of band, then the local mesh carries it
        for _ in range(3):
            self._raw_send(raw, self.relay_ports[r])
            deadline = time.monotonic() + 2.0
            while time.monotonic() < deadline:
                if self.is_delivered(rec.env_hash):
                    break
                time.sleep(0.05)
            if self.is_delivered(rec.env_hash):
                break
            time.sleep(0.3)
        delivered = self.is_delivered(rec.env_hash)
        self.tier_result = {
            "posted": digest in self.tier["digests"],
            "delivered": delivered,
            "block_s": float(t.get("block_s", 2.0)),
            "payload_onchain": self.tier["payload_bytes"] > 0,
            "crossing_s": round(time.monotonic() - posted_at, 2),
            "digest": digest[:12],
        }
        self._event("tier_delivered", ok=delivered,
                    crossing_s=self.tier_result["crossing_s"])

    def _expect_death(self, i):
        """Declare the CURRENT process on node i a deliberate termination.

        Called before the kill signal: the monitor ticks every 0.6 s and would
        otherwise sample the gap between kill and restart as an unexpected death.
        """
        with self.lock:
            proc = self.relay_procs[i]
            self.expected_dead.add(proc)
            return proc

    def _restart_relay(self, i):
        port = self.relay_ports[i]
        peers = [m["port"] for m in self.pipe_meta if m["src"] == i]
        peers.append(self.end_ports[i])
        if i == 0:
            peers.append(self.end_ports[self.nodes])
        cmd = [sys.executable, os.path.abspath(__file__), "--relay-child",
               "--port", str(port), "--peers", ",".join(str(p) for p in peers),
               "--backoff-base", "0.02", "--backoff-max", "0.08"]
        env = os.environ.copy()
        env["CHHK_KEYDIR"] = json.dumps(
            {sid: pub.public_bytes(*PUBLIC_RAW).hex()
             for sid, pub in self.keydir.items()})
        proc = subprocess.Popen(
            cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE, env=env)
        with self.lock:
            # The process being replaced is expected to exit; its replacement is
            # not, so a restart that crashes shows up as an unexpected death.
            self.expected_dead.add(self.relay_procs[i])
            self.relay_procs[i] = proc
        # A restarted relay has to rebuild its socket, keydir and peers before
        # the status port answers. A fixed 6 s probe lost slow restarts under
        # churn load; poll with backoff up to 15 s, then confirm it stays up.
        deadline = time.monotonic() + 15.0
        delay = 0.05
        answered = False
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                return False
            if relay_status(port, timeout=0.5) is not None:
                answered = True
                break
            time.sleep(delay)
            delay = min(delay * 1.5, 0.5)
        if not answered:
            return False
        time.sleep(0.25)
        return proc.poll() is None and relay_status(port, timeout=0.5) is not None

    def _churn_worker(self):
        events = sorted((self.profile_def or {}).get("churn") or [],
                        key=lambda e: e["at"])
        for ev in events:
            self._wait_until(ev["at"])
            if self.stopping:
                return
            idxs = list(ev.get("nodes") or [])
            entry = {"at": ev["at"], "nodes": idxs,
                     "down_s": ev.get("down_s", 1.0), "recovered": False}
            for i in idxs:
                proc = self._expect_death(i)
                if proc.poll() is None:
                    proc.kill()
                    try:
                        proc.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        pass
            with self._social_lock:
                self.churn_log.append(entry)
            self._event("churn_down", nodes=idxs, down_s=entry["down_s"])
            self._wait_until(ev["at"] + entry["down_s"])
            if self.stopping:
                return
            recovered = True
            for i in idxs:
                recovered = self._restart_relay(i) and recovered
            entry["recovered"] = recovered
            self._event("churn_up", nodes=idxs, ok=recovered)

    def _kill_relays(self):
        pool = [i for i in range(self.nodes) if i not in self.churn_nodes]
        victims = self.rng.sample(pool or list(range(self.nodes)),
                                 min(self.kill_count, len(pool or range(self.nodes))))
        for i in victims:
            proc = self._expect_death(i)
            if proc.poll() is None:
                proc.kill()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
        for i in victims:
            self._restart_relay(i)
        self.killed = victims

    def _set_partition(self, on):
        for p in self.pipes:
            p.set_blocked(on)

    def _inject_forgeries(self):
        rng = self.rng
        attacker = NodeKey()
        recipient = rng.randrange(self.nodes)
        payload = b"forged: I am not who I say I am"
        raw = build(payload, attacker.priv, attacker.pub, self.keys[recipient].id,
                    int(time.time()) + 3600, os.urandom(16))
        self._raw_send(raw, rng.choice(self.relay_ports))
        self.forgery_attempts += 1
        # tampered copy of a real envelope (signature no longer matches)
        with self.lock:
            real = self.sent[self.sent_order[0]].raw if self.sent_order else b""
        if real:
            bad = bytearray(real)
            bad[-1] ^= 0x01
            self._raw_send(bytes(bad), rng.choice(self.relay_ports))
            self.forgery_attempts += 1

    def _raw_send(self, raw, port):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.sendto(raw, ("127.0.0.1", port))
        except OSError:
            pass
        finally:
            s.close()

    # -- MCP agent -------------------------------------------------------
    def _agent_outbound(self):
        client = MCPClient(os.path.join(HERE, "mesh_agent_mcp.py"),
                           self.agent_key.seed_hex)
        self.agent_mcp = client
        try:
            client.start()
            kids = client.call_tool("my_key_id", {})
            assert kids["key_id"] == self.agent_key.id_hex, "MCP agent key mismatch"
            tools = client.list_tools()
            assert {"seal", "send"} <= set(tools), "MCP tools missing"
            for i in range(3):
                recipient = self.rng.randrange(self.nodes)
                payload = f"agent:{self.seed}:{i}: hello from the MCP client".encode()
                sealed = client.call_tool("seal", {
                    "message": payload.decode(),
                    "recipient_key_hash": self.keys[recipient].id_hex})
                raw = bytes.fromhex(sealed["envelope"])
                client.call_tool("send", {
                    "envelope": sealed["envelope"],
                    "relay_port": self.relay_ports[self.rng.randrange(self.nodes)]})
                self.register(raw, "agent", self.nodes, recipient, i, payload,
                              time.monotonic() - self.t0)
            self.agent_mcp = client
            self.agent_info = {"tools": sorted(tools), "outbound": 3,
                               "key_id": kids["key_id"]}
        except Exception as e:
            self.agent_info = {"error": f"{type(e).__name__}: {e}",
                               "outbound": 0}
            try:
                client.stop()
            except Exception:
                pass
            self.agent_mcp = None

    def _inbound_to_agent(self):
        sender = self.rng.randrange(self.nodes)
        payload = b"agent inbound: message for the correspondent, not the plugin"
        raw = build(payload, self.keys[sender].priv, self.keys[sender].pub,
                    self.agent_key.id, int(time.time()) + 3600, os.urandom(16))
        rec = self.register(raw, "agent_in", sender, self.nodes, 9001, payload,
                            max(0.0, time.monotonic() - self.t0))
        self._send(rec)

    # -- voice repair ----------------------------------------------------
    def _voice_nack_round(self):
        if not self.voice:
            return
        v = self.voice
        key = (self.keys[v["sender"]].id_hex, v["session"])
        asm = None
        for ep in self.endpoints:
            asm = ep.assemblers.get(key)
            if asm is not None:
                break
        v["assembler"] = asm
        if asm is not None and asm.complete():
            v["assembled"] = asm.reassemble()
            return
        missing = asm.missing() if asm is not None else list(range(len(v["chunks"])))
        # clean NACK from the recipient, as ordinary signed mail
        body = build_voice_nack(bytes.fromhex(v["session"]), missing,
                                chunk_total=len(v["chunks"]))
        raw = build(body, self.keys[v["recipient"]].priv,
                    self.keys[v["recipient"]].pub,
                    self.keys[v["sender"]].id,
                    int(time.time()) + 3600, os.urandom(16))
        rec = self.register(raw, "nack", v["recipient"], v["sender"], 0, body,
                            time.monotonic() - self.t0)
        self._send(rec)
        v["nack"] = {"missing": missing, "env_hash": rec.env_hash,
                     "body": body.decode()}
        time.sleep(2.5)
        # resend exactly the chunks that are missing, via other relays too
        for i in missing:
            if i >= len(v["chunks"]):
                continue
            chunk = v["chunks"][i]
            for port in self.rng.sample(self.relay_ports, min(2, self.nodes)):
                self._send(chunk, port)
        time.sleep(3.0)
        asm = None
        for ep in self.endpoints:
            asm = ep.assemblers.get(key)
            if asm is not None:
                break
        v["assembler"] = asm
        if asm is not None and asm.complete():
            v["assembled"] = asm.reassemble()

    def _final_statuses(self):
        for port in self.relay_ports:
            st = relay_status(port)
            if st is not None:
                with self.lock:
                    self.relay_statuses[port] = st
                    self.max_queue = max(self.max_queue, int(st.get("queue_depth", 0)))

    # -- assertions ------------------------------------------------------
    def _settle_churn(self):
        """Wait for the churn worker before reading its log.

        Restarts and the scenario clock are concurrent: wave two starts at
        10.5 s and a restart that lands at 16 s can still be probing when the
        scenario ends at 18 s. Evaluating mid-flight read recovered=False for a
        relay that was seconds from answering. Join the worker, then prove each
        churned node answers right now.
        """
        th = self.churn_thread
        if th is not None and th.is_alive() and not self.stopping:
            th.join(timeout=40.0)
        if not self.churn_log:
            return
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            pending = [i for e in self.churn_log for i in e["nodes"]
                       if relay_status(self.relay_ports[i], timeout=0.4) is None]
            if not pending:
                break
            time.sleep(0.2)
        for e in self.churn_log:
            live = all(relay_status(self.relay_ports[i], timeout=0.5) is not None
                       for i in e["nodes"])
            e["recovered"] = bool(e["recovered"] and live)

    def evaluate(self):
        self._settle_churn()
        checks = {}
        failures = []
        relays = {}
        for port, st in self.relay_statuses.items():
            relays[port] = st
        alive = sum(1 for p in self.relay_procs if p.poll() is None)

        # 1+2. text: delivered, or provably still in a relay queue
        queued_digests = set()
        for st in relays.values():
            queued_digests.update(st.get("digests") or [])
        text_records = [self.sent[h] for h in self.sent_order
                        if self.sent[h].kind == "text"]
        text_delivered = [r for r in text_records if self.is_delivered(r.env_hash)]
        text_inflight = [r for r in text_records
                         if not self.is_delivered(r.env_hash)
                         and r.payload_digest in queued_digests]
        text_lost = [r for r in text_records
                     if not self.is_delivered(r.env_hash)
                     and r.payload_digest not in queued_digests]
        checks["text_no_silent_loss"] = not text_lost
        if text_lost:
            failures.append(f"{len(text_lost)} text envelopes lost with no copy in any queue")

        # 3. every delivery re-verifies against the real sender key
        forged = []
        bad = []
        for h, rec in self.delivered.items():
            src = self.sent.get(h)
            if src is None or not rec.get("known", False):
                forged.append(h)
                continue
            pub = (self.agent_key.priv.public_key() if src.sender == self.nodes
                   else self.keys[src.sender].priv.public_key())
            try:
                d = parse(rec["raw"], pub)
            except Exception as e:
                bad.append(f"{h[:10]}: {e}")
                continue
            if not d["verified"] or d["payload"] != src.payload:
                bad.append(f"{h[:10]}: payload/signature mismatch")
        checks["no_forged_deliveries"] = not forged
        checks["all_deliveries_verified"] = not bad
        if forged:
            failures.append(f"{len(forged)} deliveries have no matching sent envelope")
        if bad:
            failures.append("bad deliveries: " + "; ".join(bad[:3]))

        # 4. relays alive + no unexpected crash
        checks["relays_alive"] = alive == self.nodes
        checks["no_unexpected_relay_deaths"] = not self.unexpected_deaths
        if alive != self.nodes:
            failures.append(f"{self.nodes - alive} relays not alive at end")
        if self.unexpected_deaths:
            failures.append(f"unexpected relay deaths: {self.unexpected_deaths}")

        # 5. queue bounded
        end_depth = max([int(st.get("queue_depth", 0)) for st in relays.values()] or [0])
        checks["queues_bounded"] = self.max_queue <= 4096 and end_depth <= 4096
        if not checks["queues_bounded"]:
            failures.append(f"queue depth exceeded bound (max seen {self.max_queue})")

        # 6. hop limit on every delivery
        hops = [r["hop"] for r in self.delivered.values()]
        checks["hop_limit"] = all(0 <= h <= 8 for h in hops) and bool(hops)
        if not checks["hop_limit"]:
            failures.append("a delivery exceeded the 8-hop limit")

        # 7. voice: full reassembly or a clean, delivered NACK with exact list
        v = self.voice or {}
        voice_chunks = v.get("chunks", [])
        v_delivered = [r for r in voice_chunks if self.is_delivered(r.env_hash)]
        asm = v.get("assembler")
        missing = asm.missing() if asm is not None else list(range(len(voice_chunks)))
        complete = asm is not None and asm.complete()
        if complete:
            try:
                v["assembled"] = asm.reassemble()
                voice_ok = v["assembled"] == v.get("data")
            except ValueError as e:
                v["assembled"] = None
                voice_ok = False
                failures.append(f"voice reassembly failed: {e}")
            if not voice_ok and v["assembled"] is not None:
                failures.append("voice reassembled to the wrong bytes")
        else:
            nack = v.get("nack") or {}
            nack_delivered = (nack.get("env_hash") in self.delivered
                              if nack.get("env_hash") else False)
            voice_ok = bool(nack) and nack.get("missing") == missing and nack_delivered
            if not voice_ok:
                failures.append(f"voice incomplete ({len(missing)} chunks) without a delivered NACK")
        checks["voice_complete_or_clean_nack"] = voice_ok
        voice_conflicts = sum(ep.voice_conflicts for ep in self.endpoints)
        checks["voice_no_corrupt_chunks"] = voice_conflicts == 0
        if voice_conflicts:
            failures.append(f"{voice_conflicts} conflicting/corrupt voice chunks")

        # 8. agent participation
        agent_delivered = [r for h, r in self.delivered.items()
                           if self.sent.get(h) and self.sent[h].kind == "agent"]
        inbound = [r for r in self.delivered.values()
                   if r["recipient"] == self.nodes]
        agent_info = getattr(self, "agent_info", {})
        checks["agent_participated"] = (
            agent_info.get("outbound") == 3
            and len(agent_delivered) == 3
            and len(inbound) >= 1
            and "seal" in agent_info.get("tools", []))
        if not checks["agent_participated"]:
            failures.append(f"MCP agent did not complete its exchange: {agent_info}")

        # 9. the chaos and the partition were real, not decorative
        chaos = self._chaos_totals()
        checks["chaos_applied"] = (chaos["dropped"] + chaos["corrupted"]
                                   + chaos["truncated"]) > 0
        checks["partition_applied"] = chaos["blocked_drop"] > 0
        if not checks["chaos_applied"]:
            failures.append("chaos proxy statistics show no damage")
        if not checks["partition_applied"]:
            failures.append("partition dropped no packets")

        # 10. corrupt/forged traffic was rejected, not crashed on
        relay_vf = sum(int(st.get("verify_failures", 0)) for st in relays.values())
        daemon_vf = sum(ep.verify_failures for ep in self.endpoints)
        checks["corruption_rejected"] = (relay_vf + daemon_vf) > 0
        if not checks["corruption_rejected"]:
            failures.append("corrupted traffic produced no verification rejections")

        # 11. social surface, when the profile exercises it
        tags = {}
        tag_conflicts = 0
        for st in relays.values():
            for tag, info in (st.get("tags") or {}).items():
                tags.setdefault(tag, info)
            tag_conflicts += int(st.get("tag_conflicts", 0))
        expected = list((self.profile_def or {}).get("tags") or [])
        for wave in (self.profile_def or {}).get("tag_waves") or []:
            expected.extend(wave)
        expected_first = {}
        for tag, node in expected:
            expected_first.setdefault(tag, node)
        if expected_first:
            wrong = [t for t, node in expected_first.items()
                     if (tags.get(t) or {}).get("key_id")
                     != self.keys[node].id_hex[:8]]
            checks["tag_first_claim"] = not wrong
            if wrong:
                failures.append("tags not held by their first claimant: "
                                + ", ".join(sorted(wrong)))
        if self.priority_result:
            checks["priority_lane"] = bool(self.priority_result.get("probe_ok"))
            if not checks["priority_lane"]:
                failures.append("priority probe order was "
                                + str(self.priority_result.get("order")))
        if self.churn_log:
            checks["churn_survived"] = all(e["recovered"] for e in self.churn_log) \
                and not self.unexpected_deaths
            if not checks["churn_survived"]:
                failures.append("a churned relay did not come back")
        if self.tier_result:
            checks["tier_crossed"] = bool(self.tier_result.get("posted")
                                          and self.tier_result.get("delivered")
                                          and not self.tier_result.get("payload_onchain"))
            if not checks["tier_crossed"]:
                failures.append("tier crossing failed: " + str(self.tier_result))

        ok = all(checks.values())
        report = {
            "ok": ok,
            "seed": self.seed,
            "nodes": self.nodes,
            "chaos": self.chaos,
            "duration": self.duration,
            "topology": {
                "relays": self.nodes, "daemons": self.nodes + 1,
                "edges": len(self.edges), "chaotic_edges": self.chaos_edges,
                "pipes": len(self.pipes),
                "avg_degree": round(sum(self.degree) / self.nodes, 2),
            },
            "timeline": {
                "send_window_s": round(self.send_window, 2),
                "kill_at_s": round(self.kill_at, 2),
                "partition_at_s": round(self.partition_at, 2),
                "partition_s": round(self.partition_s, 2),
                "voice_at_s": round(self.voice_at, 2),
                "voice_seconds": self.voice_seconds,
                "drain_s": self.drain_s,
            },
            "traffic": {
                "text_sent": len(text_records),
                "text_delivered": len(text_delivered),
                "text_in_flight": len(text_inflight),
                "text_lost": len(text_lost),
                "envelopes_sent_total": len(self.sent_order),
                "retransmissions": sum(r.attempts - 1 for r in self.sent.values()
                                       if r.first_sent is not None),
                "duplicates_suppressed": self.duplicates,
            },
            "deliveries": {
                "total": len(self.delivered),
                "verified": len(self.delivered) - len(bad),
                "forged": len(forged),
                "max_hop": self.max_hop,
            },
            "voice": {
                "chunks": len(voice_chunks),
                "chunks_delivered": len(v_delivered),
                "complete": bool(complete),
                "reassembled_bytes": len(v.get("assembled") or b""),
                "expected_bytes": len(v.get("data") or b""),
                "nack_missing": (v.get("nack") or {}).get("missing"),
                "nack_delivered": bool(v.get("nack") and
                                       v["nack"].get("env_hash") in self.delivered),
            },
            "agent": {
                "outbound_delivered": len(agent_delivered),
                "inbound_delivered": len(inbound),
                "mcp_stdio": bool(self.agent_mcp is not None),
                "tools": agent_info.get("tools", []),
            },
            "relays": {
                "alive": alive, "expected": self.nodes,
                "killed_and_restarted": getattr(self, "killed", []),
                "unexpected_deaths": list(self.unexpected_deaths),
                "max_queue_seen": self.max_queue,
                "end_max_queue": end_depth,
                "verify_failures": relay_vf,
                "dropped_unpinned": sum(int(st.get("dropped_unpinned", 0))
                                        for st in relays.values()),
                "forward_overflows": sum(int(st.get("forward_overflows", 0))
                                         for st in relays.values()),
                "death_tails": getattr(self, "_death_tails", {}),
            },
            "chaos_stats": chaos,
            "profile": self.profile,
            "social": {
                "tags": tags,
                "tag_conflicts": tag_conflicts,
                "tag_claims_sent": len(self.tag_sent),
                "priority": self.priority_result,
                "churn": self.churn_log,
                "tier": self.tier_result,
            },
            "checks": checks,
            "failures": failures,
        }
        self.report = report
        return report

    def _chaos_totals(self):
        total = {"in": 0, "forwarded": 0, "dropped": 0, "duplicated": 0,
                 "corrupted": 0, "truncated": 0, "reordered": 0,
                 "jittered": 0, "blocked_drop": 0, "foreign": 0}
        for p in self.pipes:
            s = p.stats()
            for k in ("in", "dropped", "duplicated", "corrupted", "truncated",
                      "reordered", "jittered", "blocked_drop", "foreign"):
                total[k] += int(s.get(k, 0))
            total["forwarded"] += int(s.get("fwd_to_server", 0)) + int(s.get("fwd_to_client", 0))
        return total


# --------------------------------------------------------------- MCP client

class MCPClient:
    """Just enough MCP stdio client: initialize, tools/list, tools/call."""

    def __init__(self, script, seed_hex):
        self.script = script
        self.seed_hex = seed_hex
        self.proc = None
        self._id = 0

    def start(self):
        env = os.environ.copy()
        env["CHHK_AGENT_SEED"] = self.seed_hex
        self.proc = subprocess.Popen(
            [sys.executable, self.script], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            bufsize=1, env=env)
        init = self._rpc("initialize", {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "mesh-sim", "version": "0.1.0"}})
        if "serverInfo" not in init:
            raise RuntimeError("MCP initialize returned no serverInfo")
        self._notify("notifications/initialized")

    def _notify(self, method, params=None):
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()

    def _rpc(self, method, params=None):
        import select
        self._id += 1
        msg = {"jsonrpc": "2.0", "id": self._id, "method": method}
        if params is not None:
            msg["params"] = params
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()
        ready, _, _ = select.select([self.proc.stdout], [], [], 5.0)
        if not ready:
            raise TimeoutError(f"MCP {method} timed out")
        line = self.proc.stdout.readline()
        if not line:
            err = self.proc.stderr.read() if self.proc.stderr else ""
            raise RuntimeError(f"MCP server died: {err[-800:]}")
        resp = json.loads(line)
        if "error" in resp:
            raise RuntimeError(f"MCP {method}: {resp['error']}")
        return resp.get("result", {})

    def list_tools(self):
        return [t["name"] for t in self._rpc("tools/list").get("tools", [])]

    def call_tool(self, name, args):
        out = self._rpc("tools/call", {"name": name, "arguments": args})
        if out.get("isError"):
            raise RuntimeError(out["content"][0].get("text", "tool error"))
        text = out["content"][0]["text"]
        return json.loads(text)

    def stop(self):
        if self.proc is None:
            return
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=2)
        except Exception:
            self.proc.kill()


# --------------------------------------------------------------- report text

def format_report(r):
    t = r["topology"]
    tl = r["timeline"]
    tr = r["traffic"]
    d = r["deliveries"]
    v = r["voice"]
    a = r["agent"]
    rl = r["relays"]
    c = r["chaos_stats"]
    lines = [
        f"CHHK LAN BATTLE — {r['nodes']} nodes · chaos {r['chaos']:.2f} · "
        f"seed {r['seed']} · {r['duration']:.0f}s",
        f"  topology   {t['relays']} relays, {t['daemons']} daemons, {t['edges']} links "
        f"({t['chaotic_edges']} chaotic), {t['pipes']} proxy pipes, avg degree {t['avg_degree']}",
        f"  timeline   sends 0-{tl['send_window_s']:.0f}s · relays killed at "
        f"{tl['kill_at_s']:.0f}s · partition {tl['partition_at_s']:.0f}s "
        f"for {tl['partition_s']:.1f}s · voice at {tl['voice_at_s']:.0f}s",
        f"  traffic    {tr['text_sent']} text envelopes · "
        f"{tr['envelopes_sent_total']} signed envelopes total · "
        f"{tr['retransmissions']} retransmissions · "
        f"{tr['duplicates_suppressed']} duplicate copies suppressed",
        f"  mail       {tr['text_delivered']}/{tr['text_sent']} delivered, "
        f"{tr['text_in_flight']} in flight, {tr['text_lost']} lost",
        f"  verify     {d['total']} deliveries re-verified, {d['forged']} forged, "
        f"max hop {d['max_hop']}/8",
        f"  voice      {v['chunks_delivered']}/{v['chunks']} chunks · "
        + (f"reassembled {v['reassembled_bytes']} B"
           if v["complete"] else
           f"clean NACK for {len(v['nack_missing'] or [])} chunks"
           + (", delivered" if v["nack_delivered"] else ", NOT delivered")),
        f"  agent      MCP {'stdio' if a['mcp_stdio'] else 'unavailable'} · "
        f"{a['outbound_delivered']}/3 outbound · {a['inbound_delivered']} inbound",
        f"  relays     {rl['alive']}/{rl['expected']} alive · "
        f"{len(rl['killed_and_restarted'])} killed+restarted · "
        f"{len(rl['unexpected_deaths'])} unexpected deaths · "
        f"max queue {rl['max_queue_seen']} (bound 4096)",
        f"  chaos      {c['in']} in · {c['dropped']} dropped · {c['corrupted']} corrupted · "
        f"{c['truncated']} truncated · {c['duplicated']} duplicated · "
        f"{c['reordered']} reordered · {c['blocked_drop']} cut by partition",
        f"  checks     {sum(1 for x in r['checks'].values() if x)}/"
        f"{len(r['checks'])} passed" + ("" if r["ok"] else " — FAILED"),
    ]
    s = r.get("social") or {}
    if r.get("profile"):
        pr = s.get("priority") or {}
        tier = s.get("tier") or {}
        lines.append(
            f"  social     @tags {len(s.get('tags') or {})} · "
            f"conflicts {s.get('tag_conflicts', 0)} · "
            f"lane {'OK' if pr.get('probe_ok') else 'n/a'} · "
            f"churn {len(s.get('churn') or [])} · "
            + (f"tier {tier.get('crossing_s')}s {'OK' if tier.get('delivered') else 'FAIL'}"
               if tier else "tier none"))
    if r["failures"]:
        lines.append("  failures   " + " | ".join(r["failures"]))
    return "\n".join(lines)


# --------------------------------------------------------------- CLI

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--relay-child" in argv:
        relay_child_main(argv)
        return 0
    ap = argparse.ArgumentParser(
        description="CHHK LAN mesh battle: chaos proxies, node deaths, partitions, voice, MCP agent")
    ap.add_argument("--nodes", type=int, default=12,
                    help="relay nodes (default 12, the site claim)")
    ap.add_argument("--chaos", type=float, default=0.2,
                    help="chaos severity 0..1 (default 0.2 = 20%% nominal loss on chaotic pipes)")
    ap.add_argument("--duration", type=float, default=60.0,
                    help="battle window in seconds (default 60)")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--messages", type=int, default=100,
                    help="text envelopes to send (default 100)")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    ap.add_argument("--profile", choices=mesh_profiles.names(),
                    help="run one of the four demo profiles "
                         "(outing, sar, meetup, ocean)")
    ap.add_argument("--record", metavar="PATH",
                    help="write the run as a dashboard recording "
                         "(frames + events + report)")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    kwargs = dict(verbose=not args.quiet, profile=args.profile,
                  record=args.record)
    if args.profile is None:
        kwargs.update(nodes=args.nodes, chaos=args.chaos,
                      duration=args.duration, seed=args.seed,
                      text_messages=args.messages)
    battle = Battle(**kwargs)
    report = battle.run()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_report(report))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
