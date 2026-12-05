# Session Handover & Zero-Token Recovery (`Rule-Graceful-Handoff`)

- **Handover Trigger**: `<User Pause / Executor Quota Low / Maintenance Window>`
- **Overall Progress**: `<XX>%` (`<K>/<N>` planned experiments verified on disk)
- **Active Timers / Schedules Cancelled**: `Yes (0 active timers remaining)`
- **Additional Executor Calls Made After Trigger**: `0`

---

## 1. Verified Completed Artifacts (Safe on Disk)

| Run ID | Metric / Output Path | Verification Method |
|---|---|---|
| `B1-ablation-single` | `<OUTPUT_ROOT>/abl_s0/metrics.json` | Pulled locally and inspected raw JSON |

---

## 2. Active Remote GPU Jobs (Still Running on `<REMOTE_HOST>`)

| Job ID | GPU | PID | Log File | Expected Final Output |
|---|---|---|---|---|
| `B1-eval-seed0` | `0` | `12345` | `<OUTPUT_ROOT>/logs/eval_s0.log` | `<OUTPUT_ROOT>/eval_s0/metrics.json` |

---

## 3. Zero-Token Local Recovery Commands (Run in Local PowerShell)

Use these commands directly without spending any Agent/Executor quota:

```powershell
# 1. Check whether active remote jobs are still running and inspect GPU utilization
ssh <REMOTE_HOST> "nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader && ps -ef | grep -E 'run_eval|run_ablation' | grep -v grep"

# 2. Tail remote logs
ssh <REMOTE_HOST> "tail -n 30 <OUTPUT_ROOT>/logs/eval_s0.log"

# 3. Pull completed JSON results to local workspace
scp <REMOTE_HOST>:<OUTPUT_ROOT>/eval_s0/metrics.json ./pulled_results/eval_s0_metrics.json
```

---

## 4. Idempotent Resume Checklist (`Rule-Idempotent-Resume`)

When resuming in a new Agent session:

- [ ] Verify local ASCII `cwd` and SSH connectivity (`Rule-Preflight-Env`).
- [ ] Run `nvidia-smi` and `ps -ef` on `<REMOTE_HOST>` FIRST to check live jobs.
- [ ] Check existence and non-zero size of expected output JSONs in `<OUTPUT_ROOT>`.
- [ ] Reconcile `EXPERIMENT_LOG.md` before queuing any remaining runs. **Never** re-submit jobs that are `RUNNING` or `DONE`.
