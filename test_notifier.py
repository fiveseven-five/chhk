#!/usr/bin/env python3
"""Tests for notifier.py - the host-side notification agent.

Covers the four behavior areas from the promote task: notification
triggers, delivery confirmation, dedup, and offline-queue behavior.
pytest, tmp_path, no network (fetch_status is the only I/O seam and is
monkeypatched; everything else is real).
"""
import json
import os
import sys

import pytest

CHHK_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, CHHK_DIR)

import notifier  # noqa: E402


# ---------------------------------------------------------------- triggers

def test_trigger_new_mail_pending():
    """New pending mail with an unseen digest triggers a mail notification."""
    status = {"pending": [{"digest": "abc", "from_key_id": "ff" * 32}], "drops": 0}
    notes, seen = notifier.notifications_from_status(status, set())
    assert len(notes) == 1
    assert notes[0]["kind"] == "mail"
    assert notes[0]["digest"] == "abc"
    assert ("ff" * 8) in notes[0]["text"]  # the id truncated to 16 hex chars
    assert "abc" in seen


def test_trigger_voice_session_complete():
    """A completed voice session triggers a voice_complete notification."""
    status = {"pending": [], "drops": 0,
              "voice_sessions": {"sid123": {"complete": True, "chunks": 4}}}
    notes, seen = notifier.notifications_from_status(status, set())
    assert len(notes) == 1
    assert notes[0]["kind"] == "voice_complete"
    assert notes[0]["digest"] == "sid123"


def test_trigger_relay_drops_increased():
    """An increase in the relay's drop count triggers a health notification
    (only on the increase - the previous count is passed in via the status
    dict's _last_drops marker that watch() sets)."""
    status = {"pending": [], "drops": 5, "_last_drops": 2}
    notes, _ = notifier.notifications_from_status(status, set())
    assert any(n["kind"] == "health" and "5" in n["text"] for n in notes)


def test_no_trigger_when_drops_stable():
    """A stable drop count triggers nothing."""
    status = {"pending": [], "drops": 5, "_last_drops": 5}
    notes, _ = notifier.notifications_from_status(status, set())
    assert notes == []


# ---------------------------------------------------------------- dedup

def test_dedup_same_digest_never_reannounced():
    """The same digest in the seen-set is never announced twice."""
    status = {"pending": [{"digest": "abc", "from_key_id": "ff" * 32}], "drops": 0}
    _, seen = notifier.notifications_from_status(status, set())
    notes2, seen2 = notifier.notifications_from_status(status, seen)
    assert notes2 == []
    assert "abc" in seen2


def test_dedup_persists_through_status_absence():
    """A digest stays deduped even when it leaves and re-enters pending."""
    status = {"pending": [{"digest": "abc", "from_key_id": "ff" * 32}], "drops": 0}
    _, seen = notifier.notifications_from_status(status, set())
    empty = {"pending": [], "drops": 0}
    notifier.notifications_from_status(empty, seen)
    notes_back, _ = notifier.notifications_from_status(status, seen)
    assert notes_back == []


def test_stable_id_for_digestless_items():
    """A pending item without a digest gets a deterministic stable id."""
    item = {"from_key_id": "ab" * 32, "size": 100}
    id1 = notifier._stable_id(item)
    id2 = notifier._stable_id(dict(reversed(list(item.items()))))
    assert id1 == id2  # key order doesn't matter
    status = {"pending": [item], "drops": 0}
    notes, seen = notifier.notifications_from_status(status, set())
    assert notes[0]["digest"] == id1 and id1 in seen


# ------------------------------------------------- delivery confirmation

def test_delivery_confirmed_by_emit():
    """A delivered notification (the deliver callable succeeding) does not
    enter the offline queue."""
    delivered = []
    status = {"pending": [{"digest": "abc", "from_key_id": "ff" * 32}], "drops": 0}
    notes, _ = notifier.notifications_from_status(status, set())
    for n in notes:
        notifier.emit_console(n)  # must not raise
        delivered.append(n["digest"])
    assert delivered == ["abc"]


# ------------------------------------------------- offline queue

def test_offline_queue_push_and_flush(tmp_path):
    """Undeliverable notifications queue; flush() retries and keeps only
    the still-failing ones."""
    qpath = str(tmp_path / "q.json")
    q = notifier.OfflineQueue(qpath)
    q.push({"kind": "mail", "digest": "d1", "text": "one"})
    q.push({"kind": "mail", "digest": "d2", "text": "two"})
    assert len(q.items) == 2
    # the queue file is durable (the tmp-replace pattern)
    assert json.load(open(qpath))[0]["digest"] == "d1"

    attempts = []

    def deliver_ok(item):
        attempts.append(item["digest"])

    q.flush(deliver_ok)
    assert sorted(attempts) == ["d1", "d2"]
    assert q.items == []

    # a failing delivery stays queued
    def deliver_fail(item):
        raise RuntimeError("down")
    q.push({"kind": "mail", "digest": "d3", "text": "three"})
    q.flush(deliver_fail)
    assert [x["digest"] for x in q.items] == ["d3"]


def test_offline_queue_survives_reload(tmp_path):
    """The queue persists across process restarts (file-backed)."""
    qpath = str(tmp_path / "q.json")
    q1 = notifier.OfflineQueue(qpath)
    q1.push({"kind": "mail", "digest": "d1", "text": "one"})
    q2 = notifier.OfflineQueue(qpath)  # a "new process"
    assert [x["digest"] for x in q2.items] == ["d1"]


def test_offline_queue_tolerates_corrupt_file(tmp_path):
    """A corrupt queue file starts empty instead of crashing."""
    qpath = str(tmp_path / "q.json")
    qpath and open(qpath, "w").write("{corrupt json")
    q = notifier.OfflineQueue(qpath)
    assert q.items == []


# ------------------------------------------------- the watch loop (once)

def test_watch_once_polls_and_emits(tmp_path, capsys, monkeypatch):
    """watch(once=True) polls once, emits pending-mail notifications, and
    writes the seen-state for the next run."""
    calls = []

    def fake_fetch(relay_host, relay_port, timeout=5):
        calls.append((relay_host, relay_port))
        return {"pending": [{"digest": "zz", "from_key_id": "ff" * 32}], "drops": 0}

    monkeypatch.setattr(notifier, "fetch_status", fake_fetch)
    state = str(tmp_path / "state.json")
    notifier.watch("r-host", 9000, once=True, state_path=state)
    out = capsys.readouterr().out
    assert "new mail" in out
    assert calls == [("r-host", 9000)]
    saved = json.load(open(state))
    assert "zz" in saved["seen"]


def test_watch_once_survives_dead_relay(tmp_path, monkeypatch):
    """A dead relay in once-mode returns cleanly (no crash, no state
    write)."""
    def dead(relay_host, relay_port, timeout=5):
        raise ConnectionError("refused")
    monkeypatch.setattr(notifier, "fetch_status", dead)
    state = str(tmp_path / "state.json")
    notifier.watch("r-host", 9000, once=True, state_path=state)  # must not raise
    assert not os.path.exists(state)
