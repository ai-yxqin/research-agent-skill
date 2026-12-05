# SSH & GPU Execution Playbook (Windows <-> Linux)

Operational reference for executing `SKILL.md` Phase 1–3 on remote Linux GPU servers from a Windows PowerShell Planner environment.

---

## 1. Preflight Environment Checks (`Rule-Preflight-Env`)

Before dispatching any Executor turn, verify:

1. **Local workspace path is physical and ASCII-only**:
   ```powershell
   Test-Path -Path "C:\path\to\ascii_workspace" -PathType Container
   ```
   Avoid spaces and non-ASCII characters in local `cwd` to prevent sandbox `CreateProcessWithLogonW` errors.

2. **Non-interactive SSH connectivity & remote Python**:
   ```powershell
   ssh -o BatchMode=yes -o ConnectTimeout=10 <REMOTE_HOST> "which <PYTHON_BIN> && <PYTHON_BIN> --version"
   ```

3. **Remote disk & GPU baseline**:
   ```powershell
   ssh -o BatchMode=yes <REMOTE_HOST> "df -h <OUTPUT_ROOT> && nvidia-smi --query-gpu=index,name,memory.free,utilization.gpu --format=csv,noheader"
   ```
   Abort new checkpoint-heavy runs if free disk drops below your `min_free_disk_gb` threshold (`Rule-Disk-Hygiene`).

---

## 2. Deterministic File Delivery (`Rule-No-Inline-CodeGen-Over-SSH`)

### Pattern A: Uploading Scripts for Execution (`write_file` -> `scp` -> `wc -c` -> `py_compile`)

Never embed multi-line Python or `$VAR` expressions inside PowerShell `ssh "..."` strings.

```powershell
# 1. Write the script locally using structured file tools (e.g., local_run.py)
# 2. Upload deterministically to <OUTPUT_ROOT>
scp local_run.py <REMOTE_HOST>:<OUTPUT_ROOT>/local_run.py

# 3. Verify non-zero byte count BEFORE py_compile (py_compile passes on 0-byte files!)
ssh <REMOTE_HOST> "wc -c <OUTPUT_ROOT>/local_run.py && <PYTHON_BIN> -m py_compile <OUTPUT_ROOT>/local_run.py"
```

### Pattern B: Zero-Residue Read-Only Diagnostics via Stdin Pipe

For inspection scripts that should leave zero temporary files on `<REMOTE_HOST>`:

```powershell
Get-Content -Raw local_inspect.py | ssh <REMOTE_HOST> <PYTHON_BIN> -
```

---

## 3. Detached GPU Launch & 15s Dual-Factor Health Check (`Rule-Detached-Launch-Verify`)

Always detach stdin/stdout/stderr with `setsid -f` and `</dev/null` so OpenSSH returns cleanly, then verify both **GPU memory allocation** and **startup assertion logs** within the same atomic turn:

```bash
mkdir -p <OUTPUT_ROOT>/logs && \
setsid -f env CUDA_VISIBLE_DEVICES=0 <PYTHON_BIN> -u <OUTPUT_ROOT>/run_exp.py \
  </dev/null ><OUTPUT_ROOT>/logs/exp0.log 2>&1 && \
sleep 12 && \
nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader && \
ps -ef | grep -E "run_exp.py" | grep -v grep && \
tail -n 20 <OUTPUT_ROOT>/logs/exp0.log
```

**Checklist for a healthy launch**:
- `ps -ef` shows the live Python PID.
- `nvidia-smi` shows VRAM climbing above idle baseline (or log shows active data loading).
- `tail -n 20` confirms manifest `assert` statements passed with no `Traceback`.

---

## 4. Preventing `sys.path` Module Shadowing (`Rule-Explicit-Module-Binding`)

Multi-stage research repositories often contain duplicate module names across folders (`<PROJECT_ROOT>/trainer.py` vs. `<PROJECT_ROOT>/stage_b/trainer.py`). When launching scripts from `<PROJECT_ROOT>` or `<OUTPUT_ROOT>`, bind target modules explicitly:

```python
import importlib.util
import sys
from pathlib import Path

STAGE_B_DIR = Path("<PROJECT_ROOT>/stage_b")

def load_module_exact(module_name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(module_name, str(file_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {module_name} from {file_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module

# Bind BEFORE importing downstream modules that call `import trainer`
trainer = load_module_exact("trainer", STAGE_B_DIR / "trainer.py")
```

---

## 5. Multi-GPU Partial-Failure Rebalancing (`Rule-Rebalance-On-Partial-Fail`)

Suppose a 4-GPU batch starts with 2–3 queued tasks per GPU (`taskA && taskB && taskC`):
- **Anti-pattern**: Fixing a bug in `taskB` on GPU 0 and re-queuing `taskB && taskC` solely on GPU 0 while GPUs 2 and 3 sit idle.
- **Recommended pattern**:
  1. Inspect `nvidia-smi` and running PIDs to identify which GPUs are still busy (e.g., GPU 1 is finishing a slow seed) vs. idle (GPUs 0, 2, 3).
  2. Split all remaining uncompleted tasks evenly across the idle GPUs (1 task per idle GPU) so all cards converge near the slow GPU's completion time.

---

## 6. Atomic Executor Prompt Template (`Rule-Atomic-SSH` + `Rule-Verbatim-Evidence`)

Use this framing when delegating to an Executor Agent:

```text
Constraint: Perform ONLY 1 atomic action (at most 1 SSH round-trip).
Scope: Read-only on <PROJECT_ROOT>. Write ONLY inside <OUTPUT_ROOT>.
Observability: I cannot see your intermediate tool logs — paste ALL exact stdout,
log tails, file byte counts (wc -c), and JSON output paths verbatim.

Task:
1. Upload local_script.py via scp to <OUTPUT_ROOT>/local_script.py.
2. Verify `wc -c` > 0 and run `<PYTHON_BIN> -m py_compile`.
3. Paste the exact command output verbatim.
```
