# Persona: Broken-Setup Victim
**Brief:** Start with a deliberately wrong setup and see if docs help you recover.

## Friction Points
1. **README.md — no troubleshooting or FAQ section.** When the setup is wrong, there is no "common mistakes" or "if you see X, try Y" guidance.
2. **docs/DESIGN.md — no recovery or fallback description.** The design doc assumes the happy path; it never describes what the system does when a component is misconfigured.
3. **chhk/ relay code — error messages are not documented.** The code raises exceptions with messages, but no doc lists them or suggests fixes.

## Verdict
Stalled. The victim could not self-recover from a bad config because no artifact provided a diagnostic path.
