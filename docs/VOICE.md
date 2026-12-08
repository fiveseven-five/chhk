# CHHK Voice Mail — wire format and usage

**Status:** implemented (envelope helpers, MCP `send_voice`, tests). Protocol v0.
**Owner:** VOICE-SPEC v0 (`factory/projects/chhk-ship-round/VOICE-SPEC.md`).
**Key property:** voice changes *nothing* in the crypto layer. A voice chunk is an
ordinary v1.1 envelope whose payload happens to be audio. It is signed, verified,
deduped, stored and forwarded exactly like text mail.

---

## 1. Why it is just payload

`chhk/envelope.py` is payload-agnostic. The header carries a `flags` byte that is
covered by the Ed25519 signature. Bit `0x04` declares "this payload is voice":

```
flags: 0b00000100  VOICE
```

Consequences (all free, no relay changes):

- every chunk verifies on its own — a missing or tampered chunk is rejected by
  `parse()`, not silently mixed into the audio;
- every chunk has its own content hash (`sha256(full envelope)`), so the relay's
  dedupe/seen cache works per chunk;
- chunks may arrive out of order, over different paths, or twice;
- a relay that has never heard of voice still stores and forwards it.

There is no streaming session state on the wire and no handshake. One PTT release
produces N independent signed datagrams.

## 2. Wire format

Envelope (unchanged, 98-byte header + signature + payload):

```
CHHK | ver=2 | flags=0x04 | sender_key_id(32) | recipient_key_hash(32)
     | expires_at u64 | nonce(16) | hop u16 | sig_len u16 | sig | PAYLOAD
```

Voice payload (17-byte header + frame):

| Offset | Size | Field | Notes |
|---|---|---|---|
| 0 | 4 | magic `VOIC` | rejects text/other payloads |
| 4 | 1 | `codec` | 1 = Opus 16 kHz mono, 2 = G.711 mu-law 8 kHz |
| 5 | 1 | `chunk_index` | 0-based, `< chunk_total` |
| 6 | 1 | `chunk_total` | 1..255 |
| 7 | 2 | `total_bytes` | u16 BE, length of the whole reassembled audio, 1..65535 |
| 9 | 8 | `voice_session_id` | random per utterance; groups the chunks |
| 17 | n | `frame` | this chunk's audio bytes |

Default frame size: **400 bytes** — one Opus 16 kHz mono packet region, chosen to
fit any relay MTU posture. 400 B × 100 chunks ≈ 12.5 s of audio. The last chunk is
short; nothing pads it.

Limits that follow from the wire format:

- `total_bytes` is u16 → **one session ≤ 65 535 bytes** (~20 s of Opus at 400 B
  chunks; a 16 kHz 16-bit PCM WAV is ~2 s). Longer audio must be split into
  multiple sessions (new `voice_session_id`).
- `chunk_total` is u8 (≤ 255) and the 400 B default yields ≤ 163 chunks under the
  65 535-byte cap, so the u16 bound binds first.
- `chunk_bytes` may be 1..1024 in the helper; only 400 is a compatibility claim.

## 3. Python API (`chhk/envelope.py`)

```python
import os, time
from chhk.envelope import (build_voice, parse_voice, is_voice, chunk_voice,
                           seal_voice, VoiceAssembler, build_voice_nack,
                           CODEC_OPUS_16K, VOICE_FLAG)

sid = os.urandom(8)
audio = open("note.opus", "rb").read()

# one chunk, by hand
payload = build_voice(sid, CODEC_OPUS_16K, 0, 1, len(audio), audio)
env = build(payload, priv, pub, recipient_key_hash, int(time.time()) + 3600,
            os.urandom(16), flags=VOICE_FLAG)

# or the whole session in one call (fresh nonce per chunk, flag applied)
envelopes = seal_voice(sid, CODEC_OPUS_16K, audio, priv, pub,
                       recipient_key_hash, int(time.time()) + 3600)
```

Receiving side (after mandatory `parse()`):

```python
d = parse(env, sender_pub)          # raises on tamper/expiry; verify is mandatory
hdr = parse_voice(d["payload"])

if is_voice(d):                     # flags bit 0x04 (also accepts raw env/payload)
    asm = VoiceAssembler(hdr["session_id"])
    for p in arrived_payloads:      # any order
        asm.add(p)
    if asm.complete():
        audio = asm.reassemble()    # checks length against signed total_bytes
    else:
        nack = build_voice_nack(hdr["session_id"], asm.missing(),
                                chunk_total=hdr["chunk_total"])
```

`VoiceAssembler` rules:

- exact duplicate chunk → `added: False`, no error (idempotent);
- same index, different bytes → `ValueError` (a signature-valid conflict is a bug
  or a malicious sender; never pick one silently);
- different `session_id` / `chunk_total` / `total_bytes` → `ValueError`;
- `reassemble()` refuses incomplete sessions and refuses a total length that
  disagrees with the signed header.

