# research-agent-skill

[![Version](https://img.shields.io/badge/version-v0.1.0-blue.svg)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/scripts-Python%203%20stdlib%20only-yellow.svg)](scripts/)

**[English](README.md)** | **[中文文档](README_CN.md)** | **[Protocol (EN)](SKILL.md)** | **[中文协议](SKILL_CN.md)**

A production-tested **Agent Skill** and dual-agent orchestration protocol (**Planner + Executor**) distilled from real ML/AI research workflows—from auditing messy historical experiment trees and running remote multi-GPU pipelines to shipping camera-ready LaTeX manuscripts.

---

## Why This Skill Exists

Multi-agent research automation often fails in silent, expensive ways:

1. **Wasted GPU Hours**: Agents re-run multi-day baselines from memory because paper drafts lag behind historical log directories.
2. **Silent 0-Byte & Escaping Failures**: Piping inline scripts over Windows PowerShell -> Linux SSH mangles `$VAR` expressions or creates 0-byte files—while `python -m py_compile` silently exits `0` on empty files.
3. **Silent Experiment Bias**: Module-level globals evaluated at `import` time cause reordered evaluation split experiments to silently run the default order.
4. **Black-Box Delegation**: Paraphrased subagent summaries ("metrics improved") hide trailing tracebacks, parameter mismatches, or stale metrics.
5. **Fragile Long Runs**: Quota exhaustion or partial GPU failures leave dangling timers, idle GPUs, and lost context.

`research-agent-skill` solves these with a **Progressive Disclosure** skill architecture (`SKILL.md` + `SKILL_CN.md` + `CUSTOM_RULES.md` + `references/` + `templates/`) and two zero-dependency Python CLI auditors (`scripts/`).

---

## Dual-Agent Architecture & 4-Step State Machine

```mermaid
flowchart LR
    U["Researcher / Author"] <-->|"Non-blocking queue (HUMAN_REVIEW.md)"| P["Planner Agent (Planning, Audit, QA)"]
    P -->|"1. Audit (inventory_audit.py)"| P
    P -->|"2. Plan & Assert (EXPERIMENT_LOG.md)"| P
    P -->|"3. Atomic Task + Verbatim Clause (1 SSH turn)"| E["Executor Agent (Remote CLI / GPU Ops)"]
    E -->|"scp + wc -c + setsid -f"| G["Remote GPU Node (<REMOTE_HOST>)"]
    G -->|"15s VRAM & log check"| E
    E -->|"Exact stdout / JSON paths"| P
    P -->|"4. Verify & Manuscript QA (audit_paper.py)"| M["Camera-Ready Paper & Figures"]
    P -.->|"Quota / Pause (HANDOVER.md)"| U
```

### Core Protocol Highlights

- **Audit Before Launch (`Rule-Audit-First`)**: Classify every target into *Direct Extract*, *Zero-Retrain Eval*, or *New Run* before allocating GPUs.
- **Deterministic Delivery (`Rule-No-Inline-CodeGen-Over-SSH`)**: Write locally, `scp` to `<OUTPUT_ROOT>`, assert `wc -c > 0` before `py_compile`, and detach via `setsid -f ... </dev/null`.
- **Non-Blocking Human Queue (`Rule-Async-Human-Queue`)**: Log non-critical decisions in `HUMAN_REVIEW.md` with recommended defaults and keep GPUs busy; hard-stop only on Blocking Gates.
- **Zero-Paraphrase Evidence (`Rule-Verbatim-Evidence`)**: Every claimed number is anchored to raw pulled JSONs or verbatim `stdout`.
- **Quota-Safe Handover (`Rule-Graceful-Handoff`)**: Cancel timers, make zero extra Executor calls, and write `HANDOVER.md` with zero-token local `ssh`/`scp` recovery commands.

---

## Real-World Case Study (Desensitized)

This workflow was forged during the iterative overhaul of an empirical ML/AI research manuscript targeting **a top-tier peer-reviewed venue**.

### Before vs. After (Independent AI Peer-Review Benchmark)

| Stage | Review Verdict | Key Diagnosis |
|---|---|---|
| **Baseline Draft (Before)** | High risk of **Major Revision or Reject** | Despite solid scientific honesty (multi-seed runs, negative results reported), suffered from **baseline completeness gaps**, **experimental competitiveness gaps**, and an **"AI lab-log" narrative style**. |
| **Skill-Guided Overhaul (After)** | **Ready for direct submission to a top-tier peer-reviewed venue** | Closed every critical gap with rigorous experimental loops, elevated theoretical framing, and coherent academic narrative—a qualitative leap in submission readiness. |

### Quantified Workflow Gains

- **Significant GPU hours saved**: Phase 1 inventory auditing (`inventory_audit.py`) recovered costly baseline suites directly from existing logs and checkpoints without re-training.
- **Zero silent SSH / 0-byte failures**: Switching from inline PowerShell SSH pipes to atomic `write_file + scp + wc -c` yielded fast, predictable turns with zero escaping or empty-file incidents.
- **Silent data-order bug intercepted**: Post-init manifest assertions (`Rule-Manifest-Assertions`) caught a reordered evaluation split that had silently evaluated in default order due to import-time module globals.
- **100% manuscript & figure consistency**: `audit_paper.py` verified all citations and cross-references with zero dangling keys or leaked internal codenames, while per-PNG multimodal inspection caught overlapping titles, legend collisions, and `mathtext` errors prior to submission.

---

## 3-Minute Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/ai-yxqin/research-agent-skill.git
cd research-agent-skill
```

### 2. Plug into Your Agent Environment

<details open>
<summary><b>Antigravity</b></summary>

Copy or symlink this folder into your global or workspace skills directory:
```bash
# Workspace-level skill
mkdir -p .agent/skills
cp -r research-agent-skill .agent/skills/research-agent-skill
```
Antigravity automatically discovers `SKILL.md` via YAML frontmatter and loads `references/` only when needed.

</details>

<details>
<summary><b>Codex CLI</b></summary>

Reference `SKILL.md` in your project `AGENTS.md` or copy into `~/.codex/skills/research-agent-skill/`:
```markdown
## Research Workflow
Follow `skills/research-agent-skill/SKILL.md` strictly for all remote GPU runs and manuscript QA.
```

</details>

<details>
<summary><b>Claude Code</b></summary>

Install into `.claude/skills/research-agent-skill/` (or reference from `CLAUDE.md`):
```bash
mkdir -p .claude/skills
cp -r research-agent-skill .claude/skills/research-agent-skill
```

</details>

<details>
<summary><b>Cursor</b></summary>

Add `SKILL.md` to `.cursor/rules/` (or reference `@SKILL.md` in Composer) and keep `templates/` inside your experiment `<OUTPUT_ROOT>`.

</details>

### 3. Customize Rules & Know Where Artifacts Live

- **Add Your Own Rules (`CUSTOM_RULES.md`)**: Edit [CUSTOM_RULES.md](CUSTOM_RULES.md) directly to add lab conventions, Slurm/cluster rules, or domain-specific checks without touching `SKILL.md`. Agents load it automatically in Phase 1.
- **Where Phase Artifacts Are Placed**: Your upstream `<PROJECT_ROOT>` and the skill folder remain untouched. All runtime files (`existing_inventory.md`, `EXPERIMENT_LOG.md`, `HUMAN_REVIEW.md`, `HANDOVER.md`, logs, and `metrics.json`) are placed inside `<OUTPUT_ROOT>/` (see the Phase-by-Phase Placement Map in [SKILL.md](SKILL.md)).

### 4. Run the Zero-Dependency CLI Auditors

Both scripts require **Python 3.8+ standard library only** (zero `pip install`):

```bash
# 1. Read-only inventory audit before launching GPUs (EXP-01)
python scripts/inventory_audit.py \
  --root /path/to/research-project \
  --output existing_inventory.md \
  --json-out existing_inventory.json

# 2. Strict LaTeX / BibTeX / Figure / Forbidden-term audit (EXP-10)
python scripts/audit_paper.py \
  --tex-dir ./manuscript \
  --forbid InternalCodename \
  --forbid Exp-1A \
  --check-figs \
  --check-unicode \
  --strict
```

---

## First-Time User Onboarding Guide (Single-Agent vs. Dual-Agent)

New to this workflow? Choose your setup mode below and complete the **Pre-Flight Lock-In** before sending your first prompt so the Agent can locate your project, understand the goal, and strictly obey your safety boundaries.

### Mode A vs. Mode B: Which Working Mode Fits You?

| Mode | Recommended Setup | How It Works |
|---|---|---|
| **Single-Agent Mode** | **Claude Code**, **Cursor**, or **Antigravity** solo | One Agent executes all 4 phases (`Audit -> Plan & Assert -> Run & Monitor -> Verify & Handover`) sequentially while still obeying every guardrail (`Rule-Audit-First`, `Rule-Scope-Immutable-Upstream`, `Rule-Manifest-Assertions`, `Rule-Manuscript-Lint`). Great for single-machine or interactive workflows. |
| **Dual-Agent Mode** | **Planner** (e.g., Antigravity) + **Executor** (e.g., Codex CLI via MCP) | **Strict trust separation**: the Planner audits assets, writes self-contained scripts locally, inspects raw outputs, and drafts the paper; the Executor runs atomic remote SSH/GPU commands (`<= 1 SSH round-trip`) and pastes verbatim `stdout`/JSON paths back. Ideal for long multi-GPU server runs. |

### Step 1: Initialize Templates & Lock In Guardrails (Pre-Flight Setup)

Before talking to the Agent, initialize your local workspace and sandbox `<OUTPUT_ROOT>` from `templates/`:

```bash
# 1. Copy config into your local ASCII working directory (gitignored)
cp templates/project_config.example.yaml ./project_config.yaml

# 2. Initialize runtime ledgers inside your writable <OUTPUT_ROOT>
mkdir -p <OUTPUT_ROOT>/audit <OUTPUT_ROOT>/scripts <OUTPUT_ROOT>/runs
cp templates/EXPERIMENT_LOG.md <OUTPUT_ROOT>/EXPERIMENT_LOG.md
cp templates/HUMAN_REVIEW.md   <OUTPUT_ROOT>/HUMAN_REVIEW.md
cp templates/HANDOVER.md       <OUTPUT_ROOT>/HANDOVER.md
```

**4-Item Pre-Flight Checklist** (fill into `project_config.yaml` before your first prompt):
1. **Project & ASCII `cwd`**: Confirm `local_ascii_cwd` and `<PROJECT_ROOT>` exist and contain no spaces or non-ASCII characters (`Rule-Preflight-Env`).
2. **Hard Scope Barrier**: List read-only directories under `immutable_upstream_dirs` (`<PROJECT_ROOT>`) and set a dedicated `writable_output_root` (`<OUTPUT_ROOT>`).
3. **Compute Target**: Verify `<REMOTE_HOST>` (or `localhost` in Single-Agent mode), `<PYTHON_BIN>`, and `available_gpu_ids`.
4. **Custom Rules (Optional)**: Add any lab/cluster rules into [CUSTOM_RULES.md](CUSTOM_RULES.md).

### Step 2: Copy-Paste Kickoff Prompts

<details open>
<summary><b>Option 1 — Single-Agent Kickoff Prompt</b></summary>

```text
Please read `SKILL.md` and `CUSTOM_RULES.md` (plus `project_config.yaml` in my workspace) and operate strictly in Single-Agent mode:
- Goal: <Describe your experiment/paper goal, e.g., complete missing ablations and audit the manuscript>.
- Read-only upstream (<PROJECT_ROOT>): <PATH_TO_PROJECT_ROOT> — DO NOT edit any file here.
- Writable sandbox (<OUTPUT_ROOT>): <PATH_TO_OUTPUT_ROOT> — place all new scripts, logs, and outputs here.
- Start with Phase 1 (Audit) ONLY:
  1. Verify local cwd, Python binary, and free disk space.
  2. Run `scripts/inventory_audit.py --root <PATH_TO_PROJECT_ROOT>` and classify all tasks into Direct Extract / Zero-Retrain Eval / New Run in `<OUTPUT_ROOT>/EXPERIMENT_LOG.md`.
  3. Stop and show me the audit table + proposed batch plan before launching any GPU job (>5 min).
```

</details>

<details>
<summary><b>Option 2 — Dual-Agent Kickoff Prompt (Planner + Executor)</b></summary>

```text
You are the Planner Agent following `SKILL.md` and `CUSTOM_RULES.md`; delegate remote SSH/GPU actions to the Executor Agent (`<EXECUTOR_MODEL>`).
- Config: Read `project_config.yaml` first for `<REMOTE_HOST>`, `<PYTHON_BIN>`, and GPU IDs.
- Hard Barrier: `<PROJECT_ROOT>` is strictly READ-ONLY. Every script, log, and metric output MUST live inside `<OUTPUT_ROOT>`.
- Delegation Rules: Enforce `Rule-Atomic-SSH` (1 action, <= 1 SSH round-trip per Executor turn), `write_file + scp + wc -c > 0` before `py_compile`, and `Rule-Verbatim-Evidence` (require exact stdout/log tails/JSON paths).
- Phase 1 First: Run preflight connectivity/disk checks and `scripts/inventory_audit.py`, populate `<OUTPUT_ROOT>/EXPERIMENT_LOG.md`, log any non-blocking questions in `<OUTPUT_ROOT>/HUMAN_REVIEW.md`, and present the verified plan before queueing GPUs.
```

</details>

---

## Repository Structure

```text
research-agent-skill/
├── SKILL.md                        # Core 4-step execution protocol (157 lines)
├── SKILL_CN.md                     # Synchronized Chinese protocol mirror
├── CUSTOM_RULES.md                 # User-extensible supplementary rules file
├── README.md                       # English documentation
├── README_CN.md                    # Chinese documentation
├── LICENSE                         # MIT License
├── .gitignore
├── references/
│   ├── lessons_learned.md          # Sanitized EXP-01 ~ EXP-10 field records
│   └── ssh_gpu_playbook.md         # Windows <-> Linux SSH, scp, setsid, sys.modules guide
├── templates/
│   ├── project_config.example.yaml # Host, path whitelist, GPU & model settings
│   ├── EXPERIMENT_LOG.md           # 3-tier inventory, batch queue & evidence ledger
│   ├── HUMAN_REVIEW.md             # Blocking gates vs. non-blocking decision queue
│   └── HANDOVER.md                 # Quota-safe pause & zero-token recovery commands
└── scripts/
    ├── inventory_audit.py          # Stdlib CLI: metric & checkpoint inventory scanner
    └── audit_paper.py              # Stdlib CLI: LaTeX/BibTeX/figure/codename linter
```

---

## V2 Roadmap (Infrastructure Layer)

V1 intentionally stays lightweight and prompt-portable. Planned V2 deterministic Python/Hook infrastructure modules:

- **`SafeRemoteRunner`**: Native `scp` + SHA-256 verification, `setsid -f` launch wrapper, automated 15s VRAM/log health probe, and SSH `ControlMaster` connection reuse.
- **`RunRegistry`**: Persistent `runs_registry.json` state store tracking `(job_id, script, pid, expected_output, status)` for automatic idempotent resume and multi-GPU dynamic work-queue rebalancing.
- **`PathGuard Hook`**: Pre-tool execution hook enforcing regex path whitelisting so remote writes can never escape `<OUTPUT_ROOT>`.
- **`DatasetManifestVerifier`**: Reusable library for split order/disjointness assertions, SHA-256 sample fingerprinting, and automated data/label spot-checks.

---

## License

Released under the [MIT License](LICENSE).
