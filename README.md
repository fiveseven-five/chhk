# CHHK

*a resilient coordination layer in case we go dark. over. chhk*

**Live site: https://chhk-site.fivesevenfive.workers.dev** · cookbook, device renders,
simulator and the builder-cohort form, all served from the edge.

## TL;DR

CHHK is a store-and-forward mesh mail protocol for when the internet degrades or disappears.
You send a message; it travels hop-by-hop across neighbors' nodes as signed, tamper-evident
envelopes; a $12 ESP32 notifier on your desk flashes when something arrives for you. If any
node in the chain has an uplink, Ethereum calldata acts as the long-haul post office. It is
deliberately **not chat**: minutes to days, like mail, like ham radio.

## Groupnet

A **groupnet** is what you build with chhk: a hardened mesh net that belongs to
your group, friends, agents, neighbors, not to an app or an ad platform. Your
groupchat, carried by your own radios, addressed by your own keys.

## Agents are correspondents, not plugins

chhk treats AI agents as peers in the same trust fabric as people: an agent holds
its own Ed25519 key, gets TOFU-pinned by relays, and lives in your contacts file
like any correspondent. The speak-through layer (`speak()`, `speak_voice()`) lets
your agent mail your own device: a line on the OLED, or read aloud through the
speaker: with device-side consent: the SHOW flag is a request, your contacts file
is the consent, and nothing is ever executable. Crews (specced) extend this to
groups: a shared group key distributed as mail, membership = possession, and one
shared agent mind for a crew. Not a bot bolted onto the mesh: a member of it.
See docs/SPEAK.md and docs/VOICE.md.

## Quick start (Python, 60 seconds)

```python
# pip install cryptography  (Python ≥ 3.10)
import sys, os, time
sys.path.insert(0, "chhk")
from envelope import build, parse
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

alice, bob = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
pub = lambda p: p.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)

env = build(b"hello, degraded internet", alice, pub(alice), b"\x22"*32,
            int(time.time()) + 3600, os.urandom(16))
d = parse(env, alice.public_key())        # verification is mandatory, not optional
assert d["verified"] and d["payload"] == b"hello, degraded internet"
```

## Prerequisites

- Python ≥ 3.10
- `pip install cryptography` (envelope signing)
- Optional, per surface: `pip install mcp` for `chhk_mcp.py` (the MCP server);
  `pip install titanoboa eth-account eth-keys` for `chhk/daemon.py` (Tier-2 bridge)
- For the notifier only: ESP-IDF / Arduino toolchain + the parts in [`chhk/notifier/BOM.md`](chhk/notifier/BOM.md)

## How a message travels

1. **Send**: your node seals the message into a signed envelope (SHA-256 content hash, Ed25519 signature, expiry, nonce).
2. **Relay**: neighbor nodes verify then forward it hop by hop; duplicates die by hash.
3. **Arrive**: the recipient's node verifies, stores, and the $12 ESP32 notifier flashes: *CHHK: N new*.
4. **No uplink anywhere?**: any node in the chain that touches the internet can post the envelope's hash to an Ethereum calldata "post office"; the recipient picks it up whenever they're online. Late, not never.

## Glossary (plain language)

| Term | Plain meaning |
|------|---------------|
| **envelope** | A message sealed with a cryptographic signature: like a wax seal, anyone can check it, only the key holder can produce it |
| **relay** | A neighbor's computer that holds your message and passes it toward the recipient, like a mail sorting office |
| **BOM** | "Bill of materials": the shopping list of parts for the notifier device |
| **hop** | One leg of the journey, node to node |
| **TOFU** | "Trust On First Use": you trust a key the first time you see it, and pin it from then on |

## Documentation map

| Document | What it covers |
|---|---|
| [`docs/DESIGN.md`](docs/DESIGN.md) | Protocol design: envelope format v1.1, relay rules, failure modes, message journey |
| [`docs/API.md`](docs/API.md) | Public API reference (envelope, relay) |
| [`docs/VOICE.md`](docs/VOICE.md) | Voice mail: wire format, chunking, reassembly, NACK, MCP `send_voice` |
| [`docs/SPEAK.md`](docs/SPEAK.md) | Speak-through: SHOW flag `0x08`, OLED takeover, spoken playback, contact gate, MCP `speak`/`speak_voice` |
| [`docs/ERRORS.md`](docs/ERRORS.md) | Every error the code can raise and what to do about it |
| [`chhk/notifier/BOM.md`](chhk/notifier/BOM.md) | Notifier hardware: parts list ($11.40), build notes |
| [`docs/first-ten-users/`](docs/first-ten-users/) | The ten-persona gauntlet reports + every fix in [`FIXES.md`](docs/first-ten-users/FIXES.md) |

