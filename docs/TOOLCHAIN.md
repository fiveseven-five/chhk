# CHHK onchain toolchain (installed 2026-12-04)

- `.venv/` (python 3.11): vyper 0.4.3, titanoboa (boa, local sim), pytest, slither 0.11.6
- `~/.foundry/bin/`: anvil 1.10.1 (local chain), cast, forge, chisel, solar
- Vyper formal-verification status: VERIFY FROM LIVE RELEASE NOTES before the contract task runs
  (do not cite the 'just formally verified' claim without a source — fold real status into DESIGN.md)

## Test policy (ethskills)
- Property tests: replay rejection, TTL boundary, event correctness, gas ceiling; fuzz TTL/commitment inputs
- No test that mirrors the implementation; slither must report no high/medium findings
- NO DEPLOYMENT in the 15-hour session: local simulated chain only; deploy is a separate operator gate
