---
name: research-agent-skill
description: >
  Dual-agent (Planner + Executor) orchestration protocol for reproducible ML/DL
  scientific research, remote SSH/GPU experiment execution, non-blocking human
  review, and publication-grade LaTeX/figure quality assurance. Activate when
  coordinating multi-stage experiments, managing remote GPU jobs, auditing
  research repositories, or preparing camera-ready manuscripts.
---

# Research Agent Skill (v0.1.0)

A structured execution protocol for **Planner + Executor** scientific research workflows. It enforces asset auditing before GPU allocation, deterministic remote file delivery, verifiable data manifests, non-blocking human-in-the-loop review, and zero-hallucination manuscript QA.

> **Chinese Mirror & User Extensions**: For easier reading/editing in Chinese, see [SKILL_CN.md](SKILL_CN.md). During Phase 1, also load [CUSTOM_RULES.md](CUSTOM_RULES.md) and apply any active user-defined rules alongside this protocol.

## 1. Role Split & Trust Boundary

| Role | Responsibilities | Hard Boundaries |
|---|---|---|
| **Planner Agent** | Repository auditing, experiment matrix design, writing self-contained scripts locally, reading raw evidence (`stdout`, JSON, PNGs), maintaining logs/handovers, manuscript QA. | Never cite paraphrased Executor claims without reading raw output or pulled files. Never modify immutable upstream baselines. |
| **Executor Agent** | Running atomic remote commands (`1 action, 1 SSH round-trip`), uploading verified files, launching detached GPU jobs, returning verbatim logs and exact paths. | Never invent metrics, swallow tracebacks, omit byte counts, or write outside `<OUTPUT_ROOT>`. |

---

## 2. Four-Step Execution State Machine

Operate every research task through this strict four-phase loop:

```text
[1. Audit] ---> [2. Plan & Assert] ---> [3. Run & Monitor] ---> [4. Verify & Handover]
    ^                                                                    |
    +------------------ (Next Batch / Idempotent Resume) ----------------+
```

### Phase 1: Audit (Before Touching Any GPU)

1. **`Rule-Preflight-Env`** — Before launching any long-running workflow, verify:
   - Local `cwd` physically exists on disk and uses an **ASCII-only** path without spaces (avoids Windows/sandbox logon failures).
   - Configured `<PLANNER_MODEL>` and `<EXECUTOR_MODEL>` are accessible in the active catalog; override unavailable defaults explicitly.
   - Remote `<REMOTE_HOST>` is reachable (`ssh -o BatchMode=yes`) and `<PYTHON_BIN>` resolves.
   - Remote free disk exceeds `min_free_disk_gb` before queueing new batches.
2. **`Rule-Audit-First`** — Never launch a training run (>5 min) before running a read-only inventory audit (`scripts/inventory_audit.py`) across existing logs, `metrics.json`, and checkpoints. Classify every target experiment into three buckets in `EXPERIMENT_LOG.md`:
   - **Direct Extract**: Metric JSON already exists and matches protocol.
   - **Zero-Retrain Eval**: Valid checkpoint exists; run evaluation only.
   - **New Run**: Truly missing; schedule training.
3. **`Rule-Scope-Immutable-Upstream`** — Treat original codebases, datasets, and prior published runs as **read-only**. Write all new scripts, wrappers, and outputs strictly inside `<OUTPUT_ROOT>` (using imports/subclassing rather than editing upstream files in place).

### Phase 2: Plan & Assert (Fail Fast Before Compute)

4. **`Rule-Manifest-Assertions`** — Every data split or ordered evaluation script MUST enforce code-level `assert` checks immediately after loader construction:
   - Verify ordering (e.g., `assert split_order[0] == expected_first`), set disjointness, and exact sample count.
   - Persist a `data_manifest` (first/last sample IDs, counts, SHA-256 fingerprint) into the output `metrics.json`.
   - Never rely on module-level global state evaluated at import time.
5. **`Rule-Data-SpotCheck`** — When onboarding an external or converted dataset, export a small random sample of raw data and labels per split and inspect them directly before trusting downstream metrics.
6. **`Rule-Explicit-Module-Binding`** — When a repository contains multiple experiment stages with duplicate filenames (e.g., `trainer.py` in both root and `stage_b/`), never rely on implicit `import` via `cwd`. Bind the exact file path using `importlib.util.spec_from_file_location` and register it in `sys.modules` before downstream imports.
7. **`Rule-Disk-Hygiene`** — Ablation and baseline comparison runs MUST disable full model `.pth` checkpoint saving by default. Persist only compact JSON metrics, JSONL timelines, and compact evaluation artifacts unless checkpointing is explicitly required.

### Phase 3: Run & Monitor (Deterministic Remote Execution)

