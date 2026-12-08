# CHHK Voice Mail — wire format and usage

**Status:** implemented (envelope helpers, MCP `send_voice`, tests). Protocol v0.
**Record cap:** 40 s per session at the pinned Opus 12 kbps encoder — 150 chunks,
60 000 B (section 3).
**Owner:** VOICE-SPEC v0 (`factory/projects/chhk-ship-round/VOICE-SPEC.md`).
**Key property:** voice changes *nothing* in the crypto layer. A voice chunk is an
ordinary v1.1 envelope whose payload happens to be audio. It is signed, verified,
deduped, stored and forwarded exactly like text mail.
**Speak-through:** voice can also be SHOW-flagged (`0x0C`) so the owner's device
speaks it aloud; see [SPEAK.md](SPEAK.md). The payload is unchanged.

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
fit any relay MTU posture. At the pinned 12 kbps encoder (section 3) that is
0.267 s of audio per frame, so a full **40 s** recording is exactly **150 frames
/ 60 000 B**. The last chunk is short; nothing pads it.

Limits that follow from the wire format:

- `total_bytes` is u16 → **one session ≤ 65 535 bytes**. At 12 kbps that is
  43.7 s of audio, i.e. more than the 40 s record cap, so what users feel is the
  cap and its margin (section 3), not the wire. A 16 kHz 16-bit PCM WAV is ~2 s.
  Longer audio must be split into multiple sessions (new `voice_session_id`) —
  the auto-chain path is documented in section 3.
- `chunk_total` is u8 (≤ 255) and the 400 B default yields ≤ 163 chunks under the
  65 535-byte cap, so the u16 bound binds first; a full 40 s note uses 150.
- `chunk_bytes` may be 1..1024 in the helper; only 400 is a compatibility claim.

## 3. Encoder constant and the 40 s record cap

One PTT press records **up to 40 seconds** and sends it as one session. The
encoder is pinned, because on a u16 wire the bitrate is a protocol decision, not
a tuning knob:

| Knob | Value | Lives in |
|---|---|---|
| encoder | Opus, **16 kHz mono, 12 kbps** CBR | firmware |
| `PTT_MAX_RECORD_S` | **40** | firmware |
| frame | 400 B | wire (`VOICE_CHUNK_BYTES`) |
| chunks for a full note | **150** | 60 000 B ÷ 400 B |
| bytes for a full note | **60 000 B** | 91.6 % of the u16 ceiling |

Why 12 kbps and not the obvious 16 — `total_bytes` is u16, so a session cannot
exceed **65 535 B**, and 40 s must fit *that*:

- 40 s at **16 kbps = 80 000 B** — 22 % over the ceiling, unrepresentable. The
  failure would surface at send time, after the user has spoken: unacceptable.
- 40 s at **13.107 kbps = 65 535 B** — exactly the ceiling, zero headroom. One
  Opus container tail byte and the last chunk cannot be sealed.
- 40 s at **12 kbps = 60 000 B** — 150 frames of 400 B, **5 535 B (8.4 %) under
  the ceiling** and well inside the u8 `chunk_total` bound (150 ≤ 163 ≤ 255).

Opus at 12 kbps is transparent for speech; Apple's own voice notes compress
harder still, so this is not a quality compromise — it is the quality the wire
can carry with margin.

Duration table (12 kbps = 1 500 B/s, 400 B frames; chunk counts round up because
the last frame is short):

| Hold | Audio bytes | Chunks | % of 65 535 B ceiling |
|---|---|---|---|
| 1 s | 1 500 | 4 | 2.3 % |
| 5 s | 7 500 | 19 | 11.4 % |
| 10 s | 15 000 | 38 | 22.9 % |
| 15 s | 22 500 | 57 | 34.3 % |
| 20 s | 30 000 | 75 | 45.8 % |
| 30 s | 45 000 | 113 | 68.7 % |
| **40 s** | **60 000** | **150** | **91.6 %** |

At 12 kbps the u16 ceiling alone would permit 43.7 s; the 40 s cap is a UX and
firmware bound with 3.7 s of real margin, not the wire running out.

The limit is *visible*: before recording, the firmware shows `0:00 / 0:40` plus
the chunk budget (150) on the OLED, so the cap is a budget, never a surprise
truncation. UX copy: "40 seconds, 150 envelopes."

The constants are exported from `chhk/envelope.py` (`VOICE_RECORD_CAP_S`,
`VOICE_ENCODER_KBPS`, `VOICE_RECORD_CAP_BYTES`, `MAX_SESSION_BYTES`) so the wire
limits and the recorder limits cannot drift apart, and the arithmetic above is a
test, not a comment (`test_doc_40s_at_12kbps_arithmetic`). The firmware itself is
out of scope for this repo.

### 3.1 Extension path: auto-chain (documented, not built)

A future firmware that wants more than 40 s needs **no wire change**. It closes
the first session and immediately opens a second with a fresh 8-byte
`voice_session_id`, flagging the link with a `chunk_total=1` "session-link"
envelope that names the next session id in its frame. The peer assembles and
plays session 1, follows the link, joins session 2 — every piece is an ordinary
signed voice envelope, so deployed relays and parsers see nothing new.

