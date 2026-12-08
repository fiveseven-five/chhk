"""L2 LAN battle: chaos proxy behaviour + a real 10-node mesh battle.

These tests are unusual: the second one runs an actual 14-second battle with
10 relay processes, 10 endpoint daemons, an MCP stdio agent, a partition, two
relay kills, 100 signed envelopes and a 40-second voice mail (150 chunks)
through lossy/duplicating/corrupting/truncating/reordering UDP proxies.

The assertions are the product claim: no silent loss, no forged delivery, no
crash, bounded queues, hop limit respected, voice reassembled or cleanly
NACKed, and an agent that really spoke MCP.
"""
import os
import socket
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.join(ROOT, "chhk"))

import chaos_proxy  # noqa: E402
import mesh_sim  # noqa: E402


class _Sink:
    """A UDP receiver that records datagrams for a bounded time."""

    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(0.5)
        self.port = self.sock.getsockname()[1]

    def get(self):
        try:
            return self.sock.recvfrom(65535)[0]
        except socket.timeout:
            return None

    def close(self):
        self.sock.close()


def _sender():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    return s


def test_chaos_pipe_drops_loses_and_partitions():
    sink = _Sink()
    pipe = chaos_proxy.ChaosPipe(sink.port, {"loss": 1.0}, seed=1)
    c = _sender()
    try:
        c.sendto(b"mail", ("127.0.0.1", pipe.port))
        assert sink.get() is None, "loss=1.0 leaked a datagram"
        assert pipe.stats()["dropped"] == 1

        pipe.config["loss"] = 0.0
        c.sendto(b"mail", ("127.0.0.1", pipe.port))
        assert sink.get() == b"mail"

        pipe.set_blocked(True)
        c.sendto(b"mail", ("127.0.0.1", pipe.port))
        assert sink.get() is None, "blocked pipe leaked a datagram"
        assert pipe.stats()["blocked_drop"] == 1

        pipe.set_blocked(False)
        c.sendto(b"mail", ("127.0.0.1", pipe.port))
        assert sink.get() == b"mail"
    finally:
        c.close()
        pipe.stop()
        sink.close()


def test_chaos_pipe_duplicates_corrupts_and_truncates():
    sink = _Sink()
    pipe = chaos_proxy.ChaosPipe(sink.port, {"dup": 1.0}, seed=2)
    c = _sender()
    try:
        c.sendto(b"the quick brown fox", ("127.0.0.1", pipe.port))
        first, second = sink.get(), sink.get()
        assert first == second == b"the quick brown fox"

        pipe.config.update({"dup": 0.0, "corrupt": 1.0, "corrupt_bytes": 4})
        c.sendto(b"0123456789abcdef", ("127.0.0.1", pipe.port))
        got = sink.get()
        assert got is not None and len(got) == 16 and got != b"0123456789abcdef"

        pipe.config.update({"corrupt": 0.0, "truncate": 1.0})
        c.sendto(b"0123456789abcdef", ("127.0.0.1", pipe.port))
        got = sink.get()
        assert got is not None and 0 < len(got) < 16
    finally:
        c.close()
        pipe.stop()
        sink.close()


def test_battle_ten_nodes_all_checks_green():
    report = mesh_sim.Battle(nodes=10, chaos=0.2, duration=14.0, seed=11,
                             text_messages=100).run()
    assert report["ok"] is True, report["failures"]

    tr = report["traffic"]
    assert tr["text_sent"] == 100
    assert tr["text_delivered"] == 100
    assert tr["text_lost"] == 0
    assert tr["retransmissions"] > 0          # partitions/deaths really cost retries

    d = report["deliveries"]
    assert d["forged"] == 0
    assert d["verified"] == d["total"] > 0
    assert d["max_hop"] <= 8

    rl = report["relays"]
    assert rl["alive"] == 10
    assert rl["unexpected_deaths"] == []
    assert len(rl["killed_and_restarted"]) == 2
    assert rl["max_queue_seen"] <= 4096
    assert rl["end_max_queue"] <= 4096

    v = report["voice"]
    assert v["chunks"] == 150 and v["chunks_delivered"] == 150
    assert v["complete"] is True
    assert v["reassembled_bytes"] == v["expected_bytes"] == 60000

    a = report["agent"]
    assert a["mcp_stdio"] is True
    assert a["outbound_delivered"] == 3
    assert a["inbound_delivered"] >= 1
    assert "seal" in a["tools"] and "send" in a["tools"]

    c = report["chaos_stats"]
    assert c["dropped"] > 0 and c["blocked_drop"] > 0
    assert c["corrupted"] > 0 and c["truncated"] > 0
    assert all(report["checks"].values()), report["checks"]


def test_visitor_command_documents_the_site_claim():
    out = subprocess.run([sys.executable, os.path.join(SCRIPTS, "mesh_sim.py"), "--help"],
                         capture_output=True, text=True, timeout=30)
    assert out.returncode == 0
    for flag in ("--nodes", "--chaos", "--duration"):
        assert flag in out.stdout
    readme = open(os.path.join(ROOT, "README.md")).read()
    assert "mesh_sim.py --nodes 12 --chaos 0.2 --duration 60" in readme
