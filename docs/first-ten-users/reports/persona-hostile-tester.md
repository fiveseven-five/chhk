# Persona: Hostile Tester
**Brief:** Try to break CHHK by following instructions literally and probing edge cases.

## Friction Points
1. **chhk/ envelope + relay code — tests cover happy path only.** The hostile tester looks at the test suite and finds no tests for malformed input, empty envelopes, or relay timeout scenarios.
2. **README.md — no error-handling guidance.** When something goes wrong (bad config, missing file), the README offers no troubleshooting section, leaving the tester guessing.
3. **docs/DESIGN.md — no failure-mode section.** The design doc describes the ideal flow but never addresses what happens on partial failure, retry logic, or degraded mode.

## Verdict
Accomplished. The hostile tester found three categories of fragility; each maps to a concrete artifact gap.
