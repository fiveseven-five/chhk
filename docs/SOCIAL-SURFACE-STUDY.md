# SOCIAL SURFACE STUDY — the five flows, the four demos, the ten first users

2026-12-09. This document is the build spec. Every row is either EXISTED before
this wave, BUILT in this wave, or MISSING and named as missing. Nothing here says
"planned" when it means "not written".

The bar is the operator's flow list: add a friend, remove a friend, group chat,
the UI for all of it, a node dashboard with four demo scenarios, the boot and OS
screen flow, and a first-ten hardware walkthrough (account, handle, find friends,
public groupnets, private groupnet, invite an AI).

---

## 0. Verdict in one paragraph

The mesh carries mail. It has no social surface: no contacts file, no crews, no
@tags, no queue priority, no screens past boot/idle/voice/send, and no dashboard.
The site says "crews: specified, not shipped" and that was honest. This wave
builds the protocol objects (`chhk/social.py`), the relay-side tag board and
priority lane, the four demo profiles in `mesh_sim.py`, the four OLED screens and
their scroll machine, and the dashboard. What still does not exist is a device
that holds a long-term key: v1 firmware signs on the node, the device is a screen
and a key. That boundary stays visible everywhere.

---

## 1. Inventory matrix

Legend: **E** = existed before this wave. **B** = built in this wave (named file).
**M** = missing, and stays missing (reason in §7).

| Flow | Protocol support | Device UI | Agent tool | Site surface |
|---|---|---|---|---|
| Add a friend, in person | **B** `social.Contacts.add(via="in-person")` | **B** CONTACTS row: name + 4-hex fingerprint + seen | **M** no `add_contact` MCP tool | **B** copy block: exchange keys in person |
| Add a friend, remote | **B** signed invite: `Crew.invite` carries the group secret; contact invite is a key announce + out-of-band fingerprint check | **B** CONTACTS empty state: `EXCHANGE KEYS IN PERSON` | **M** | **B** "or mail a signed invite" |
| Remove a friend | **B** `Contacts.remove` returns `rotate: True`; the node publishes a key transition (`envelope.build_key_transition`), the old id dies at relays | **B** CONTACTS shows the removed name gone next refresh | **M** | **B** "delete the entry and rotate" |
| Group chat: create | **B** `Crew.create`: group keypair, epoch 1, tag | **B** GROUPNETS screen, one row per net | **M** | **B** copy block |
| Group chat: invite | **B** `Crew.invite` → `CRW1` envelope addressed to the invitee's key hash, signed by the founder | **B** GROUPNETS row shows member count | **M** | **B** |
| Group chat: send / receive | **B** ordinary envelope addressed to `sha256(group_pub)`; possession of the group seed is membership; `Crew.open` | **B** MAILBOX row tagged with the net name | **M** (agent can seal to any recipient hash today, so group send works with `seal`; no crew-aware tool) | **B** |
| Group chat: remove / rekey | **B** `Crew.rekey` publishes `CRK1` epoch+1 to every remaining member; old key stops opening new mail | **B** GROUPNETS epoch marker (`E2`) | **M** | **B** |
| @handle claim | **B** `envelope.build_tag_claim` (`TAG1`), relay `tags` board, first claim wins, same-key re-announce refreshes, collision counted | **B** boot footer + GROUPNETS tag | **M** | **B** site already says "first boot, claim your handle" |
| Mailbox list | **E** queue + `status.digests` | **B** MAILBOX screen: sender, age, unread flag, footer queue depth | **E** `send`, `verify` | **M** no live mailbox on the site |
| KB view | **E** `kb_search` (FTS5) | **B** KB screen: article titles, page count | **E** `kb_search` | **E** agents section names it |
| Boot animation | **E** `oled_frame("boot")`: wordmark 2x + morse rail, stepped | **E** | n/a | **E** device renders |
| OS screen scroll | **M** before this wave | **B** `ScreenStack`: boot → mailbox → contacts → groupnets → kb; tap advances, hold ≥550 ms goes back; 240 ms cut, 660 ms boot | n/a | **B** dashboard shows the flow |
| Dashboard, 4 scenarios | **B** `mesh_sim.py --profile {outing,sar,meetup,ocean}` + `--record` frames | n/a | n/a | **B** `website-v2/dashboard.html` |
| First-ten walkthrough | **B** this doc §5, run against the built screens | **B** | n/a | **M** logged only, not published |

