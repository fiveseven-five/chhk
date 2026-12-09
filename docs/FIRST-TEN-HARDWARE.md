# FIRST TEN, ON THE HARDWARE SURFACE

2026-12-09. The ten-step script from `SOCIAL-SURFACE-STUDY.md` §6, run against
what exists: `study/device/device.py` renders, `ScreenStack` timings, and a
protocol harness over `chhk/social.py`, `chhk/envelope.py`, `chhk/relay.py`.

This is not a panel test. No cells, no case, no camera. Every "screen string"
below is the vector render at true pixel pitch. Every "observed" line is a
printed value from the harness or the screen selftest. Where the hardware is
missing, the step says so.

Method:

```
python3 study/device/device.py screens_selftest
python3 scripts/mesh_sim.py --profile sar --record /tmp/sar.json
.venv/bin/python  # social + envelope + relay harness, outputs quoted below
```

Screen sheet: `study/device/screens-sheet.svg`. Render it at 1600 px wide to
read the rows at 1x.

---

## Result table

| # | Step | Protocol | Screen | Verdict |
|---|---|---|---|---|
| 1 | Power on, cold | n/a | boot + MAIL | PASS (sim) |
| 2 | Create the account | key on first boot | `MAIL / NOTHING NEW / 0 Q` | PASS |
| 3 | Claim the handle | `TAG1` first claim | boot footer, `@tag` | PASS |
| 4 | Find a friend | `Contacts.add` | `PEOPLE`, 4-hex | PASS |
| 5 | See public groupnets | crew tag + `OPEN` | `NETS @TRAILCREW 4 OPEN` | PASS (render) |
| 6 | Make a private groupnet | `Crew.create`, `KEY` | `NETS @CABIN 2 KEY`, `E1` | PASS (render) |
| 7 | Invite a friend | `CRW1` letter | `NETS` row after one hop | PASS (protocol) |
| 8 | Invite an AI | agent key as contact | `PEOPLE`, same envelope | PASS (protocol) |
| 9 | Remove a friend | delete + `rotate: True` | no device gesture | PARTIAL |
| 10 | Group chat | group hash + `CRK1` E2 | `MAIL` row tagged with net | PARTIAL (UI) |

"PASS (render)" means the string renders and the layout gate passes. It does
not mean a node pushed live data into the screen. The rows are the study's demo
set.

---

## 1. Power on, cold

What works. Insert cells. The boot beat is `BOOT_MS = 660`. The stack reports
nothing at 659 ms and `boot_done` at 660 ms:

```
boot_ms 660
tick 659: None
tick 660: {'event': 'boot_done', 'state': 'mailbox', 'cut_ms': 240}
```

The boot frame is the existing `oled_frame("boot")`: wordmark at 2x, morse rail,
stepped, no easing. The OS lands on MAILBOX. `screens_selftest` confirms the
4-screen chain and 2 empty states.

What confuses. The 240 ms screen cut is a hard cut. A tester who expects a fade
reads the cut as a dropped frame. The study says fail if any fade appears. It
does not say how to tell a hard cut from a dropped frame without a scope.

Honest limit. This is a Python state machine, not firmware. The panel has not
run it. Contrast and viewing angle at 40 cm are specified, not measured.

---

## 2. Create the account

What works. No wizard. The node generates an Ed25519 key on first boot:

```
ed25519 pub 32B id 6d58220d
no passphrase, no email
```

Cold MAILBOX renders `MAIL`, `NOTHING NEW`, footer `0 Q`. No field asks for a
passphrase, an email, or a phone number.

What confuses. "No account" reads as "no identity" to a first tester. The key id
is 32 bytes; the screen shows four hex. The gap between the two is real and the
UI does not explain it.

Honest limit. The device holds no long-term key in v1. The node signs. The
screen is a screen. A tester who asks "where is my key" gets a true answer that
sounds like a dodge.

---

## 3. Claim the handle

What works. Hold the key at power-on. The node announces `TAG1 @wren`. The relay
pins, verifies, records, and never stores or forwards the claim:

```
tags=['wren'] claims=1 conflicts=0
```

A second key claims the same live tag. The relay counts the conflict and leaves
the holder:

```
holder=6d58220d conflicts=1
```

Re-announcing with the same key refreshes the clock. Attendance is the claim.
`TAG_TTL_S` is 900.

What confuses. The claim is relay-local. Two relays can hold the same tag for
different keys until the boards converge through re-announce. The screen shows
one `@tag`; it does not show which relay answered.

Honest limit. A tag is not a name service. It is a claim a relay remembers while
you keep showing up. A global handle does not exist, and the site says so.

---

## 4. Find a friend

What works. Two testers tap PEOPLE and read the fingerprint aloud:

```
PEOPLE
*WREN   4C2A   2H
 DAX    8B01   9M
 MOSS   77E3   1D
3 NAMES
```

The selection tick is the 2x2 spark at col 0. Add by name requires a key hash:

```
rows=1 auth=True
name+4hex required
```

`Contacts.add` refuses an existing name with a different key unless `replace` is
set. The refusal is the point. A silent overwrite turns a contact list into a
phishing list.