Validation performed by `build_voice` / `parse_voice`: magic, codec ∈ {1,2},
`0 <= index < total`, `1 <= total <= 255`, `1 <= total_bytes <= 65535`, non-empty
frame, `len(frame) <= total_bytes`, and for single-chunk sessions
`len(frame) == total_bytes`.

## 4. Loss and NACK

Voice has no retransport of its own — it inherits the mesh's. A receiver that has
a session with holes sends a **CTRL text mail** (ordinary envelope, flags 0) whose
payload is UTF-8:

```
VOICE-NACK <session_hex_16> missing=<i,j,...>[ total=<n>]
```

Example: `VOICE-NACK 0f3c... missing=2,5 total=9`. The sender re-seals only the
missing frames (same `session_id`; `chunk_index`/`chunk_total` unchanged). Because
the relay dedupes on envelope digest, a resend is a new nonce and therefore a new
datagram, not a duplicate drop.

## 5. MCP: one call, whole voice mail

`chhk_mcp.py` exposes:

```
send_voice(path="", recipient_key_hash="<64 hex>", relay_host="127.0.0.1",
           relay_port=9000, data_hex="", codec=1, chunk_bytes=400,
           ttl_hours=72, check=True)
```

- source: a `.wav` (stdlib `wave` strips the header, mono required) or raw
  Opus/PCM bytes via `data_hex`. **No transcoding** — pick the codec yourself and
  encode to Opus 16 kHz mono upstream; a rate mismatch is reported as `warning`.
- it chunks, seals every chunk (`flags=0x04`), sends all, and returns
  `{sent, session_id, codec, chunk_bytes, total_bytes, chunks, digests, source}`.
- `check=True` polls the relay's `port+1` status endpoint after sending and
  includes it as `relay` (a status failure is reported, never fatal).
- every error path (bad hex, bad WAV, stereo, too big, bad recipient hash) returns
  JSON `{"error": ...}` — the tool never raises across MCP.

`check_status` returns the relay JSON with an added `voice` note (flag, payload
shape, pointing at `send_voice`), so an agent discovers the capability from status
alone.

Example tool call:

```json
{"path": "/tmp/ptt-2026-12-08.opus", "recipient_key_hash": "ab...ab",
 "relay_host": "127.0.0.1", "relay_port": 9000}
```

## 6. Relay behavior

No relay changes were required, and the test suite pins that: a live `Relay` with
an empty keydir, a TOFU key announcement, then six sealed voice chunks — all six
are stored, none fail verification, and the queue reassembles to the exact bytes
sent (`test_voice.py::test_live_relay_delivers_every_voice_chunk`).

Operational notes:

- voice is bandwidth-heavy: a 65 KB session is ~164 datagrams; bursts can drop on
  weak links. That is expected — NACK recovers.
- relay `seen`/`queue_depth` counts chunks, not "messages". Dashboards should not
  read a 100-chunk voice note as 100 texts.
- expiry is per chunk (`expires_at`); a long recording gets one TTL for all chunks.

## 7. Tests

`chhk/test_voice.py` (26 tests):

- build/parse round-trip for both codecs, first/middle/last/single chunk, hex or
  bytes session ids, exact header offsets;
- the VOICE flag is inside the signature: clearing bit 0x04 or flipping an audio
  byte fails `parse()`;
- wrong magic, every truncation 0..17, unknown codec, zero total, index out of
  range, empty frame, oversize frame, single-chunk size mismatch;
- chunk arithmetic (40 000 B → 100 × 400 B), u16/u8 limits (65 535 ok, 65 536
  rejected, 300 chunks at 1 B rejected), short tail preserved;
- full session: 9 chunks, distinct digests, reverse-order reassembly equals input;
- loss: missing [2,5] → `missing()`, NACK text, out-of-order refill;
- assembler session mismatch and conflicting duplicate;
- live relay end-to-end (TOFU announce → 6 chunks → reassemble).

Run everything:

```
cd ~/chhk
env -i HOME=$HOME PATH=/usr/bin:/bin .venv/bin/python -m pytest tests/ chhk/ chhk_onchain/ -q
env -i HOME=$HOME PATH=/usr/bin:/bin .venv/bin/python chhk/test_relay.py
env -i HOME=$HOME PATH=/usr/bin:/bin .venv/bin/python chhk/test_rotation.py
env -i HOME=$HOME PATH=/usr/bin:/bin .venv/bin/python chhk/test_tofu.py
```

## 8. Device UX contract (from the spec, for the notifier firmware)

- PTT hold = record (MAX9814 amp + electret mic); release = send as signed voice
  mail. No streaming, no call setup: the gesture and the NAME meet.
- OLED: a voice item is the 3×9 column at **5 cells** (between reading 2 and
  sending 7) plus a speaker glyph row.
- playback: tap a voice item; reassembly is done by the recipient node, not the
  relay.

## 9. Non-goals / open items

- no Opus encoder in this repo: the MCP tool ships bytes, the caller encodes;
- no cross-session interleaving: one `session_id` per utterance;
- no partial-playback streaming: reassemble, then play;
- `total_bytes` u16 caps a session at ~20 s of Opus — longer notes split into
  sessions (documented above), or a v1 format moves the length to u32.
