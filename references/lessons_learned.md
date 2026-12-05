# Lessons Learned: EXP-01 through EXP-10 (Sanitized Field Record)

> All project-specific host aliases, directory paths, dataset/method codenames, model names, venue details, and unpublished metrics have been replaced with generic placeholders (`<REMOTE_HOST>`, `<PROJECT_ROOT>`, `<OUTPUT_ROOT>`, `Dataset-A`, `Dataset-B`, `Baseline-X`, `Method-M`, etc.).

---

## 1. Master Index

| ID | Domain | Core Theme | Transferability |
|---|---|---|---|
| **EXP-01** | Research Quality / Resource Efficiency | Read-only inventory audit before launching training | Universal |
| **EXP-02** | Delegation / Failure Recovery | Atomic SSH turns + `write_file` + `scp` + `wc -c` byte assertion | Universal |
| **EXP-03** | Execution / Disk Management | `setsid -f ... </dev/null` detached launch + disable redundant `.pth` dumps | Universal |
| **EXP-04** | Scope Isolation / Human Oversight | Read-only upstream + non-blocking `HUMAN_REVIEW.md` queue | Universal |
| **EXP-05** | Scientific Integrity | Data manifest assertions, upstream label alignment, and sample spot-checks | Universal |
| **EXP-06** | Multi-Agent Observability | Break tool black-boxes with verbatim `stdout` & raw JSON evidence | Universal |
| **EXP-07** | Quota & Long-Run Resilience | Graceful pause, timer cleanup, zero-token `HANDOVER.md`, idempotent resume | Universal |
| **EXP-08** | Environment & Config Hygiene | Model catalog override checks & ASCII-only physical `cwd` preflight | Universal |
| **EXP-09** | Scheduling & Module Isolation | Explicit `sys.modules` binding + idle-GPU rebalancing on partial failure | Universal |
| **EXP-10** | Manuscript & Figure QA | Automated LaTeX/BibTeX/forbidden-term lint + multimodal per-figure inspection | Universal |

---

## 2. Detailed Case Records

### EXP-01: Inventory Audit Before Launching Any GPU Job
- **Scenario**: A multi-stage repository under `<PROJECT_ROOT>` accumulated dozens of historical `stage_a/`–`stage_b/` experiment directories and large volumes of saved weights, out of sync with draft paper tables. An initial review assumed two costly comparison suites (`Dataset-A` and `Baseline-X` runtime/memory curves) were missing.
- **Root Cause**: Paper drafts freeze snapshots earlier than exploratory code directories, causing researchers and agents to re-run already completed experiments from memory.
- **Solution & Impact**: Ran a read-only audit script (`inventory_audit.py`) across all `metrics.json` and checkpoint files, categorizing tasks into **Direct Extract**, **Zero-Retrain Eval**, and **New Run**. Both missing suites were recovered losslessly from existing outputs, saving significant GPU hours.
- **Portable Rule**: `Rule-Audit-First` — Never start a training job (>5 min) before completing a static directory inventory.

### EXP-02: Atomic SSH Turns + `scp` + `wc -c` vs. Timeouts, Escaping & 0-Byte Files
- **Scenario**: When a Windows Planner orchestrated a Linux Executor (`<REMOTE_HOST>`) via an MCP CLI tool, three failure modes occurred: (1) multi-step turns hit a 3-minute MCP timeout; (2) PowerShell double-quoted strings expanded `$VAR` expressions or mangled nested `\"` quotes; (3) piping PowerShell here-strings into `ssh "cat > file"` silently produced **0-byte files**, and **`python -m py_compile` exits 0 on an empty file**.
- **Root Cause**: Multi-hop SSH handshakes stack latency, PowerShell/Bash quoting rules collide, and `py_compile` checks syntax rather than non-emptiness.
- **Solution & Impact**:
  1. Cap every Executor call at **1 atomic action and <= 1 SSH round-trip** for fast, predictable turn latency.
  2. Write scripts locally via `write_file`, upload via `scp`, assert `wc -c <remote_file> > 0` before `py_compile`.
  3. Stream read-only analysis scripts via stdin (`Get-Content -Raw check.py | ssh <REMOTE_HOST> <PYTHON_BIN> -`) with zero remote temp files.
