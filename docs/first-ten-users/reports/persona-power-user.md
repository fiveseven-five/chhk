# Persona: Power User
**Brief:** Find every configuration knob and advanced feature CHHK exposes.

## Friction Points
1. **docs/DESIGN.md — configuration surface not catalogued.** The design doc describes architecture but does not list all config options, defaults, or their interactions.
2. **chhk/ envelope + relay code — no API reference.** There is no generated or hand-written API doc listing public methods, parameters, and return types for the relay module.
3. **chhk/notifier/ BOM — extension points undocumented.** The BOM describes the notifier's internal structure but does not explain how to extend or customize it for advanced use cases.

## Verdict
Partially accomplished. The power user found some knobs by reading source but had to reverse-engineer most of the surface area.