### What "protocol support" means at the wire

Nothing new is signed. Every social object is an ordinary CHHK envelope:

- a **contact** is a local file entry, never on a relay;
- a **crew invite** is a `CRW1` payload from the founder to the invitee's key hash;
- a **group message** is any payload addressed to the group hash;
- a **rekey** is a `CRK1` payload epoch+1 to each member;
- a **handle claim** is a `TAG1` payload to the well-known tag board id
  (`sha256(b"chhk:tagboard:v1")`), which the relay consumes like a key announce;
- a **priority send** sets flags bit `0x10`; the relay queues it ahead of
  standard mail at the same hop.

No server learns a name. A relay learns a tag and a key id, in the clear, and it
forgets the tag when the node stops announcing.

---

## 2. Protocol additions in detail

### 2.1 `chhk/social.py`

```
Contacts(path)
  .add(name, key_hash_hex, via="in-person", replace=False) -> {entry, changed, previous}
  .remove(name) -> {name, key_hash, removed, rotate: True}
  .check(name, key_hash_hex) -> "same" | "changed" | "new"
  .authorized(key_hash_hex) -> bool          # what display_authorized consumes
  .rows() -> [{name, key_hash, short, added, last_seen, via}]
  .save(path=None) / Contacts.load(path)

Crew.create(name, tag, seed=None)
Crew.from_seed(name, tag, seed, epoch=1, members=())
  .group_pub (32B), .group_seed (32B), .group_hash (32B), .tag, .epoch, .members
  .invite(invitee_hash, founder_priv, expires_in=86400) -> raw envelope
  Crew.open_invite(raw, my_pub, founder_pub) -> {name, tag, epoch, group_pub, group_seed}
  .seal(text, sender_priv, sender_pub, expires_at, nonce) -> raw envelope
  .rekey(new_seed, founder_priv, expires_in=86400) -> (new_crew, [raw, ...])
  Crew.open_rekey(raw, founder_pub) -> {epoch, group_pub, group_seed}
  .to_json() / Crew.from_json()
```

Rules that are tests, not prose:

1. `add` with an existing name and a different key raises `ContactConflict` unless
   `replace=True`. A silent overwrite is how a contact list becomes a phishing list.
2. `remove` always returns `rotate: True`. The rotation itself is the node's key
   transition, not a contact-file operation.
3. `Crew.open_invite` refuses a payload whose tag/epoch do not round-trip.
4. A group message verifies against the SENDER key and addresses the GROUP hash.
   Membership is `recipient == crew.group_hash and you hold the seed`.
5. A rekey bumps the epoch by exactly one and the old seed no longer opens new
   mail. Old mail stays readable: it is mail, not a session.

### 2.2 Relay

- `PRIORITY_FLAG = 0x10` (envelope constant). `Relay._ingest` inserts priority
  envelopes ahead of standard ones, preserving FIFO within each class.
- `TAG1` claims are control traffic: pinned, verified, recorded, never stored or
  forwarded. `Relay.tags` maps tag → {key_id, claimed_at}; `tag_conflicts` counts
  a second key claiming a live tag. Status exposes both plus `priority_queued`
  and a short `queue_head` (ordered `{prio}` list) so a test can prove the lane.
- A tag expires if the node does not re-announce inside `TAG_TTL_S` (default 900).
  Attendance is the claim.

### 2.3 What the relay still does not do

- It does not resolve names. A tag is not a name service; it is a claim a relay
  remembers while you keep showing up.
- It does not encrypt group mail. A group key is an address and a membership
  token. Confidentiality is out of scope for v1 and said so on the site.

---

## 3. The four demo scenarios as sim profiles

`mesh_sim.py` gains `--profile {outing,sar,meetup,ocean}` and `--record PATH`.
A profile sets the knobs below; explicit CLI flags still win.

| Knob | outing | sar | meetup | ocean |
|---|---|---|---|---|
| nodes | 8 | 12 | 10 | 6 |
| chaos | 0.18 | 0.34 | 0.14 | 0.10 |
| duration s | 12 | 18 | 14 | 16 |
| text envelopes | 40 | 60 | 50 | 24 |
| voice seconds | 12 | 16 | 10 | 8 |
| relays killed at start | 1 | 2 | 1 | 1 |
| partition s | 1.5 | 3.0 | 1.5 | 1.0 |
| churn waves (t, idxs, down_s) | none | (6.0,[3,7],2.0), (10.5,[1,9],2.5) | none | none |
| priority ratio | 0.0 | 0.35 | 0.05 | 0.10 |
| tag claims | 3 clean | 3 clean | 24 over 2 waves, 5 collisions | 2 clean |
| tier crossing | none | none | none | gateway 0 → remote 5, block 2.0 s, jitter 1.2 s, loss 0.12 |

### Scenario 1 — the outing (eight nodes, one dead relay, one short partition)

Story: a Saturday hike. Eight devices, a relay in a pack, one person's node
battery dies, the group walks through a canyon for 90 seconds (scaled to 1.5 s).

Sim work: nothing beyond the existing battle. Acceptance: the 13 base checks
pass, no silent loss, voice reassembles or NACKs cleanly.

### Scenario 2 — SAR, deep mountains, nodes dropping, priority lanes

Story: twelve nodes, two waves of node loss, a long partition, and a priority lane
for the incident commander. "Comms, not rescue" is on the dashboard, always.

Sim work: `_churn` thread kills and restarts relays on a timeline; `_priority_probe`
sends three standard envelopes then two priority envelopes to one relay during the
partition and reads `status.queue_head`; the head must read `[P,P,S,S,S]`. The
report records `priority_probe.ok` and observed mean latency per class (reported,
not gated: with 12 nodes and a 3 s partition, latency is dominated by topology).

Acceptance: base checks + `churn_survived` (every churned relay is alive at end,
no unexpected deaths) + `priority_lane` (probe order correct).

### Scenario 3 — regional maker meetup, handle-claim burst

Story: ten nodes in a hall, everyone boots at once, 24 handle claims in two
waves, five of them collisions on names already taken.

Sim work: `_tag_wave(claims)` sends `TAG1` envelopes; the profile lists
`(tag, node, wave)` triples. Acceptance: `tags` board on every relay shows the
first claimant for each contested tag, `tag_conflicts` equals the number of
deliberate collisions, and no tag changes owner.

### Scenario 4 — trans-ocean hello to Vyper via the Ethereum post office

Story: a node in Denver writes one short hello to a node across an ocean. The
local mesh carries it to a gateway. The gateway posts the digest to the
PostOffice tier. Two seconds later (one scaled block) the far relay is handed the
envelope bytes out of band and delivers it locally.

Sim work: `_tier_crossing` builds one envelope, records `digest`, posts it to an
in-process tier object that stores digests only, waits `block_s`, then sends the
raw envelope to the remote relay and polls for delivery. Acceptance:
`tier_crossed` (digest recorded, envelope delivered, payload absent from the
tier object) plus base checks.

### Report additions

```
"profile": "sar",
"social": {
  "tags": {"trailcrew": "ab12cd34", ...},
  "tag_conflicts": 0,
  "priority": {"probe_ok": true, "order": ["p","p","s","s","s"],
               "priority_mean_s": 0.42, "standard_mean_s": 0.61},
  "churn": [{"at": 6.0, "nodes": [3,7], "down_s": 2.0, "recovered": true}],
  "tier": {"posted": true, "delivered": true, "block_s": 2.0,
           "payload_onchain": false, "crossing_s": 2.31}
},
"frames": [...]      # only with --record
```

