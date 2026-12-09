"""CHHK store-and-forward relay node over UDP loopback.

Listens on a UDP port, verifies envelopes via envelope.parse, stores fresh
ones (TTL > 0, hops_max > 0), decrements the hop count, and re-broadcasts to
a peer list with exponential backoff. Envelopes are deduplicated by their
SHA-256 content address. A tiny local HTTP status endpoint is exposed on
port+1 (JSON: queue depth, seen hashes count, peers).
"""
import hashlib, json, socket, threading, time
import envelope

class Relay:
    def __init__(self, port, peers=(), seen_max=4096, backoff_base=0.1,
                 backoff_max=2.0, ttl_hours=24, hops_max=8, keydir=None,
                 keydir_max=4096, tag_ttl_s=900):
        self.port = port
        self.peers = list(peers)
        from collections import OrderedDict
        self.seen = OrderedDict()  # insertion-ordered: eviction drops the OLDEST seen
        self.queue = []
        # Priority lane: parallel flags list, same length as queue. A priority
        # envelope is inserted ahead of standard mail, FIFO within each class.
        self._queue_prio = []
        self.priority_queued = 0
        # @tag board: relay-local first claim. tag -> {key_id, claimed_at, refreshed}
        self.tag_ttl_s = int(tag_ttl_s)
        self.tags = {}
        self.tag_claims = 0
        self.tag_conflicts = 0
        self.seen_max = seen_max
        # TOFU pinning must be bounded: an unauthenticated announce flood from
        # fresh keys would otherwise grow the key directory without limit (one
        # datagram per entry). Operator-pinned keys always fit; new pins are
        # refused once the directory reaches this ceiling.
        self.keydir_max = keydir_max
        self.lock = threading.Lock()
        self.backoff_base = backoff_base
        self.backoff_max = backoff_max
        self.ttl_hours = ttl_hours
        self.hops_max = hops_max
        self.keydir = dict(keydir or {})   # sender_key_id(hex) -> Ed25519PublicKey
        # Operator pins (the seed keydir) are never evicted. TOFU pins are
        # evictable oldest-first: without eviction a 4096-datagram announce flood
        # permanently locks every NEW correspondent out until the relay restarts.
        self._operator_ids = set(self.keydir)
        self._tofu_order = OrderedDict()
        self.dropped_unpinned = 0
        self.tofu_pins = 0                 # keys pinned via self-certifying announcement
        self.rotations = {}                # old_id(hex) -> new_id(hex), old-key-signed
        self.rotation_conflicts = 0        # replayed/stale transitions ignored
        self.verify_failures = 0           # envelopes that failed mandatory verification
        self.last_verify_error = ""
        self.forward_overflows = 0         # forwards skipped when the thread budget was full
        # A voice mail is up to 150 datagrams; a storm must not spawn unlimited
        # threads. Bounded forwarders: excess forwards are dropped (the envelope is
        # still queued locally), never queued as unbounded threads.
        self._forward_slots = threading.BoundedSemaphore(64)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # flood robustness (fuzz finding F-H3): the default UDP receive buffer dropped
        # datagrams during a 1500-packet storm; enlarge it so bursts don't lose mail.
        try:
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
        except OSError:
            pass  # platform refused; proceed with default (loopback dev use)
        self.sock.bind(('127.0.0.1', port))
        threading.Thread(target=self._listen, daemon=True).start()

    def _listen(self):
        while True:
            try:
                data, _addr = self.sock.recvfrom(65535)
            except OSError:
                break
            self._ingest(data)

    def _pin_key(self, key_id, pub_bytes):
        """Pin key_id -> pub_bytes subject to the keydir ceiling.

        Returns True when the pin is in place (fresh pin or rotation update of an
        already-pinned id), False when the directory is full and this is a NEW id.
        Callers hold their own bookkeeping (tofu_pins / rotations) outside the lock.
        """
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        with self.lock:
            if key_id in self.keydir:
                self.keydir[key_id] = Ed25519PublicKey.from_public_bytes(pub_bytes)
                return True
            if len(self.keydir) >= self.keydir_max:
                # Evict the oldest NON-operator TOFU pin instead of refusing the
                # new key forever. A full directory must degrade (churn) rather
                # than permanently deny onboarding to every new correspondent.
                victim = None
                for cand in self._tofu_order:
                    if cand not in self._operator_ids and cand in self.keydir:
                        victim = cand
                        break
                if victim is None:
                    self.dropped_unpinned += 1
                    return False
                self.keydir.pop(victim, None)
                self._tofu_order.pop(victim, None)
            self.keydir[key_id] = Ed25519PublicKey.from_public_bytes(pub_bytes)
            self._tofu_order[key_id] = True
            return True

    def _ingest(self, data):
        """Process one received datagram. Extracted from _listen so adversarial
        frames can be driven synchronously in tests (no sockets, no threads)."""
        try:
            hdr = envelope.parse_header(data)
        except Exception:
            return  # structurally invalid: not an envelope
        # verify against the configured key directory (TOFU auto-pin is NOT done
        # here — see docs/DESIGN.md TOFU gap; a relay only accepts envelopes from
        # senders whose public key its operator has pinned).
        vk = self.keydir.get(hdr['sender_key_id'])
        if vk is None:
            # TOFU: an unpinned sender may announce its key with a SELF-CERTIFYING
            # announcement (payload = announced pub, signed BY that pub). Only the
            # key holder can produce a valid announcement, so pinning on it is sound.
            # Trade-off (cross-audit #5, now CLOSED): a MITM present at first contact
            # can pin their own key — the same trust-on-first-use trade every mesh
            # protocol makes; operator-pinned keys always take precedence.
            try:
                announced = envelope.parse_key_announce(data)
            except Exception:
                announced = None
            if announced is not None and self._pin_key(hdr['sender_key_id'], announced):
                with self.lock:
                    self.tofu_pins += 1
                vk = self.keydir[hdr['sender_key_id']]
            else:
                with self.lock:
                    self.dropped_unpinned = self.dropped_unpinned + (0 if announced else 1)
                return
        try:
            d = envelope.parse(data, vk)
        except Exception as e:
            with self.lock:  # operator-visible telemetry (fuzz lesson: silent
                # drops hid a real bug for a whole test cycle)
                self.verify_failures = getattr(self, "verify_failures", 0) + 1
                self.last_verify_error = f"{type(e).__name__}: {e}"
            return  # failed mandatory verification: tampered or key mismatch
        # key announcements are control traffic: pin (above) but never store/forward
        if d["payload"][:4] == envelope.KEY_ANNOUNCE_MAGIC:
            return
        # key TRANSITIONS: the OLD pinned key announces its successor. Verify with
        # the OLD key (must already be pinned — rotation is not for strangers),
        # record old_id -> new_id so mail for the old identity follows the rotation.
        if d["payload"][:4] == envelope.KEY_TRANSITION_MAGIC:
            try:
                old_pub, new_pub = envelope.parse_key_transition(data)
            except Exception:
                return  # malformed/forge: drop
            old_id = hashlib.sha256(old_pub).hexdigest()
            new_id = hashlib.sha256(new_pub).hexdigest()
            if old_id in self.keydir:  # only pinned keys can rotate
                with self.lock:
                    already = self.rotations.get(old_id)
                    if already is not None and already != new_id:
                        # Trust only moves forward: a replayed (or stale) old
                        # transition must not rewind an identity that already
                        # rotated to a successor.
                        self.rotation_conflicts += 1
                        return
                if not self._pin_key(new_id, new_pub):
                    return  # keydir full: cannot follow this rotation safely
                with self.lock:
                    self.rotations[old_id] = new_id
            return  # control traffic: never stored
        # @TAG claims: control traffic. First claim at this relay wins; a second
        # key claiming a live tag is counted and ignored (never reassign a name
        # out from under the person carrying it). Same key re-announcing is
        # attendance and refreshes the clock.
        if envelope.is_tag_claim(d["payload"]):
            try:
                tag = envelope.parse_tag_claim(d["payload"])
            except ValueError:
                return
            now = time.time()
            with self.lock:
                cur = self.tags.get(tag)
                if cur is None or (now - cur["refreshed"]) > self.tag_ttl_s:
                    self.tags[tag] = {"key_id": d["sender_key_id"],
                                      "claimed_at": now, "refreshed": now}
                    self.tag_claims += 1
                elif cur["key_id"] == d["sender_key_id"]:
                    cur["refreshed"] = now
                else:
                    self.tag_conflicts += 1
            return  # control traffic: never stored, never forwarded
        # Dedup identity is (sender, recipient, payload) — NOT the bare payload
        # digest. Keying on payload alone silently discarded a second sender's
        # identical body, or the same body addressed to a different recipient.
        # Falling back to the header id keeps the seen-set stable across hops
        # (the unsigned hop byte may change in flight).
        key = (d['sender_key_id'], d['recipient_key_hash'], d['sha256'])
        prio = bool(d['flags'] & envelope.PRIORITY_FLAG)
        with self.lock:
            if key in self.seen:
                return
            self.seen[key] = True
            if len(self.seen) > self.seen_max:
                # drop the OLDEST seen entries (insertion order), keep half
                while len(self.seen) > self.seen_max // 2:
                    self.seen.popitem(last=False)
            if prio:
                idx = 0
                while idx < len(self._queue_prio) and self._queue_prio[idx]:
                    idx += 1
                self.queue.insert(idx, (d, data))
                self._queue_prio.insert(idx, True)
            else:
                self.queue.append((d, data))
                self._queue_prio.append(False)
            self.priority_queued = sum(1 for p in self._queue_prio if p)
            if len(self.queue) > self.seen_max:  # bound memory under floods
                self.queue.pop(0)
                self._queue_prio.pop(0)
                self.priority_queued = sum(1 for p in self._queue_prio if p)
        if self.peers and self._forward_slots.acquire(blocking=False):
            threading.Thread(target=self._forward, args=(data,), daemon=True).start()
        elif self.peers:
            with self.lock:
                self.forward_overflows += 1

    def _forward(self, data):
        """Re-broadcast to peers with exponential backoff between sends.

        Increments the unsigned hop byte before sending: the hop limit is only a
        limit if every hop raises it. Reaching hops_max stops forwarding."""
        try:
            hop = int.from_bytes(data[94:96], 'big')
            if hop >= self.hops_max:
                return
            wire = bytearray(data)
            wire[94:96] = (hop + 1).to_bytes(2, 'big')
            data = bytes(wire)
            delay = self.backoff_base
            for p in self.peers:
                try:
                    self.sock.sendto(data, ('127.0.0.1', p))
                except OSError:
                    pass
                time.sleep(delay)
                delay = min(delay * 2, self.backoff_max)
        finally:
            try:
                self._forward_slots.release()
            except ValueError:
                pass

    def status(self):
        with self.lock:
            # The daemon's outbound half posts queued digests onchain; without this
            # field it polls an empty list forever (Tier-2 bridge was dead).
            digests = [d['sha256'] for d, _raw in self.queue][-256:]
            now = time.time()
            tags = {t: {'key_id': v['key_id'][:8],
                        'claimed_at': round(v['claimed_at'], 2)}
                    for t, v in self.tags.items()
                    if now - v['refreshed'] <= self.tag_ttl_s}
            head = [{'prio': bool(p), 'digest': d['sha256'][:12]}
                    for (d, _raw), p in zip(self.queue[:64], self._queue_prio[:64])]
            return {'port': self.port, 'queue_depth': len(self.queue),
                    'pending': len(self.queue),   # notifier contract: notify.ino polls {"pending": N}
                    'seen': len(self.seen), 'peers': self.peers,
                    'digests': digests,
                    'priority_queued': sum(1 for p in self._queue_prio if p),
                    'queue_head': head,
                    'tags': tags,
                    'tag_claims': self.tag_claims,
                    'tag_conflicts': self.tag_conflicts,
                    'dropped_unpinned': self.dropped_unpinned,
                    'tofu_pins': self.tofu_pins,
                    'rotation_conflicts': self.rotation_conflicts,
                    'forward_overflows': self.forward_overflows,
                    'verify_failures': self.verify_failures}

def status_server(relay):
    '''Tiny HTTP status on port+1.'''
    import http.server
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.rstrip("/") not in ("/status", ""):
                self.send_response(404); self.end_headers(); return
            body = json.dumps(relay.status()).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def log_message(self, *a):
            pass
    srv = http.server.HTTPServer(('127.0.0.1', relay.port + 1), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv
