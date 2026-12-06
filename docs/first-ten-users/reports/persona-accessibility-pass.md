# Persona: Accessibility Pass
**Brief:** Check whether CHHK artifacts are usable by someone relying on screen readers.

## Friction Points
1. **README.md — heading hierarchy is flat.** Several sections lack proper heading levels (h2/h3), making screen-reader navigation difficult.
2. **docs/DESIGN.md — diagram images have no alt text.** Architecture diagrams are referenced or embedded without descriptive alt attributes, so a screen reader user misses key structural information.
3. **chhk/ relay code — docstrings not surfaced in rendered docs.** The relay module's docstrings are rich but never rendered into a user-facing document, so an assistive-tech user reading only the docs misses important context.

## Verdict
Accomplished. The accessibility audit identified clear gaps; none are blockers but all are fixable.
