"""Social surface tests: contacts, crews, group mail, @tag board, priority lane.

These are the tests the study promised. They run without sockets except the relay
lane test, which binds an ephemeral loopback port.
"""
import hashlib
import os
import sys
import time

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import envelope  # noqa: E402
import social  # noqa: E402


def _key():
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return priv, pub, hashlib.sha256(pub).hexdigest()


# ------------------------------------------------------------------ contacts

def test_contacts_add_authorize_and_rows(tmp_path):
    p = tmp_path / "contacts.json"
    c = social.Contacts(str(p))
    _, _, h = _key()
    r = c.add("Wren", h)
    assert r["changed"] is True
    assert c.authorized(h.upper()) is True
    assert c.authorized("00" * 32) is False
    rows = c.rows()
    assert rows[0]["name"] == "Wren"
    assert rows[0]["short"] == h[:4].upper()
    c.save()
    again = social.Contacts.load(str(p))
    assert len(again) == 1 and again.authorized(h)


def test_contacts_never_overwrite_a_name_silently(tmp_path):
    c = social.Contacts(str(tmp_path / "c.json"))
    _, _, h1 = _key()
    _, _, h2 = _key()
    c.add("wren", h1)
    try:
        c.add("wren", h2)
        raise AssertionError("a changed key must not overwrite")
    except social.ContactConflict as e:
        assert "verify out of band" in str(e)
    assert c.check("wren", h2) == "changed"
    c.add("wren", h2, replace=True)
    assert c.check("wren", h2) == "same"


def test_contacts_remove_requires_rotation(tmp_path):
    c = social.Contacts(str(tmp_path / "c.json"))
    _, _, h = _key()
    c.add("wren", h)
    out = c.remove("wren")
    assert out["removed"] is True and out["rotate"] is True
    assert "key transition" in out["next"]
    assert c.remove("wren")["removed"] is False


def test_corrupt_contacts_file_is_not_read_as_empty(tmp_path):
    p = tmp_path / "c.json"
    p.write_text("{not json")
    c = social.Contacts.load(str(p))
    assert c.corrupt is True
    assert len(c) == 0


# --------------------------------------------------------------------- crews

def test_crew_invite_is_an_ordinary_envelope_and_grants_membership(tmp_path):
    founder, fpub, fhash = _key()
    invitee, ipub, ihash = _key()
    crew = social.Crew.create("Trail Crew", "@trailcrew", members=[fhash])
    raw = crew.invite(ihash, founder)
    letter = social.open_crew_letter(raw, fpub, social.CREW_INVITE_MAGIC)
    joined = social.crew_from_letter(letter, members=[fhash, ihash])
    assert joined.group_hash_hex == crew.group_hash_hex
    assert joined.epoch == 1 and joined.tag == "trailcrew"
    # the letter is addressed to the invitee, signed by the founder
    d = envelope.parse(raw, fpub)
    assert d["recipient_key_hash"] == ihash
    # and the invitee can open mail addressed to the group
    mail = crew.seal("meet at the trailhead", founder)
    md = envelope.parse(mail, fpub)
    assert joined.accepts(md["recipient_key_hash"])
    assert md["payload"] == b"meet at the trailhead"


def test_crew_rekey_bumps_epoch_and_old_key_stops_opening_new_mail():
    founder, fpub, fhash = _key()
    _, _, ahash = _key()
    _, _, bhash = _key()
    crew = social.Crew.create("Cabin", "cabin", members=[fhash, ahash, bhash])
    old_hash = crew.group_hash_hex
    new, letters = crew.rekey(founder_priv=founder)
    assert new.epoch == 2
    assert new.group_hash_hex != old_hash
    assert len(letters) == 3
    for raw in letters:
        p = social.open_crew_letter(raw, fpub, social.CREW_REKEY_MAGIC)
        assert p["epoch"] == 2 and p["group_pub"] == new.group_pub
    fresh = crew.seal("after", founder)
    assert crew.accepts(envelope.parse(fresh, fpub)["recipient_key_hash"])
    assert new.accepts(envelope.parse(fresh, fpub)["recipient_key_hash"]) is False


def test_crew_json_roundtrip_keeps_the_door_key():
    crew = social.Crew.create("Makers", "makers", members=["ab" * 32])
    again = social.Crew.from_json(crew.to_json())
    assert again.group_hash_hex == crew.group_hash_hex
    assert again.tag == "makers"


def test_bad_tags_and_names_are_refused():
    for bad in ("", "@", "has space", "x" * 40, "emoji✨"):
        try:
            social.Crew.create("ok", bad)
            raise AssertionError("tag %r should fail" % bad)
        except ValueError:
            pass
    c = social.Contacts()
    c.add("a\nb", "ab" * 32)
    assert c.names() == ["a b"], "names normalize whitespace, never keep control chars"
    for bad in ("", " ", "x" * 40):
        try:
            c.add(bad, "ab" * 32)
            raise AssertionError("name %r should fail" % bad)
        except social.ContactError:
            pass


# --------------------------------------------------------------- relay lanes

def _relay(keys):
    from relay import Relay
    keydir = {h: priv.public_key() for priv, _pub, h in keys}
    return Relay(0, keydir=keydir)


def _mail(priv, pub, recipient, body, flags=0):
    return envelope.build(body, priv, pub, bytes.fromhex(recipient),
                          int(time.time()) + 600, os.urandom(16), flags=flags)


def test_priority_lane_orders_ahead_of_standard_mail():
    keys = [_key(), _key()]
    r = _relay(keys)
    sender, spub, _ = keys[0]
    _, _, rhash = keys[1]
    for i in range(3):
        r._ingest(_mail(sender, spub, rhash, b"standard %d" % i))
    for i in range(2):
        r._ingest(_mail(sender, spub, rhash, b"priority %d" % i,
                        flags=envelope.PRIORITY_FLAG))
    st = r.status()
    assert st["queue_depth"] == 5
    assert st["priority_queued"] == 2
    assert [h["prio"] for h in st["queue_head"][:5]] == [True, True, False,
                                                         False, False]
    r.sock.close()


def test_tag_first_claim_wins_and_collision_is_counted():
    keys = [_key(), _key()]
    r = _relay(keys)
    first, fpub, fhash = keys[0]
    second, spub, shash = keys[1]
    r._ingest(envelope.build_tag_claim("wren", first, fpub))
    st = r.status()
    assert st["tags"]["wren"]["key_id"] == fhash[:8]

    r._ingest(envelope.build_tag_claim("wren", second, spub))
    st = r.status()
    assert st["tags"]["wren"]["key_id"] == fhash[:8], "a live tag never changes hands"
    assert st["tag_conflicts"] == 1

    # the first claimant re-announcing is attendance, not a new claim
    r._ingest(envelope.build_tag_claim("wren", first, fpub))
    st = r.status()
    assert st["tag_conflicts"] == 1
    assert st["tag_claims"] == 1
    r.sock.close()


def test_tag_claims_are_never_queued_or_forwarded():
    keys = [_key()]
    r = _relay(keys)
    priv, pub, _ = keys[0]
    r._ingest(envelope.build_tag_claim("moss", priv, pub))
    assert r.status()["queue_depth"] == 0
    r.sock.close()