- **Portable Rules**: `Rule-Atomic-SSH`, `Rule-No-Inline-CodeGen-Over-SSH`.

### EXP-03: True Descriptor Detachment (`setsid -f`) & Disk Hygiene
- **Scenario**: Launching background GPU jobs via `subprocess.Popen` hung the SSH session until timeout because open `stdin`/`stdout`/`stderr` pipes kept OpenSSH waiting. Meanwhile, the remote server had tight free disk space, and full per-stage checkpoints consumed significant storage.
- **Root Cause**: OpenSSH refuses to exit while child processes hold pipe descriptors; default training scripts save full model and optimizer states per stage.
- **Solution & Impact**: Switched to `setsid -f env CUDA_VISIBLE_DEVICES=X <PYTHON_BIN> -u run.py </dev/null >run.log 2>&1` followed in the same command by `sleep 12 && nvidia-smi && ps -ef && tail run.log`. Disabled full `.pth` checkpoints for ablations/baselines, saving only compact JSON metrics and lightweight evaluation artifacts.
- **Portable Rules**: `Rule-Detached-Launch-Verify`, `Rule-Disk-Hygiene`.

### EXP-04: Immutable Upstream Isolation & Non-Blocking Human Review Queue
- **Scenario**: The researcher restricted all edits to `<OUTPUT_ROOT>`, while several methodological questions arose mid-run (citation verification, duplicate sample handling, validation set count discrepancies).
- **Root Cause**: Halting the entire GPU pipeline for every non-critical human decision wastes hours, yet editing upstream baselines silently corrupts trusted references.
- **Solution & Impact**: Kept `<PROJECT_ROOT>` strictly read-only (reusing upstream code via imports/wrappers inside `<OUTPUT_ROOT>`), and logged non-critical decisions in `HUMAN_REVIEW.md` with impact analysis and a recommended default—pausing only on Blocking Gates (scope violations, data corruption, quota exhaustion).
- **Portable Rules**: `Rule-Scope-Immutable-Upstream`, `Rule-Async-Human-Queue`.

### EXP-05: Data Manifest Assertions & Sample Spot-Checks
- **Scenario**: (1) A reordered evaluation script (`run_eval_ordered.py`) completed cleanly with plausible metrics, yet inspecting its output manifest revealed `split_order[0]` had silently fallen back to `split_a` instead of `split_b`—the underlying `data_loader.py` evaluated its order list statically at import time! (2) Cross-checking `Dataset-B` `val_annotations.json` against `upstream_gt.json` confirmed 100% label parity, backed by random raw sample/label spot-checks per split.
- **Root Cause**: Module-level global state silently overrides runtime config; aggregate scalar metrics hide silent sequence or label misalignments.
- **Solution & Impact**: Enforced code-level `assert` checks immediately after loader construction (order, disjointness, exact counts), persisted `data_manifest` (first/last IDs, SHA-256) to `metrics.json`, and made sample spot-checks mandatory for external datasets.
- **Portable Rules**: `Rule-Manifest-Assertions`, `Rule-Data-SpotCheck`.

### EXP-06: Breaking the Multi-Agent Black Box with Verbatim Evidence
- **Scenario**: Because the Planner cannot inspect the Executor's internal intermediate tool calls, qualitative Executor summaries ("run succeeded, metrics improved") risked masking subtle bugs—such as a trailing validation parameter error that crashed the last line of a script after `results.json` was written, or parameter-count mismatches against manuscript claims.
- **Root Cause**: Summarization across agent boundaries introduces lossy compression and hallucination risk unacceptable in peer-reviewed research.
- **Solution & Impact**: Injected a mandatory verbatim-evidence clause into every Executor prompt and required the Planner to directly read pulled JSON/log files before citing any decimal figure.
- **Portable Rule**: `Rule-Verbatim-Evidence`.

