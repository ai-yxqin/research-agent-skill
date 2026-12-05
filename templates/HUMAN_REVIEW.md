# Human Review Queue (`Rule-Async-Human-Queue`)

> **Protocol**: Separate researcher decisions into **Blocking Gates** vs. **Non-Blocking Items** so GPU pipelines never stall on minor choices.

## Decision Policy

- **Blocking Gate (HARD STOP)**: Scope violation outside `<OUTPUT_ROOT>`, irreversible file deletion, corrupted/contradictory source dataset, or Executor quota exhaustion. Agent MUST halt affected tasks immediately.
- **Non-Blocking Queue (LOG & CONTINUE)**: Evaluation convention choices, literature verification, figure styling, or hyperparameter preferences. Agent logs the item below with an impact analysis and recommended default, then continues independent work.

---

## Pending & Resolved Items

| ID | Topic | Blocking? | Impact Analysis | Recommended Default | Status (`PENDING` / `APPROVED` / `OVERRIDDEN`) | Human Decision |
|---|---|---|---|---|---|---|
| `HR-01` | Validation split sample count discrepancy (`N` vs. `M` samples) | `No` | Affects secondary table footnote only; primary metric delta < `0.1` | Report `N` matching official upstream manifest and document filter rule | `PENDING` | `—` |
| `HR-02` | Confirm citation metadata for `Baseline-X` | `No` | Affects Related Work BibTeX entry only; does not block experiments | Keep verified DOI entry and flag for author spot-check | `PENDING` | `—` |
| `HR-03` | Request to modify shared dataset file in `<PROJECT_ROOT>` | `Yes` | Violates `Rule-Scope-Immutable-Upstream` | Copy/transform inside `<OUTPUT_ROOT>` instead | `APPROVED` | Use `<OUTPUT_ROOT>` copy |