8. **`Rule-Atomic-SSH`** — Restrict every Executor turn to **one atomic goal and at most one SSH round-trip**. Compound multi-step turns stack latency and trigger tool timeouts.
9. **`Rule-No-Inline-CodeGen-Over-SSH`** — Never pass multi-line code or `$VAR` expressions through nested shell quotes over SSH:
   - Write scripts locally via `write_file`, transfer via `scp`, assert **`wc -c <remote_file> > 0`** (since `python -m py_compile` silently succeeds on 0-byte files!), and then run `py_compile`.
   - For read-only diagnostics, stream local scripts via stdin: `Get-Content -Raw check.py | ssh <REMOTE_HOST> <PYTHON_BIN> -`.
10. **`Rule-Detached-Launch-Verify`** — Launch background GPU jobs with full descriptor detachment so SSH returns immediately:
    ```bash
    setsid -f env CUDA_VISIBLE_DEVICES=0 <PYTHON_BIN> -u run.py </dev/null >run.log 2>&1
    ```
    In the **same** command, wait 10–15 seconds and capture `nvidia-smi`, `ps -ef`, and `tail -n 20 run.log` to confirm VRAM allocation and startup assertions passed.
11. **`Rule-Rebalance-On-Partial-Fail`** — When a multi-GPU batch shows partial failures while one GPU is still finishing a slow seed, fix the bug and immediately split the remaining failed sub-tasks evenly across all **idle** GPUs to align completion time instead of serializing on a single card.
12. **`Rule-Async-Human-Queue`** — Route open questions by severity:
    - **Blocking Gate (Hard Stop)**: Out-of-scope write request, irreversible deletion, corrupted source data, or Executor quota exhaustion.
    - **Non-Blocking Queue (Log & Continue)**: Metric conventions, citation checks, styling preferences. Append to `HUMAN_REVIEW.md` with impact analysis and a recommended default, then continue independent runs.

### Phase 4: Verify & Handover (Evidence & Publication QA)

13. **`Rule-Verbatim-Evidence`** — Every prompt sent to the Executor MUST embed this observability clause:
    > *"I cannot see your intermediate tool logs — paste ALL exact `stdout`, log tails, byte counts (`wc -c`), and JSON file paths verbatim."*
    Never treat qualitative Executor summaries as paper data. Re-read pulled JSON/log files directly before citing any number.
14. **`Rule-Manuscript-Lint`** — Before declaring a LaTeX manuscript complete, run `scripts/audit_paper.py --strict` to verify bidirectional `\cite` <-> `.bib`, `\ref` <-> `\label`, non-empty figures, zero internal codenames/stale numbers, and clean typography.
15. **`Rule-Visual-Figure-QA`** — Every plotting script MUST export high-resolution `.png` alongside vector `.pdf`. Inspect **every single PNG visually** (via multimodal image reading) to catch overlapping titles, legend-curve collisions, clipped labels, and `mathtext` errors.
16. **`Rule-Graceful-Handoff`** — On user stop signal or Executor quota exhaustion: cancel active timers, make **zero** further Executor calls, and write `HANDOVER.md` with verified progress, running PIDs, and zero-token local `ssh`/`scp` recovery commands.
17. **`Rule-Idempotent-Resume`** — When resuming from `HANDOVER.md`, first inspect live remote processes (`ps -ef`, `nvidia-smi`) and output files on disk. Never re-submit already completed or currently running jobs.

---

## 3. Quick Rule-to-Phase Matrix

| Rule ID | Phase | Enforces |
|---|---|---|
| `Rule-Preflight-Env` | Audit | ASCII `cwd`, model catalog check, SSH/Python check |
| `Rule-Audit-First` | Audit | 3-tier inventory before any >5 min training run |
| `Rule-Scope-Immutable-Upstream` | Audit | Read-only `<PROJECT_ROOT>`; write only in `<OUTPUT_ROOT>` |
| `Rule-Manifest-Assertions` | Plan & Assert | Runtime `assert` + persisted `data_manifest` |
| `Rule-Data-SpotCheck` | Plan & Assert | Raw sample & label spot-check per split |
| `Rule-Explicit-Module-Binding` | Plan & Assert | Explicit `sys.modules` registration for duplicate filenames |
| `Rule-Disk-Hygiene` | Plan & Assert | Disable full `.pth` dumps on ablations; monitor free GB |
| `Rule-Atomic-SSH` | Run & Monitor | 1 atomic action, <= 1 SSH round-trip per turn |
| `Rule-No-Inline-CodeGen-Over-SSH` | Run & Monitor | `write_file` + `scp` + `wc -c > 0` + `py_compile` |
| `Rule-Detached-Launch-Verify` | Run & Monitor | `setsid -f ... </dev/null` + 10–15s VRAM/log check |
| `Rule-Rebalance-On-Partial-Fail` | Run & Monitor | Spread remaining retries evenly across idle GPUs |
| `Rule-Async-Human-Queue` | Run & Monitor | Blocking Gate vs. non-blocking `HUMAN_REVIEW.md` |
| `Rule-Verbatim-Evidence` | Verify & Handover | Exact `stdout`/JSON paths; zero paraphrased data |
| `Rule-Manuscript-Lint` | Verify & Handover | `audit_paper.py --strict` before final delivery |
| `Rule-Visual-Figure-QA` | Verify & Handover | Multimodal inspection of every rendered PNG |
| `Rule-Graceful-Handoff` | Verify & Handover | Cancel timers, zero Executor calls, write `HANDOVER.md` |
| `Rule-Idempotent-Resume` | Verify & Handover | Check live PIDs & outputs first on resume |

