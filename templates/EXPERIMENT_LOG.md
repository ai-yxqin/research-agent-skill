# Experiment Log & Asset Ledger

- **Project**: `<PROJECT_NAME>`
- **Remote Host**: `<REMOTE_HOST>`
- **Immutable Upstream**: `<PROJECT_ROOT>`
- **Writable Sandbox**: `<OUTPUT_ROOT>`
- **Last Updated**: `YYYY-MM-DD HH:MM`

---

## 1. Phase 1 Inventory Audit (`Rule-Audit-First`)

Generated via `python scripts/inventory_audit.py --root <PROJECT_ROOT>`. Classify every required result before launching any GPU run:

| Experiment / Baseline | Category (`Direct Extract` / `Zero-Retrain Eval` / `New Run`) | Existing Artifact Path | Checkpoint Size | Action Required |
|---|---|---|---|---|
| `Benchmark-A` (Eval Suite) | `Direct Extract` | `<PROJECT_ROOT>/stage_a/metrics.json` | `0.0 MB` | Extract JSON directly |
| `Baseline-X` Runtime & VRAM | `Zero-Retrain Eval` | `<PROJECT_ROOT>/stage_b/ckpt_last.pt` | `<SIZE>` | Run eval-only pass |
| `Method-M` (Ordered Split) | `New Run` | `—` | `—` | Queue with manifest assert |

---

## 2. Batch Execution Queue (`Rule-Detached-Launch-Verify`)

| Batch / Job ID | GPU | Script Path (in `<OUTPUT_ROOT>`) | Status (`QUEUED` / `RUNNING` / `DONE` / `FAILED`) | PID | Expected Output JSON | Notes |
|---|---|---|---|---|---|---|
| `B1-eval-seed0` | `0` | `<OUTPUT_ROOT>/run_eval.py` | `RUNNING` | `12345` | `<OUTPUT_ROOT>/eval_s0/metrics.json` | Health check passed (`12s`) |
| `B1-ablation-single` | `1` | `<OUTPUT_ROOT>/run_ablation.py` | `DONE` | `—` | `<OUTPUT_ROOT>/abl_s0/metrics.json` | Checkpoints disabled |

---

## 3. Manifest & Verbatim Evidence Anchors (`Rule-Manifest-Assertions` + `Rule-Verbatim-Evidence`)

Never record numbers from memory or Executor paraphrases. Anchor every claim to an inspected file and manifest hash:

| Claim / Table Cell | Verified Value | Manifest Assertion Summary | Raw Evidence File Path |
|---|---|---|---|
| `Method-M` on `Dataset-B` | `<VALUE>` | `split_order[0] == "split_b"`, `sha256: <HASH>` | `<OUTPUT_ROOT>/eval_s0/metrics.json` |
| `Baseline-Source` on `Benchmark-A` | `<VALUE>` | `n_samples == N`, zero overlap | `<PROJECT_ROOT>/stage_a/metrics.json` |
