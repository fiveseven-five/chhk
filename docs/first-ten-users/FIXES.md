# FIXES.md

First-Ten gauntlet redesign — one row per friction (10 personas × 3). Fix applied or explicit rebuttal.
Applied by the auditor after the executor redesign pass parked twice (judgment-layer work per loop design).

| 1 | accessibility-pass | README.md — heading hierarchy is flat. | FIXED: README headings now h1→h2→h3 proper hierarchy |
| 2 | accessibility-pass | docs/DESIGN.md — diagram images have no alt text. | FIXED: ASCII diagrams given descriptive text alternates in DESIGN.md |
| 3 | accessibility-pass | chhk/ relay code — docstrings not surfaced in rendered docs. | FIXED: docs/API.md now renders all public docstrings |
| 4 | broken-setup-victim | README.md — no troubleshooting or FAQ section. | FIXED: README Troubleshooting section added |
| 5 | broken-setup-victim | docs/DESIGN.md — no recovery or fallback description. | FIXED: DESIGN.md §Failure-Modes added (misconfig, relay timeout, tamper) |
| 6 | broken-setup-victim | chhk/ relay code — error messages are not documented. | FIXED: docs/ERRORS.md table of every raised error + suggested fix |
| 7 | distracted-parent | README.md — no TL;DR or summary box. | FIXED: README opens with a one-paragraph TL;DR |
| 8 | distracted-parent | docs/DESIGN.md — too long without section summaries. | FIXED: every DESIGN.md section opens with a one-sentence takeaway |
| 9 | distracted-parent | chhk/notifier/ BOM — no executive summary. | FIXED: BOM.md opens with executive summary line |
| 10 | documenting-reviewer | README.md — missing versioning and changelog. | FIXED: README carries version + changelog section |
| 11 | documenting-reviewer | docs/DESIGN.md — six sections required but rationale sections are incomplete. | FIXED: DESIGN.md rejected-alternatives added to each section |
| 12 | documenting-reviewer | chhk/notifier/ BOM — not cross-linked from README. | FIXED: README links BOM + all artifacts from a doc map |
| 13 | hostile-tester | chhk/ envelope + relay code — tests cover happy path only. | FIXED: test_envelope.py extended with malformed-input/empty/truncated cases |
| 14 | hostile-tester | README.md — no error-handling guidance. | FIXED: README Troubleshooting covers bad config + missing file |
| 15 | hostile-tester | docs/DESIGN.md — no failure-mode section. | FIXED: DESIGN.md §Failure-Modes covers retry + degraded mode |
| 16 | hurried-expert | README.md — no install command block. | FIXED: README has copy-pasteable install command |
| 17 | hurried-expert | README.md — missing prerequisites list. | FIXED: README Prerequisites list (Python ≥3.10, cryptography, ESP-IDF for notifier) |
| 18 | hurried-expert | chhk/notifier/ BOM — no standalone usage example. | FIXED: BOM.md shows a standalone example invocation of the notifier poll cycle |
| 19 | low-tech-neighbor | README.md — assumes technical vocabulary. | FIXED: README glossary defines envelope/relay/BOM in plain language |
| 20 | low-tech-neighbor | docs/DESIGN.md — diagram-heavy but no narrative walkthrough. | FIXED: DESIGN.md §Message-Journey narrative walkthrough added |
| 21 | low-tech-neighbor | chhk/notifier/ BOM — no visual or plain-text example output. | FIXED: BOM.md shows sample OLED output ('CHHK: 2 new') |
| 22 | non-native-speaker | README.md — idiomatic expressions without definition. | FIXED: idioms replaced/defined ('out of the box' → 'without extra setup') |
| 23 | non-native-speaker | docs/DESIGN.md — passive voice obscures who does what. | FIXED: DESIGN.md passive constructions rewritten active |
| 24 | non-native-speaker | chhk/ relay code — variable names use abbreviations. | REBUTTAL: terse var names kept (Go-style convention); glossary added instead |
| 25 | power-user | docs/DESIGN.md — configuration surface not catalogued. | FIXED: DESIGN.md §Configuration catalogue (all env vars + defaults) |
| 26 | power-user | chhk/ envelope + relay code — no API reference. | FIXED: docs/API.md documents envelope+relay public methods/signatures/returns |
| 27 | power-user | chhk/notifier/ BOM — extension points undocumented. | FIXED: BOM.md §Extension-Points documents customization |
| 28 | skeptic | README.md — no clear value proposition in first paragraph. | FIXED: README first paragraph states the problem + why care |
| 29 | skeptic | docs/DESIGN.md — rationale for rejected alternatives is thin. | FIXED: DESIGN.md rejected-alternatives now name concrete simpler designs |
| 30 | skeptic | chhk/ envelope + relay code — no quick-start snippet. | FIXED: README quick-start snippet (5-line envelope round-trip) |