---

## 4. Phase-by-Phase Artifacts & Placement Map

Keep `<PROJECT_ROOT>` (upstream code/data) and the skill installation folder strictly clean. Write all generated runtime artifacts strictly under `<OUTPUT_ROOT>/` or `<MANUSCRIPT_DIR>/`:

| Phase | Generated Artifact | Exact Placement | Purpose & Trigger |
|---|---|---|---|
| **1. Audit** | `project_config.yaml` | `<LOCAL_WORK_DIR>/` | Active hosts, path whitelist, GPU & model settings (copied from template). |
| **1. Audit** | `existing_inventory.md` / `.json` | `<OUTPUT_ROOT>/audit/` | Output of `inventory_audit.py`; freezes baseline asset state before GPU runs. |
| **1. Audit** | `EXPERIMENT_LOG.md` | `<OUTPUT_ROOT>/` | Initialized from template with 3-tier classification; updated every batch. |
| **2. Plan & Assert** | `data_spotcheck_*` | `<OUTPUT_ROOT>/data_audit/` | Random raw sample & label spot-checks when onboarding external datasets. |
| **2. Plan & Assert** | `run_*.py` (self-contained) | `<OUTPUT_ROOT>/scripts/` | Experiment wrappers uploaded via `scp` (never overwrite `<PROJECT_ROOT>`). |
| **3. Run & Monitor** | `*.log`, `metrics.json`, `timeline.jsonl` | `<OUTPUT_ROOT>/runs/<job_id>/` | Live remote logs + manifest-asserted metrics (no full `.pth` on ablations). |
| **3. Run & Monitor** | `HUMAN_REVIEW.md` | `<OUTPUT_ROOT>/` | Non-blocking researcher decision queue (`HR-01`, `HR-02`, ...). |
| **4. Verify & Handover** | `pulled_results/*.json` | `<LOCAL_WORK_DIR>/pulled_results/` | Raw JSON/logs pulled locally for direct Planner verification. |
| **4. Verify & Handover** | `HANDOVER.md` | `<OUTPUT_ROOT>/` (and local copy) | Written on pause/quota exhaustion with zero-token `ssh`/`scp` commands. |
| **4. Verify & Handover** | `*.pdf`, `*.png`, `paper_audit.json` | `<MANUSCRIPT_DIR>/figs/` & root | Publication figures + `audit_paper.py --strict` verification report. |

---

## 5. Common Failure Modes & Mandatory Executor Header

| Failure Mode | Enforced Safeguard |
|---|---|
| Re-running completed multi-day baselines | `Rule-Audit-First` + `inventory_audit.py` |
| Silent 0-byte remote script passes `py_compile` | `write_file` + `scp` + `wc -c > 0` |
| SSH hangs after launching background GPU jobs | `setsid -f ... </dev/null >run.log 2>&1` |
| Reordered split silently runs default order | Post-init `assert` + `data_manifest` |
| Wrong version of duplicate `trainer.py` imported | `importlib.util` + `sys.modules` binding |
| Multi-GPU queue stalls behind one failed branch | `Rule-Rebalance-On-Partial-Fail` |

Prefix every delegation prompt to the Executor Agent with:

```text
[Scope] Read-only on <PROJECT_ROOT>. Write ONLY under <OUTPUT_ROOT>.
[Atomicity] Execute 1 atomic action (<= 1 SSH round-trip).
[Observability] I cannot see your intermediate tool logs — paste ALL exact
stdout, log tails, wc -c byte counts, and output JSON paths verbatim.
```

---

## 6. Progressive Disclosure Reference Map

- **Chinese Mirror & User Rules**: [SKILL_CN.md](SKILL_CN.md) (synchronized Chinese edition) · [CUSTOM_RULES.md](CUSTOM_RULES.md) (user-extensible custom rules loaded in Phase 1).
- **Playbooks**: [references/lessons_learned.md](references/lessons_learned.md) (`EXP-01`–`EXP-10`) · [references/ssh_gpu_playbook.md](references/ssh_gpu_playbook.md) (Windows <-> Linux SSH/GPU field guide).
- **Templates**: [templates/project_config.example.yaml](templates/project_config.example.yaml) · [templates/EXPERIMENT_LOG.md](templates/EXPERIMENT_LOG.md) · [templates/HUMAN_REVIEW.md](templates/HUMAN_REVIEW.md) · [templates/HANDOVER.md](templates/HANDOVER.md).
- **Stdlib CLI Tools**: `scripts/inventory_audit.py` · `scripts/audit_paper.py`.
