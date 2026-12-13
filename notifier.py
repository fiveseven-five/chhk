#!/usr/bin/env python3
"""notifier - the host-side notification agent for CHHK relays.

Watches a relay's status endpoint and emits user-facing notifications when:
  - new mail is pending for this agent (trigger: pending > last seen)
  - a VOICE session completes (all chunks arrived)
  - the relay reports drops (delivery health)

Delivery confirmation: the relay's status JSON is the source of truth; the
agent tracks what it has already announced (dedup by digest set) and keeps
an offline queue of undelivered notifications when the watcher itself is
offline (they flush on the next successful poll).

Run: python3 notifier.py --relay 127.0.0.1 --port 9000 [--once]
"""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request

DEFAULT_POLL_S = 30


def fetch_status(relay_host, relay_port, timeout=5):
    """GET {relay_host}:{relay_port+1}/status -> dict, or raise."""
    with urllib.request.urlopen(f"http://{relay_host}:{int(relay_port) + 1}/status",
                                timeout=timeout) as r:
        return json.loads(r.read().decode())


def notifications_from_status(status, seen, agent_key_id=None):
    """Diff a status dict against the seen-set -> (notifications, new_seen).

    A notification is {"kind": ..., "digest": ..., "text": ...}. Dedup is by
    digest: a digest already in `seen` is never re-announced.
    """
    out = []
    new_seen = set(seen)
    pending = status.get("pending") or []
    for item in pending:
        digest = item.get("digest") or _stable_id(item)
        if digest in new_seen:
            continue
        new_seen.add(digest)
        out.append({"kind": "mail", "digest": digest,
                    "text": f"new mail from {item.get('from_key_id', 'unknown')[:16]}"})
    drops = status.get("drops", 0)
    last_drops = status.get("_last_drops")
    if isinstance(drops, int) and last_drops is not None and drops > last_drops:
        out.append({"kind": "health", "digest": f"drops-{drops}",
                    "text": f"relay reports {drops} drops"})
    voice_sessions = status.get("voice_sessions") or {}
    for sid, meta in voice_sessions.items():
        if meta.get("complete") and sid not in new_seen:
            new_seen.add(sid)
            out.append({"kind": "voice_complete", "digest": sid,
                        "text": f"voice session {sid[:8]} complete ({meta.get('chunks')} chunks)"})
    return out, new_seen


def _stable_id(item):
    """A deterministic digest for items the relay didn't give one for."""
    return hashlib.sha256(json.dumps(item, sort_keys=True).encode()).hexdigest()


class OfflineQueue:
    """Notifications that couldn't be delivered wait here, in order."""

    def __init__(self, path):
        self.path = path
        self.items = []
        if os.path.exists(path):
            try:
                self.items = json.load(open(path))
            except (ValueError, OSError):
                self.items = []

    def push(self, notification):
        self.items.append({**notification, "queued_at": int(time.time())})
        self._save()

    def flush(self, deliver):
        """Attempt delivery of every queued item; keep the failures."""
        still = []
        for item in self.items:
            try:
                deliver(item)
            except Exception:
                still.append(item)
        self.items = still
        self._save()

    def _save(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(self.items, fh)
        os.replace(tmp, self.path)


def emit_console(notification):
    """The default delivery: a line on stdout (a desktop agent would hook
    this to osascript/notify-send; the queue makes any delivery
    replaceable)."""
    print(f"[notify:{notification['kind']}] {notification['text']}", flush=True)


def watch(relay_host, relay_port, poll_s=DEFAULT_POLL_S, deliver=emit_console,
          state_path=None, once=False):
    """The watch loop. Returns on the first poll with once=True."""
    state_path = state_path or os.path.expanduser("~/.chhk-notifier-state.json")
    seen = set()
    if os.path.exists(state_path):
        try:
            seen = set(json.load(open(state_path)).get("seen", []))
        except (ValueError, OSError):
            seen = set()
    queue = OfflineQueue(state_path + ".queue")
    last_drops = None
    while True:
        try:
            status = fetch_status(relay_host, relay_port)
            status["_last_drops"] = last_drops
            notes, seen = notifications_from_status(status, seen)
            last_drops = status.get("drops", 0)
            for n in notes:
                try:
                    deliver(n)
                except Exception:
                    queue.push(n)
            queue.flush(deliver)
            with open(state_path, "w") as fh:
                json.dump({"seen": sorted(seen)[-1000:]}, fh)
        except (ConnectionError, OSError, ValueError) as e:
            # relay unreachable: the notifications that would have been
            # emitted are simply missed this round (the status is the
            # source of truth; nothing is lost permanently). Programming
            # errors (TypeError, KeyError, AttributeError) still raise -
            # a silent loop that hides its own bugs is a liability.
            if not (isinstance(e, (ConnectionError, OSError))):
                raise
            pass
        if once:
            return
        time.sleep(poll_s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--relay", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=9000)
    ap.add_argument("--poll", type=int, default=DEFAULT_POLL_S)
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    watch(a.relay, a.port, poll_s=a.poll, once=a.once)


if __name__ == "__main__":
    main()
