# Persona: Non-Native Speaker
**Brief:** Read the English artifacts and flag unclear phrasing or jargon.

## Friction Points
1. **README.md — idiomatic expressions without definition.** Phrases like "out of the box" and "drop-in replacement" assume familiarity with tech English idioms.
2. **docs/DESIGN.md — passive voice obscures who does what.** Several design paragraphs use passive constructions ("the envelope is validated") without naming the actor, which confuses non-native readers.
3. **chhk/ relay code — variable names use abbreviations.** Names like `env`, `cfg`, `msg` are terse; a non-native speaker reading the code as documentation finds them hard to parse.

## Verdict
Accomplished. Every artifact contains at least one clarity gap for non-native English readers.