### EXP-07: Graceful Pause & Zero-Token Handover on Quota Exhaustion
- **Scenario**: When Executor API quota neared exhaustion while several GPU jobs were still running remotely, hard-stopping would have left active polling timers firing and the user without recovery instructions.
- **Root Cause**: Long-running GPU jobs outlive individual agent sessions and token budgets.
- **Solution & Impact**: Immediately cancelled active scheduled timers, stopped issuing Executor calls, and wrote `HANDOVER.md` containing exact verified completions, running PIDs, and zero-token local PowerShell `ssh`/`scp` commands for manual collection and idempotent resume.
- **Portable Rules**: `Rule-Graceful-Handoff`, `Rule-Idempotent-Resume`.

### EXP-08: Preflight Checks for Model Catalog & ASCII Working Directories
- **Scenario**: Two pre-execution failures blocked the Executor: (1) a configured model (`<UNAVAILABLE_MODEL>`) returned `model_not_in_accessible_catalog`, resolved by explicitly overriding `<EXECUTOR_MODEL>`; (2) a renamed/non-ASCII workspace path caused local sandbox `CreateProcessWithLogonW failed: 267` errors until an existing pure-ASCII `cwd` was passed explicitly.
- **Root Cause**: External CLI configs and IDE workspace folders drift across multi-day projects, and Windows sandbox/logon APIs are sensitive to missing or non-ASCII paths.
- **Solution & Impact**: Added explicit preflight checks for physical `cwd` existence, ASCII-only paths, accessible model overrides, and remote Python binary resolution.
- **Portable Rule**: `Rule-Preflight-Env`.

### EXP-09: Explicit `sys.modules` Binding & Idle-GPU Rebalancing
- **Scenario**: In a multi-GPU batch running queued sub-tasks, (1) `cwd=<PROJECT_ROOT>` caused `from trainer import ...` to import an older root-level `trainer.py` instead of `stage_b/trainer.py`, triggering an `unexpected keyword argument` crash; (2) mid-batch, most GPUs had gone idle due to minor bugs while one GPU was still busy on its last seed.
- **Root Cause**: Multi-stage research repos duplicate filenames across directories, making `sys.path` resolution order fragile; static `&&` chains amplify tail latency when one branch fails.
- **Solution & Impact**: Bound exact module paths via `importlib.util.spec_from_file_location` into `sys.modules`, then split the remaining failed sub-tasks evenly across all idle GPUs to finish alongside the busy GPU, eliminating idle tail wait time.
- **Portable Rules**: `Rule-Explicit-Module-Binding`, `Rule-Rebalance-On-Partial-Fail`.

### EXP-10: Automated LaTeX Linting + Multimodal Per-Figure Visual QA
- **Scenario**: While compiling a modular manuscript with multiple publication figures for `a top-tier peer-reviewed venue`, running `audit_paper.py` verified all citations and cross-references with zero dangling keys and zero leaked internal codenames (`InternalCodename`, `Exp-1A/1B`, `<STALE_METRIC>`). Subsequent multimodal inspection of all exported PNGs immediately caught overlapping subplot titles, legend-curve collisions, crowded scatter labels, excessive stitching margins, and a Matplotlib `mathtext` `\le` parsing error.
- **Root Cause**: Text/layout arithmetic in plotting code rarely guarantees visual clearance across font scales and library versions; LaTeX compilers do not flag stale internal terminology or uncited `.bib` entries.
- **Solution & Impact**: Paired `audit_paper.py --strict` with mandatory PNG rendering and visual inspection of every figure before delivery; rendered plots in the remote Conda environment when local plotting packages were absent.
- **Portable Rules**: `Rule-Manuscript-Lint`, `Rule-Visual-Figure-QA`.

---

## 3. Architecture Split: Skill Layer (V1) vs. Infrastructure Layer (V2)

| Layer | Problems Best Solved Here | Implementation |
|---|---|---|
| **Skill Specification Layer (V1 — This Repo)** | Task decomposition, `Audit-First` discipline, non-blocking human queue, verbatim evidence policy, scientific interpretation, graceful handover | `SKILL.md` 4-step state machine, `references/`, `templates/`, and stdlib `scripts/` |
| **Code Infrastructure Layer (V2 Roadmap)** | Eliminating SSH escaping/0-byte bugs structurally, stateful job tracking, OS-level path guards, reusable dataset manifest assertions | `SafeRemoteRunner`, `RunRegistry`, `PathGuard Hook`, `DatasetManifestVerifier` |
