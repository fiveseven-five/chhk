"""CHHK tier-2 daemon — the bridge between the relay mesh and the PostOffice contract.

Design (docs/DESIGN.md Tier 2 + chhk_onchain/CROPS.md):
  OUTBOUND  — mail sitting in a relay's queue past a staleness TTL gets its DIGEST
              posted to the PostOffice. The chain is the mailbox flag, not the mailbag:
              payloads never go onchain.
  INBOUND   — poll MailPosted events in bounded windows from a checkpoint, so any node
              learns "mail is waiting onchain for these digests".
  STATE     — a JSON checkpoint (last_block scanned, digests posted by this daemon).
  SAFETY    — no deployment, no private keys in code, gas paid by an explicitly
              configured operator key (env: CHHK_ETH_KEY). Nobody-calls fallback: mail
              stays mesh-only and expires by TTL, as designed.
"""
import hashlib
import json
import os
import time

CHECKPOINT_VERSION = 1


# ---------------------------------------------------------------- checkpoint

def load_checkpoint(path):
    """Read the daemon's position. Missing/corrupt file = fresh start (never crash)."""
    try:
        with open(path) as fh:
            d = json.load(fh)
        if not isinstance(d, dict) or d.get("version") != CHECKPOINT_VERSION:
            raise ValueError("version mismatch")
        lb = int(d["last_block"])
        if lb < 0:
            raise ValueError("negative block")
        posted = d.get("posted", [])
        if not isinstance(posted, list):
            raise ValueError("posted not a list")
        fs = d.get("first_seen") or {}
        if not isinstance(fs, dict):
            fs = {}
        return {"last_block": lb, "posted": posted, "first_seen": fs}
    except Exception:
        return {"last_block": 0, "posted": [], "first_seen": {}}


def save_checkpoint(path, state):
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump({"version": CHECKPOINT_VERSION, **state}, fh, indent=1)
    os.replace(tmp, path)  # atomic: crash-safe checkpoint writes


# ---------------------------------------------------------------- outbound

def sign_post(po_contract, eth_account, digest, sender_key_hint, expires_at):
    """Sign the contract's signing_digest for a post. Returns the 96-byte wire sig
    (r || s || v-span) the contract's extract32 expects."""
    from eth_keys import keys
    signing = po_contract.signing_digest(digest, sender_key_hint, expires_at)
    sig = keys.PrivateKey(bytes(eth_account.key)).sign_msg_hash(bytes(signing))
    v = sig.v + 27
    return (sig.r.to_bytes(32, "big") + sig.s.to_bytes(32, "big")
            + b"\x00" * 31 + v.to_bytes(1, "big"))


def post_digest(po_contract, eth_account, digest, sender_key_hint=None, ttl_hours=72,
                prank=None):
    """Post one digest to the PostOffice. Idempotent at the contract (replay reverts).
    prank: titanoboa sim caller address (tests); prod uses the real tx signer."""
    hint = sender_key_hint or bytes.fromhex("00" * 32)
    expires_at = int(time.time()) + ttl_hours * 3600
    sig = sign_post(po_contract, eth_account, digest, hint, expires_at)
    if prank is not None:
        import boa
        with boa.env.prank(str(prank.address) if hasattr(prank, "address") else prank):
            po_contract.post(digest, hint, expires_at, sig)
    else:
        po_contract.post(digest, hint, expires_at, sig)
    # titanoboa's get_logs() drains (returns only logs since the last call), so the
    # daemon captures the event right after posting — the caller never races the drain.
    try:
        evs = po_contract.get_logs()
        for ev in evs:
            dg = bytes(getattr(ev, "digest", b""))
            if dg and dg.hex() == digest.hex():
                return True
    except Exception:
        pass
    # Do NOT claim success on hope: verify the contract actually holds the digest.
    # (Qwen4 audit finding: unconditional True marked unlanded digests as committed.)
    try:
        return bool(po_contract.is_posted(digest))
    except Exception:
        return False


def watch_and_post(relay_status_url, po_contract, eth_account, checkpoint_path,
                   stale_seconds=300, poll_interval=5.0, session=None):
    """Poll the relay status endpoint; post digests that have been pending longer than
    stale_seconds. Returns (posted_this_round, checkpoint_state).

    The relay's status endpoint exposes queue_depth/pending but not per-envelope ages;
    the daemon tracks 'first seen' locally in the checkpoint so restarts don't re-post
    (the contract's digest guard makes double-posting harmless anyway — revert, not
    corruption)."""
    import urllib.request
    st = load_checkpoint(checkpoint_path)
    first_seen = dict(st.get("first_seen") or {})  # survive restarts (audit fix)
    # seeded from posted entries too (older checkpoints predate first_seen persistence)
    for d in st.get("posted", []):
        if isinstance(d, dict) and d.get("digest") and d.get("since") is not None:
            first_seen.setdefault(d["digest"], d["since"])
    try:
        opener = session or urllib.request
        with opener.urlopen(relay_status_url, timeout=5) as r:
            status = json.loads(r.read())
        if not isinstance(status, dict):
            raise ValueError("relay status is not an object")
        digests_raw = status.get("digests") or []
        if not isinstance(digests_raw, list):
            digests_raw = []
        # keep only well-formed 32-byte hex digests — a hostile/misbehaving relay
        # must never crash the daemon (fuzz finding 2026-12-07)
        digests = []
        for d in digests_raw:
            if isinstance(d, str):
                h = d.lower().replace("0x", "")
                if len(h) == 64:
                    try:
                        bytes.fromhex(h)
                        digests.append(h)
                    except ValueError:
                        pass
    except Exception:
        save_checkpoint(checkpoint_path, st)  # durable state even when relay is down
        return [], st  # relay down/malformed: not fatal, mail stays in the mesh
    now = time.time()
    newly = []
    for digest_hex in digests:
        digest = bytes.fromhex(digest_hex.replace("0x", ""))
        seen_at = first_seen.get(digest_hex) or now
        first_seen[digest_hex] = seen_at
        if now - seen_at < stale_seconds:
            continue
        if any(isinstance(e, dict) and e.get("digest") == digest_hex for e in st["posted"]):
            continue  # already committed onchain by this daemon (posted entries are dicts)
        try:
            post_digest(po_contract, eth_account, digest)
            newly.append(digest_hex)
            st["posted"].append({"digest": digest_hex, "since": seen_at,
                                 "posted_at": now})
        except Exception:
            continue  # replay revert or transient: leave for next round
    st["first_seen"] = first_seen
    save_checkpoint(checkpoint_path, st)
    return newly, st