`--record` writes one JSON object: `{profile, meta, frames, events, report}`.
A frame is `{t, nodes:[{port, queue_depth, seen, peers, verify_failures,
priority_queued, tags}], delivered}` sampled every 500 ms. The dashboard replays
these frames. It never invents one.

---

## 4. Dashboard spec

`website-v2/dashboard.html`, one page, same loam/sand/spark system as the site.

- Mode tabs: OUTING · SAR · MEETUP · OCEAN. `?demo=outing` deep-links.
- Node grid: one cell per relay, spark dot when alive, loam when dead, queue
  depth as a 3-digit field, tag chip if claimed.
- Stat band: delivered / sent, in flight, lost, max queue, max hop, verify
  failures, priority mean vs standard mean (SAR only).
- Event rail: churn, partition, tag claim, tag collision, tier post, tier
  delivery, each timestamped from the recording.
- SAR carries a permanent line above the fold: `COMMS, NOT RESCUE. This is a
  simulation of a mesh. It does not summon help.` No other mode shows it.
- Replay controls: play/pause, scrub, speed 1x/4x. The page works from
  `data/dashboard-<profile>.json` with no server.
- Live mode: `?live=1&api=http://127.0.0.1:PORT` polls `/api/frames` from
  `scripts/dashboard_server.py`, which runs `mesh_sim.py --profile <name>` on
  demand. Deployed mode is replay only; the honest label says so.

Data contract: the recorder object above. The page validates `profile` and
`frames` and refuses to render a file that has neither.

---

## 5. Device screens and the scroll machine

One 128×64 grid, 5×7 font, cell pitch 1 px. Chrome on every screen:

```
row 0..13   wordmark "chhk" 2x at col 3        right: screen index 1x ("2/4")
row 14      1 px loam rule
row 16..29  Z0 title, 2x, col 3
row 30      1 px loam rule
row 32..59  list, 1x, 3 rows at pitch 9, col 3; selected row gets a 2x2 spark tick at col 0
row 60..63  footer, 1x, right-aligned count
```

### MAILBOX (screen 1)

- Z0 `MAIL`; right of it at 1x: `3 NEW`.
- Rows: `WREN    2H  NEW` — handle (8), age (3), unread flag. 21 chars fit.
- Empty: `NOTHING NEW` centered, footer `HOLD TO GO BACK`.
- Footer right: `3 Q` when the relay queue is non-empty.

### CONTACTS (screen 2)

- Z0 `PEOPLE` (6 chars at 2x = 72 of 128 units).
- Rows: `WREN   4C2A` — name, first 4 hex of the key id, `2H` last seen.
- Empty: `NO NAMES YET` + `EXCHANGE KEYS IN PERSON` at 1x rows 36 and 46.
- Footer: `3 NAMES`.

### GROUPNETS (screen 3)

- Z0 `NETS`; right at 1x: `E2` when the first net is on epoch 2.
- Rows: `@TRAILCREW  4` and right marker `OPEN` or `KEY`.
- Footer: `1 OPEN BOARD` when a public intro exists, else `NO OPEN BOARD`.

### KB (screen 4)

- Z0 `KB`; right at 1x: `812 P`.
- Rows: article titles, 21 chars, cut with `·` continuation.
- Footer: `KB_SEARCH`.

### Boot

Existing `oled_frame("boot")`: wordmark 2x, morse rail, 660 ms, stepped, no
easing. The OS opens on MAILBOX after the boot beat unless mail arrived during
sleep (then boot is skipped, one cut to MAILBOX).

### State machine (`ScreenStack`)

```
states: boot -> mailbox -> contacts -> groupnets -> kb
tap  (< 550 ms press)  : advance; kb -> mailbox (wrap)
hold (>= 550 ms press) : back; mailbox -> idle; idle -> record (unchanged)
timing: BOOT_MS = 660 (stepped), SCREEN_CUT_MS = 240 (cut in, no easing)
```