What confuses. Four hex is 16 bits. Read aloud across a noisy room, `8B01` and
`8601` are one consonant apart. The gate says fail if the fingerprint is shorter
than 4 hex. It does not say four hex is enough. It is a check, not a proof.

Honest limit. The comparison is out of band by design. A MITM present at first
contact can pin their own key. That is the TOFU trade. Operator-pinned keys take
precedence.

---

## 5. See the public groupnets

What works. GROUPNETS renders a public net with its member count and an `OPEN`
marker:

```
NETS                        1/4
@TRAILCREW   4   OPEN
@CABIN       2   KEY
1 OPEN BOARD
```

Open and keyed nets differ by the right marker at 1x. The footer says whether a
public intro exists.

What confuses. The member count and the marker share a 21-character row. A fourth
character in a net name pushes the marker. The render gate catches an overflow;
it does not catch a name that fits but crowds the marker.

Honest limit. These rows are demo data from `SCREEN_DEMO`. A live GROUPNETS
screen needs the app to push nets into the stack. That app is not built.

---

## 6. Make a private groupnet

What works. The founder creates a net with a group keypair, epoch 1, and a tag:

```
tag=@trailcrew epoch=1 hash=faf9ad59
E1, key pair
```

The row reads `@CABIN 2 KEY` with `E1` in the corner. The `KEY` marker means
possession of the seed is membership. The corner shows the epoch of the first
net only.

What confuses. Epoch is per net, but the corner is per screen. A second net on
E2 would not show its epoch. The study calls this out as a 3-row layout limit,
not a hidden feature.

Honest limit. A group key is an address and a membership token. It is not
encryption. Confidentiality is out of scope for v1 and the site states it.

---

## 7. Invite a friend

What works. The founder mails a `CRW1` letter addressed to the invitee's key
hash. The invitee opens it with the founder's public key:

```
tag=@trailcrew epoch=1 seed_match=True
CRW1 by mail
```

No server, no account, no rendezvous. The letter is ordinary signed mail. Add
the member to the roster before a rekey so the new epoch reaches them.

What confuses. The invite moves the seed. A tester expects an invite link or a
join request. There is neither. The envelope is the invite.

Honest limit. There is no crew-aware MCP tool. An agent can join by sealing to
the group hash, but the tool does not name crews. The flow works unnamed.

---

## 8. Invite an AI

What works. Add the agent's key id as a contact. Seal to it with the same
envelope as any correspondent:

```
auth=True payload=b'hello from the crew'
same envelope
```

The agent's MCP server holds its own key and pins yours on first write. No
scope, no token, no different envelope.

What confuses. The key id is 64 hex. A person types four. The pairing step is a
copy or a scan that the device does not have. The agent is easy; the handoff of
its key is manual.

Honest limit. `kb_search` is the fifth MCP tool. There is no `add_contact` tool
and no crew-aware tool. The agent can work the relay; it cannot manage the
address book.

---

## 9. Remove a friend

What works. Delete the entry. The contact layer returns the rotation demand:

```
removed=True rotate=True names=['agent']
entry gone, rotate
```

The node publishes a key transition signed by the old key. Relays that pinned
the old id record old to new. Mail for the old identity follows the rotation or
stops. The old key does not deliver to the removed identity.

What confuses. There is no remove gesture on the device. Removal is a companion
action. A tester holding only the radio looks for a delete and finds none. The
screen shows state; it does not edit state.

Honest limit. Remove rotates a node key. It cannot un-send mail that already
left. A copy on a relay or a peer is still a copy. The study lists the missing
gesture as gap 9, open.

---

## 10. Group chat

What works. Send one envelope addressed to the group hash. Possession of the
seed is membership. The MAILBOX row is tagged with the net name. Remove one
member and rekey:

```
members 1 letters 1 epoch 2
rekey magic b'CRK1' epoch 2
epoch 1->2
```

The `CRK1` letter carries the new seed to each remaining member. The old seed no
longer opens new mail. Old mail stays readable. It is mail, not a session.

What confuses. The MAILBOX row gives the net name 8 characters before the age
and unread flag. A long tag is cut. `E2` appears only in the GROUPNETS corner.
A tester watching MAILBOX cannot see the epoch change.

Honest limit. Group mail is not encrypted. The mesh carries it; a relay sees the
group hash and the sender. Remove plus rekey closes the future, not the past.

---

## What the ten steps prove, and what they do not

Proven at the protocol layer: contacts add and conflict, tag first-claim and
refusal, crew create and invite, invite open, agent as correspondent, contact
remove with rotate, rekey to epoch 2. Every line above is a printed value.

Proven at the screen layer: four screens fit the panel at true pixel pitch, two
empty states fit, boot and the tap/hold machine pass the selftest.

Not proven: a panel, a case, a battery, a radio link, a live app pushing rows
into the stack, a device-held key, encrypted group mail, and a remove gesture on
the device. The study's gap list already names these. This run does not close
them.

The two PARTIAL rows are the honest shape of v1. The protocol can remove and
rekey. The device can show the result. The hand that edits the list is a
companion, not the radio.