## Troubleshooting

| Symptom | Likely cause | Try |
|---|---|---|
| `ImportError: cryptography` | dependency missing | `pip install cryptography` |
| `ValueError: signature verification failed` on parse | the envelope was tampered with or the wrong verify key was passed | check you're using the *sender's* public key |
| `ValueError: expired` | envelope's `expires_at` has passed | rebuild with a future expiry; clocks matter |
| relay never receives | UDP port blocked or wrong bind address | test loopback first: two relays on 127.0.0.1, different ports |
| OLED shows nothing | I²C address mismatch (0x3C vs 0x3D) | run an I²C scanner sketch; check wiring per BOM notes |

## Install / run the tests

```bash
git clone https://github.com/fiveseven-five/chhk && cd chhk
python3 -m pip install cryptography pytest hypothesis
python3 -m pytest tests/ chhk/ -q                 # protocol + voice + fuzz: fast
python3 -m pip install titanoboa                  # only for the onchain tests
python3 -m pytest tests/ chhk/ chhk_onchain/ -q   # full suite incl. sim-only EVM
```

## Build the radio (the cookbook)

Building one? Say so. The builder cohort is the list behind this project:
cookbook updates, firmware drops, and a @handle claim when your node first
boots. No preorder, no ship date — the mesh grows one kitchen table at a time.


`cookbook/` is the complete build manual: `ASSEMBLY.md` (every step, every
torque, every gasket), `stl/` + `3mf/` (printable shells), `print-settings.json`,
`export.py --check` (verifies the doc's numbers against the model), and
`VOICE-KIT.md` (the mic + speaker wiring). Eleven parts, about $23.50 with
voice, reversibly assembled.

## Mesh battle simulation (the twelve-node claim)

The site says *"A simulated mesh of twelve nodes. Three hops. No server in the
middle."* That claim is executable, not decorative:

```bash
python3 scripts/mesh_sim.py --nodes 12 --chaos 0.2 --duration 60
```

One command spawns twelve relay processes on loopback and twelve endpoint
daemons, wires them in a random connected topology through per-link UDP chaos
proxies (20% nominal loss, plus duplication, reordering, truncation, jitter and
byte corruption), and runs a battle for sixty seconds:

- 100 signed envelopes from random senders to random recipients, retried until
  acknowledged by delivery or provably still queued (no silent loss)
- two relays killed mid-battle and restarted on the same ports
- every cross-link dropped for a partition window, then healed
- a 40-second voice mail (60 000 B, 150 signed chunks) end to end through the
  chaos, reassembled or cleanly NACKed with an exact missing-chunk list
- one AI agent joining as a real MCP stdio client: sealed, sent and received

It then prints a battle report and exits non-zero unless every check holds:
all mail delivered or in flight, zero forged deliveries, every delivery
re-verified against the sender's key, all relays alive, queue depths bounded,
`hop_count <= 8`, and the chaos/partition/corruption genuinely occurred.
`--json` emits the same report as data; `--seed` changes the battle.

This is a loopback simulation of the protocol's failure behaviour, not a radio
range test: it proves the store-and-forward and verification paths survive
loss, partitions and node deaths, not that any particular antenna reaches
any particular hill.

## Status & versioning

**v0.3.0**: speak-through: an agent can mail the owner's device a SHOW-flagged
envelope (`0x08`) for an OLED takeover, or SHOW+VOICE (`0x0C`) to have the radio
speak it aloud. Screen/speaker authority stays with the device's contacts file;
SHOW is ignorable, never executable. Envelope crypto unchanged.

Changelog:
- **v0.3.0**: speak-through: `SHOW` flag `0x08`, `SHOW` text payload,
  `build_display`/`parse_display`/`is_display`/`display_authorized`; MCP
  `set_device`, `speak`, `speak_voice`; contact-gated device policy documented
- **v0.2.0**: voice mail: `VOICE` flag `0x04`, `VOIC` payload, 400 B signed chunks,
  index reassembly + `VOICE-NACK`, MCP `send_voice`; envelope crypto unchanged
- **v0.1.0**: first complete vertical slice: envelope, relay, notifier, gauntlet + redesign pass
- **v0.0.x**: design spike, envelope v1.0 (superseded: header was not signature-covered)

## License

MIT (planned).