Not shipped here: the link payload's exact encoding, a player that auto-continues,
and any recorder above 40 s. `MAX_SESSION_BYTES` stays 65 535 in every case;
a true single-session >43.7 s note would need a v1 format with `total_bytes` as
u32, which would break every deployed parser — hence the chain, not the widening.

## 4. Python API (`chhk/envelope.py`)

```python
import os, time
from chhk.envelope import (build_voice, parse_voice, is_voice, chunk_voice,
                           seal_voice, VoiceAssembler, build_voice_nack,
                           is_voice_session_complete, CODEC_OPUS_16K,
                           VOICE_FLAG, MAX_SESSION_BYTES, VOICE_RECORD_CAP_S,
                           VOICE_ENCODER_KBPS, VOICE_RECORD_CAP_BYTES)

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
- a chunk whose frame would push the buffered total past the signed
  `total_bytes` → `ValueError` (the ceiling is enforced on the SUM of frames,
  not just per chunk, so 255 × 1024 B cannot buffer 4× the u16 claim);
- `reassemble()` refuses incomplete sessions and refuses a total length that
  disagrees with the signed header.

Play-side gate: `is_voice_session_complete(asm)` is True only for a fully
assembled session whose signed `total_bytes` is within `MAX_SESSION_BYTES`
(65 535) and whose buffered bytes equal that signed total. It accepts a
`VoiceAssembler` or a `status()` dict, never raises, and
returns False for incomplete, forged over-ceiling, or non-session input — so a
caller can play-or-NACK on one boolean instead of hand-checking three fields.

Validation performed by `build_voice` / `parse_voice`: magic, codec ∈ {1,2},
`0 <= index < total`, `1 <= total <= 255`, `1 <= total_bytes <= 65535`, non-empty
frame, `len(frame) <= total_bytes`, and for single-chunk sessions
`len(frame) == total_bytes`.

## 5. Loss and NACK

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

## 6. MCP: one call, whole voice mail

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

`speak_voice(wav_path|data_hex, ...)` is the speak-through variant: identical
chunking and sealing, plus `SHOW_FLAG` (flags `0x0C`), addressed to the owner's
configured device hash. See [SPEAK.md](SPEAK.md).

Example tool call:

```json
{"path": "/tmp/ptt-2026-12-08.opus", "recipient_key_hash": "ab...ab",
 "relay_host": "127.0.0.1", "relay_port": 9000}
```

## 7. Relay behavior

No relay changes were required, and the test suite pins that: a live `Relay` with
an empty keydir, a TOFU key announcement, then six sealed voice chunks — all six
are stored, none fail verification, and the queue reassembles to the exact bytes
sent (`test_voice.py::test_live_relay_delivers_every_voice_chunk`).

Operational notes:

- voice is bandwidth-heavy: a full 40 s note is 150 datagrams; the 65 KB worst
  case is ~164. Bursts can drop on weak links — expected, NACK recovers.
- relay `seen`/`queue_depth` counts chunks, not "messages". Dashboards should not
  read a 100-chunk voice note as 100 texts.
- expiry is per chunk (`expires_at`); a long recording gets one TTL for all chunks.

## 8. Tests

`chhk/test_voice.py` (29 tests):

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
- live relay end-to-end (TOFU announce → 6 chunks → reassemble);
- **40 s cap**: a full 60 000 B session seals as 150 independently verified
  chunks, feeds the assembler in shuffled order, and reassembles byte-exact;
- **over-ceiling**: 65 600 B (164 chunks) is rejected by `chunk_voice` and
  `build_voice`; a forged "complete" status beyond `MAX_SESSION_BYTES` is
  refused by `is_voice_session_complete`;
- **arithmetic doc test**: 12 kbps → 1 500 B/s → 60 000 B → 150 × 400 B →
  40.0 s, with 16 kbps (80 000 B) and 13.107 kbps (exactly 65 535 B) pinned as
  not shippable.

Run everything:

```
cd ~/chhk
env -i HOME=$HOME PATH=/usr/bin:/bin .venv/bin/python -m pytest tests/ chhk/ chhk_onchain/ -q
env -i HOME=$HOME PATH=/usr/bin:/bin .venv/bin/python chhk/test_relay.py
env -i HOME=$HOME PATH=/usr/bin:/bin .venv/bin/python chhk/test_rotation.py
env -i HOME=$HOME PATH=/usr/bin:/bin .venv/bin/python chhk/test_tofu.py
```

## 9. Device UX contract (from the spec, for the notifier firmware)

- PTT hold = record (MAX9814 amp + electret mic), capped at **40 s** = 150
  envelopes; release = send as signed voice mail. No streaming, no call setup:
  the gesture and the NAME meet.
- OLED: a voice item is the 3×9 column at **5 cells** (between reading 2 and
  sending 7) plus a speaker glyph row.
- playback: tap a voice item; reassembly is done by the recipient node, not the
  relay.

## 10. Non-goals / open items

- no Opus encoder in this repo: the MCP tool ships bytes, the caller encodes;
- no cross-session interleaving: one `session_id` per utterance;
- no partial-playback streaming: reassemble, then play;
- `total_bytes` u16 caps a session at 43.7 s of Opus at 12 kbps — the 40 s
  record cap sits under it (section 3); longer notes split into sessions via the
  documented auto-chain path, or a v1 format moves the length to u32.
