# Speak-through: your agent talks through your radio

**Status:** implemented (envelope helpers, MCP `speak`/`speak_voice`, tests).
**Flags:** text `0x08` (SHOW); spoken `0x0C` (SHOW|VOICE).
**Owner:** SPEAK-THROUGH-SPEC (`factory/projects/chhk-ship-round/SPEAK-THROUGH-SPEC.md`).
**Key property:** no new crypto. An agent's mail to your device is an ordinary
signed envelope addressed to the device's key hash. Trust is the device's
**contacts file**: the agent's key is an entry you added once.

---

## 1. What it is

Your agent can put a message on your device's idle screen, or have the device
speak it out loud. It does that by **mailing the radio**: `speak(text)` seals a
SHOW-flagged envelope to the configured device key hash and sends it through the
mesh. The device verifies it like any other mail, checks its contacts file, and,
if the sender is trusted: takes over the OLED (or the speaker) for a short hold.

One line: *your agent can speak through your device: it mails the radio, and the
radio reads it out.*

There is no session, no handshake, no streaming. One call produces one signed
datagram (text) or N independently signed datagrams (voice chunks).

## 2. Wire format

The envelope is unchanged; only one signed header bit and the payload shape are
new:

```
CHHK | ver=2 | flags=0x08 | sender_key_id(32) | recipient_key_hash(32)
     | expires_at u64 | nonce(16) | hop u16 | sig_len u16 | sig | PAYLOAD
```

Text/SHOW payload (6-byte header + UTF-8 text):

| Offset | Size | Field | Notes |
|---|---|---|---|
| 0 | 4 | magic `SHOW` | distinguishes display mail from `VOIC` / plain text |
| 4 | 2 | `hold_s` | u16 BE, 1..300 s; how long the device may hold the screen |
| 6 | n | `text` | UTF-8, 1..512 bytes; display data, never a command |

Spoken version: `flags = 0x0C` (SHOW|VOICE), payload is the ordinary `VOIC`
chunk format from [VOICE.md](VOICE.md). Every chunk verifies on its own; the
device reassembles by index and plays the audio.

`recipient_key_hash` is the device's key hash: the same value configured once
as `my_device_hash` on the agent side. It is an **address**, not a capability.

Limits:

- text: 1..512 UTF-8 bytes (`DISPLAY_MAX_BYTES`); longer messages are refused at
  seal time rather than silently truncated on the wire;
- hold: 1..300 s (`DISPLAY_HOLD_MAX_S`), default 30 s (`DISPLAY_HOLD_S`);
- voice: the existing VOICE limits (400 B chunks, 40 s / 150 chunks, u16 total).

The SHOW bit is inside the Ed25519 signature input along with every other
immutable field. Clearing it, setting it on ordinary mail, changing `hold_s`, or
flipping one text byte breaks verification: `parse()` rejects the envelope.

## 3. Security model

**SHOW is a request, never a command.** Three rules, in priority order:

### 3.1 Contact-gated at the DEVICE (firmware)

The signature proves *who asked*; it does not grant permission to take over the
screen. The device honors SHOW only when the verified `sender_key_id` is in its
**contacts file**: the "speaks through me" authorization the owner added once.
A stranger's SHOW-flagged mail is ordinary queued mail: it appears in the inbox
count like any envelope, and the screen does not change.

`is_display()` is deliberately **not** an authorization check. It answers "did
the sender ask?", whereas the contacts check answers "did the device consent?".
The repo ships the reference policy as `display_authorized(parsed, contacts)`:

```python
d = parse(env, sender_pub)                  # mandatory verification first
if is_display(d) and display_authorized(d, contacts):
    render(parse_display(d["payload"]))     # only now may the OLED be taken
```

`display_authorized()` returns False for strangers, empty/None contacts, and
malformed ids, and always defaults to silence. The firmware remains the enforcer;
`is_display()` alone must never reach the display path.

### 3.2 Ignorable

The user may ignore or dismiss a SHOW message. The device holds it for at most
`hold_s` (default 30 s), then returns to the idle `ALL WELL` screen. There is no
acknowledgement, no mandatory interaction, and no way for a sender to pin the
screen. An owner who dislikes the feature can remove the sender from contacts or
turn display mail off entirely; the envelopes still arrive as ordinary mail.

### 3.3 Never executable

The payload is **display data or audio**, never an instruction. A SHOW text is
rendered as glyphs on a 3×9 cell grid; it cannot change configuration, keys,
contacts, or firmware state, and it is not interpreted as markup or shell text.
The device is never told to *do* anything: only to *show* something (or speak
it). There is no control channel hidden in the flag: adding SHOW cannot elevate
an envelope beyond the treatment its payload type already gets.

### 3.4 Inherited protections (unchanged)

