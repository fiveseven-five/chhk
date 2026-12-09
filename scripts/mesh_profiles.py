"""The four demo profiles for mesh_sim.py — the dashboard's scripts.

Each profile is a full set of knobs plus the social events that make the scenario
legible: tags claimed, relays churned, priority mail, a tier crossing. The
simulator reads these; the dashboard replays the recording. No profile invents a
frame the simulator did not produce.

    python3 scripts/mesh_sim.py --profile sar --record /tmp/sar.json
"""
PROFILES = {
    "outing": {
        "title": "THE OUTING",
        "story": "Eight nodes on a Saturday hike. One relay dies. The canyon takes "
                 "the link for ninety seconds, scaled to 1.5.",
        "disclaimer": None,
        "nodes": 8, "chaos": 0.18, "duration": 12.0, "messages": 40,
        "voice_seconds": 12, "kill_count": 1, "partition_s": 1.5,
        "priority_ratio": 0.0,
        "tags": [("wren", 0), ("dax", 1), ("moss", 2)],
        "tag_waves": [],
        "churn": [],
        "tier": None,
    },
    "sar": {
        "title": "SAR / DEEP MOUNTAINS",
        "story": "Twelve nodes, two waves of node loss, a three second partition, "
                 "and a priority lane for the incident commander.",
        "disclaimer": "COMMS, NOT RESCUE. This is a simulation of a mesh. "
                      "It does not summon help.",
        "nodes": 12, "chaos": 0.34, "duration": 18.0, "messages": 60,
        "voice_seconds": 16, "kill_count": 2, "partition_s": 3.0,
        "priority_ratio": 0.35,
        "tags": [("ic", 0), ("sweep", 1), ("base", 2)],
        "tag_waves": [],
        "churn": [{"at": 6.0, "nodes": [3, 7], "down_s": 2.0},
                  {"at": 10.5, "nodes": [1, 9], "down_s": 2.5}],
        "tier": None,
    },
    "meetup": {
        "title": "REGIONAL MAKER MEETUP",
        "story": "Ten nodes in one hall. Everyone boots at once. Twenty four handle "
                 "claims in two waves, five of them collisions.",
        "disclaimer": None,
        "nodes": 10, "chaos": 0.14, "duration": 14.0, "messages": 50,
        "voice_seconds": 10, "kill_count": 1, "partition_s": 1.5,
        "priority_ratio": 0.05,
        "tags": [],
        "tag_waves": [
            [("wren", 0), ("dax", 1), ("moss", 2), ("kite", 3), ("ember", 4),
             ("wren", 5), ("dax", 6), ("moss", 7), ("kite", 8), ("juno", 9),
             ("ember", 0), ("juno", 1)],
            [("wren", 2), ("dax", 3), ("moss", 4), ("kite", 5), ("ember", 6),
             ("juno", 7), ("rook", 8), ("sable", 9), ("rook", 0), ("sable", 1),
             ("flint", 2), ("flint", 3)],
        ],
        "churn": [],
        "tier": None,
    },
    "ocean": {
        "title": "TRANS-OCEAN HELLO",
        "story": "A Denver node writes one hello to Vyper across an ocean. The mesh "
                 "carries it to a gateway. The gateway posts the digest. One scaled "
                 "block later the far side has the letter.",
        "disclaimer": None,
        "nodes": 6, "chaos": 0.10, "duration": 16.0, "messages": 24,
        "voice_seconds": 8, "kill_count": 1, "partition_s": 1.0,
        "priority_ratio": 0.10,
        "tags": [("denver", 0), ("vyper", 5)],
        "tag_waves": [],
        "churn": [],
        "tier": {"gateway": 0, "remote": 5, "block_s": 2.0, "jitter_s": 1.2,
                 "loss": 0.12},
    },
}


def names():
    return list(PROFILES)


def get(name):
    try:
        return PROFILES[name]
    except KeyError:
        raise ValueError("unknown profile %r (have: %s)"
                         % (name, ", ".join(PROFILES)))
