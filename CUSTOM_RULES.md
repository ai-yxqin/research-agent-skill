# Custom User Rules / 用户补充规则扩展文件

> **Usage / 使用说明**:
> Add your personal, lab, or project-specific rules below without modifying the core `SKILL.md` protocol.
> The Planner and Executor Agents MUST read this file during **Phase 1 (Audit)** and apply any active rules below alongside `SKILL.md`.
>
> 你可以在不修改核心协议 `SKILL.md` 的前提下，直接在下方补充个人科研习惯、课题组规范或特定集群规则。Planner 与 Executor Agent 会在 **Phase 1（Audit）** 自动读取本文件并叠加执行。

## Precedence & Safety Boundary / 优先级与安全边界

- **Workflow Preferences / 工作流偏好**: Rules added here override default preferences in `SKILL.md` (e.g., logging format, checkpoint cadence, plotting palette, scheduler flags).
- **Non-Negotiable Safety Red Lines / 不可覆盖红线**: Custom rules MUST NOT disable `Rule-Scope-Immutable-Upstream` (no silent edits to `<PROJECT_ROOT>`), `Rule-Verbatim-Evidence` (no fabricated/paraphrased metrics), or security/desensitization boundaries.

---

## Rule Template / 规则填写模板（复制即用）

Copy and uncomment the block below into any section to add a rule:

```markdown
### `Rule-Custom-01`: <Short Imperative Title / 简短规则标题>
- **Trigger / 触发条件**: <When does this rule apply? e.g., Before launching any multi-seed sweep>
- **Action / 执行动作**: <Exact mandatory behavior, command, or output format>
- **Exception / 例外情况**: <Optional override conditions, or "None">
```

<!-- Example (uncomment and customize as needed):
### `Rule-Custom-Example`: Require WandB Offline Sync Before Handover
- **Trigger / 触发条件**: When finishing Phase 3 or entering `Rule-Graceful-Handoff`.
- **Action / 执行动作**: Record the local offline run directory path in `EXPERIMENT_LOG.md` and include the `wandb sync` command in `HANDOVER.md`.
- **Exception / 例外情况**: Quick sanity runs shorter than 2 minutes.
-->

---

## 1. Phase 1: Audit Custom Rules / 阶段一：盘点与审计补充规则

<!-- Add your Phase 1 rules below (e.g., required config files, baseline naming conventions) -->

---

## 2. Phase 2: Plan & Assert Custom Rules / 阶段二：规划与断言补充规则

<!-- Add your Phase 2 rules below (e.g., mandatory random seed list, dataset split checksums) -->

---

## 3. Phase 3: Run & Monitor Custom Rules / 阶段三：执行与监控补充规则

<!-- Add your Phase 3 rules below (e.g., GPU memory reserve threshold, polling interval) -->

---

## 4. Phase 4: Verify & Handover Custom Rules / 阶段四：验收与交接补充规则

<!-- Add your Phase 4 rules below (e.g., venue-specific LaTeX template rules, figure DPI >= 300) -->

---

## 5. Domain-Specific Rules / 学科与任务领域专属规则

<!-- e.g., Vision (image grid checks), NLP (tokenizer/max_len checks), RL (eval episode count), Bio-ML -->

---

## 6. Cluster & Environment Rules / 集群与硬件环境补充规则

<!-- e.g., Slurm `sbatch` partitions, Docker container mounts, proxy/mirror env vars, Conda activation -->