| Threat | Defense |
|---|---|
| forged sender | Ed25519 signature over header + payload hash; `parse()` is mandatory |
| tampered flags/text/audio | flags and payload are signed; any flip fails verification |
| replay | `expires_at` + per-relay dedupe on (sender, recipient, payload hash); the dedupe set is bounded, so heavy churn can re-admit an unexpired envelope |
| screen griefing | contact gate + `hold_s <= 300` + user dismissal |
| huge text / voice bomb | 512 B text cap; VOICE chunk/session caps; contact gate |
| stranger takeover | `display_authorized()` False: queued, never rendered |

Configuring `my_device_hash` on the agent side grants **no** display rights; it
only tells the agent where to address the mail.

## 4. Device UX (OLED + speaker)

- **Text takeover:** a contact's SHOW message replaces the idle screen for
  `hold_s` seconds (default 30), rendered in the 3×9 column layout. The amber dot
  pulses once on arrival, then the screen returns to `ALL WELL`.
- **Dismiss:** any button press ends the hold early; the message remains in the
  normal queue.
- **Spoken playback:** a SHOW+VOICE message is reassembled and played through
  the voice-kit speaker once. The screen shows a small speaker glyph (voice item
  at 5 cells) while it plays, then returns to idle.
- **Stranger mail:** no takeover, no sound. The normal `CHHK: N new` count
  includes it, exactly like any other mail from an unknown key.

## 5. MCP usage

The agent configures the device address once, then speaks:

```json
{"tool": "set_device", "device_key_hash": "<64 hex, the device key hash>"}
{"tool": "speak", "text": "power is out; conserve", "hold_s": 12}
{"tool": "speak_voice", "wav_path": "/tmp/update.wav"}
```

`chhk_mcp.py` stores the device hash 0600 in its state dir (`device.hex`), or
reads `CHHK_DEVICE_HASH` from the environment. All arguments:

```
speak(text, relay_host="127.0.0.1", relay_port=9000, hold_s=30,
      ttl_hours=72, deliver=True, check=True) -> JSON
speak_voice(wav_path="", relay_host="127.0.0.1", relay_port=9000,
            data_hex="", codec=1, chunk_bytes=400, ttl_hours=72,
            deliver=True, check=True) -> JSON
```

`speak` returns `{speak, digest, envelope, to_device, from_key_id, flags:"0x08",
hold_s, expires_at, delivered, ...}`. `speak_voice` returns `{speak_voice,
flags:"0x0c", session_id, chunks, digests, to_device, codec, source, ...}`. Set
`deliver=False` to seal and inspect without sending; `check=False` skips the
post-send relay status read. Every bad input (unset device, bad hash, long text,
past TTL, bad WAV) returns JSON `{"error": ...}`: the tool never raises across
MCP.

`my_key_id` also reports the configured device hash (or null plus a note to call
`set_device`).

## 6. Python API

```python
import os, time
from chhk.envelope import (build_display, parse_display, is_display,
                           display_authorized, SHOW_FLAG, seal_voice)

# text takeover
env = build_display("power is out; conserve", priv, device_hash,
                    int(time.time()) + 3600, os.urandom(16), hold_s=30)

# spoken version
envelopes = seal_voice(os.urandom(8), 1, audio, priv, sender_pub, device_hash,
                       int(time.time()) + 3600, extra_flags=SHOW_FLAG)
```

Receiving side:

```python
d = parse(env, sender_pub)                    # mandatory verify
if is_display(d) and display_authorized(d, contacts):
    if is_voice(d):
        body = parse_voice(d["payload"])      # reassemble, then play
    else:
        body = parse_display(d["payload"])    # {'text', 'hold_s', ...}
```

## 7. Tests

`chhk/test_display.py` (15 tests):

- `build_display`/`parse_display` round-trip: flags, recipient, hold, UTF-8,
  bytes/seed senders, exact `SHOW|hold u16|text` wire shape;
- hold and text limits (1/300 s, 512 B), empty/non-UTF-8/wrong-type rejection;
- SHOW flag isolation: SHOW+VOICE chunks (`0x0C`) still verify individually,
  parse as voice, reassemble byte-exact; plain VOICE is not display and plain
  SHOW text is not voice;
- tamper: clearing SHOW, promoting plain mail to SHOW, changing `hold_s`,
  flipping text, and clearing SHOW from a SHOW+VOICE chunk all fail `parse()`;
- gate: a stranger's byte-perfect SHOW envelope gives `is_display() == True`
  and `display_authorized() == False`; only adding the id to contacts flips it;
- MCP integration: `set_device` → `speak` → verify/addressee/text; `speak_voice`
  → 0x0C chunks verify and reassemble; unset-device and bad-input JSON errors.

Full suite: `74 passed` (59 existing + 15 new).

## 8. Non-goals

- no display authorization in the envelope: the contacts file is the only gate;
- no acknowledgement/read receipt: SHOW is fire-and-forget mail;
- no rich text, images, or markup on the OLED: plain UTF-8 glyphs only;
- no voice recording on the device for speak-through: the agent ships audio;
- no guarantee of display: an offline, asleep, muted, or untrusting device may
  never show the message. Mail semantics apply, not pager semantics.