# ---------------------------------------------------------------- inbound

def poll_posted(po_contract, last_block, rpc_url=None, window=1000, known_digests=None):
    """Read MailPosted events after last_block. Two modes:
    - sim (default): the contract object's own event log (titanoboa get_logs)
    - prod: address-filtered eth_getLogs windows against CHHK_RPC_URL (<=1000 blocks)
    Returns (digests_hex, new_last_block)."""
    if rpc_url:
        return _poll_posted_rpc(po_contract, last_block, rpc_url, window)
    # SIM mode: titanoboa's get_logs() DRAINS (returns only logs since the last call),
    # so a stateless poll would miss events captured earlier. The sim reads the
    # contract's posted-set through is_posted for the digests the daemon knows about
    # (passed via known_digests) — the authoritative onchain truth.
    digests = [d for d in (known_digests or []) if po_contract.is_posted(bytes.fromhex(d))]
    head = _sim_head(po_contract)
    # cursor = actual sim block head (a digest COUNT is not a block number — audit fix)
    return digests, max(last_block, head)


def _sim_head(po_contract):
    """Sim head: number of events observed is a monotone stand-in for a block cursor;
    the checkpoint stores it so restarts don't re-scan from 0."""
    try:
        return len(po_contract.get_logs())
    except Exception:
        return 0


def _poll_posted_rpc(po_contract, last_block, rpc_url, window=1000):
    """Production path: address-filtered getLogs windows (provider requires the
    contract address; unfiltered multi-block ranges are rejected)."""
    import urllib.request
    address = str(po_contract.address)
    head = _head_from_rpc(rpc_url)
    digests, block = [], last_block
    while block < head:
        end = min(block + window, head)
        req = urllib.request.Request(rpc_url, data=json.dumps({
            "jsonrpc": "2.0", "method": "eth_getLogs", "id": 1,
            "params": [{"address": address, "fromBlock": hex(block + 1),
                        "toBlock": hex(end)}]}).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read())
        if "error" in d:
            raise RuntimeError(f"getLogs: {d['error'].get('message')}")
        for lg in d.get("result", []):
            # MailPosted has NO indexed params: topic0 = event sig, all fields ABI-
            # encoded in `data`. The old code read topics[1], which never exists for
            # this event — production inbound would have parsed nothing. (Qwen4 audit.)
            topics = lg.get("topics", [])
            if len(topics) >= 1 and topics[0][-64:] == "25ebb7a2b96897184395b3bba361bde40212124a078199275da24cd00898b71d"[-64:]:
                data_hex = (lg.get("data") or "0x")
                if data_hex.startswith("0x"):
                    data_hex = data_hex[2:]
                if len(data_hex) >= 64:  # digest = first bytes32 of the encoded data
                    digests.append(data_hex[:64])
        block = end
    return digests, block


def _head_from_rpc(rpc_url):
    import urllib.request
    req = urllib.request.Request(rpc_url,
        data=json.dumps({"jsonrpc": "2.0", "method": "eth_blockNumber", "params": [], "id": 1}).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return int(json.loads(r.read())["result"], 16)


# ---------------------------------------------------------------- main loop

def main(checkpoint_path="chhk_daemon_checkpoint.json", once=False):
    """Wire both halves. Requires env: CHHK_ETH_KEY (operator float key) and either a
    boa sim env (tests) or CHHK_RPC_URL + deployed address (real operation — NOT
    implemented until the scanner gate runs clean; see CROPS.md)."""
    from eth_account import Account
    key_hex = os.environ.get("CHHK_ETH_KEY")
    if not key_hex:
        raise SystemExit("CHHK_ETH_KEY not set (operator float key required)")
    acct = Account.from_key(key_hex)
    import boa
    po = boa.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "..", "chhk_onchain", "PostOffice.vy"))
    relay_url = os.environ.get("CHHK_RELAY_URL", "http://127.0.0.1:17602/")
    while True:
        posted, st = watch_and_post(relay_url, po, acct, checkpoint_path)
        if posted:
            print(f"[daemon] posted {len(posted)} digests onchain")
        if once:
            break
        time.sleep(30)


if __name__ == "__main__":
    main()