Hold-to-back applies only inside the OS scroll. Hold from idle still keys a voice
memo, which is the UX-SPEC contract. The two gestures never share a state.

---

## 6. First-ten hardware walkthrough

Run against `study/device/device.py` renders and the sim. Each step names the
screen row a tester must be able to read at 40 cm, and the failure it catches.

1. **Power on, cold.** Insert cells. Expect wordmark 2x + morse rail for 660 ms,
   then MAILBOX. Fail if any fade or easing appears; fail if boot runs longer
   than 700 ms.
2. **Create the account.** No wizard. The node generates an Ed25519 key on first
   boot; the screen shows `MAIL` / `NOTHING NEW` and the footer `0 Q`. Fail if a
   passphrase or email is requested anywhere.
3. **Claim the handle.** Hold the key at power-on (SETUP per UX-SPEC). The node
   announces `TAG1 @wren`; the relay board takes the first claim. Re-announce
   after 5 minutes and confirm the tag did not move. Fail if a second node can
   take a live tag.
4. **Find a friend.** Two testers tap CONTACTS and read the 4-hex fingerprint
   aloud to each other. Add by name. Fail if a name can be added without a key,
   or if the fingerprint is shorter than 4 hex.
5. **See the public groupnets.** GROUPNETS shows `@TRAILCREW 4 OPEN`. Fail if an
   open net cannot be told from a keyed net at 40 cm.
6. **Make a private groupnet.** Founder creates a net; the screen row reads
   `@CABIN 2 KEY` and epoch `E1`. Fail if the key marker is absent.
7. **Invite a friend.** Founder mails `CRW1`; invitee's GROUPNETS shows the net
   after one relay hop. Fail if the invite requires a server or an account.
8. **Invite an AI.** Add the agent's key id as a contact, then `seal` a message to
   it from the MCP server; the agent answers. Fail if the agent needs a scope,
   a token, or a different envelope.
9. **Remove a friend.** Delete the contact, rotate the node key. The removed key's
   next envelope is rejected at the relay. Fail if the old key still delivers.
10. **Group chat.** Send one envelope to the group hash; both members' MAILBOX
    rows show the net name. Remove one member, rekey to E2; the removed member's
    new mail does not open.

Findings are logged in `docs/FIRST-TEN-SOCIAL-WALKTHROUGH.md` with a PASS/FAIL
per step and the exact screen string observed.

---

## 7. Gap list ranked by demo impact

| # | Gap | Impact | Status |
|---|---|---|---|
| 1 | No contacts file, no crew object | every social flow is prose | **closed** `chhk/social.py` |
| 2 | No device list screens | the demo has no UI to show | **closed** 4 screens + stack |
| 3 | No dashboard | four scenarios cannot be seen | **closed** page + recorder + server |
| 4 | No priority lane | SAR story is a claim | **closed** flag 0x10 + probe |
| 5 | No @tag board | handle-claim burst is a claim | **closed** `TAG1` + relay board |
| 6 | No crew-aware MCP tool | agent can join a crew only by sealing to a hash | **open** (works, unnamed) |
| 7 | Device holds no long-term key | device cannot prove authorship | **open by design** (v1 node signs) |
| 8 | Group mail is not encrypted | confidentiality is not offered | **open, stated** on site |
| 9 | No remove-contact UI gesture | removal is a companion-app action | **open** (screen shows state only) |
| 10 | Dashboard is replay-only when deployed | live mode needs a local process | **open, labeled** |

---

## 8. Honest limits

- The four scenarios are simulations with scaled clocks, not field trials.
- The post-office crossing moves the envelope bytes out of band after the digest
  commitment; the real tier stores the digest only and the payload still travels
  by mesh. The sim does not pretend the chain carries the payload.
- Screen renders are vector at true pixel pitch, not photographs of a panel.
  Contrast and viewing angle are specified, not measured.
- "Remove a friend" removes a local entry and rotates a node key. It cannot
  un-send mail that already left.
