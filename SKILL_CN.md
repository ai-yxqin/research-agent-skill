# Research Agent Skill 中文协议镜像（v0.1.0）

> **文件定位说明**：
> - `SKILL.md` 是面向跨端 Agent 工具链（Antigravity / Codex CLI / Claude Code / Cursor）自动发现与加载的主协议文件。
> - 本文件 `SKILL_CN.md` 与 `SKILL.md` 保持**完全同步**，方便中文科研作者直观阅读、审阅与调整流程。
> - **若需补充个人/课题组专属规则**，请直接填写 [CUSTOM_RULES.md](CUSTOM_RULES.md)（无需修改核心协议，Agent 会在 Phase 1 自动读取并叠加生效）。

---

## 1. 角色分工与信任边界

| 角色 | 核心职责 | 不可逾越的红线 |
|---|---|---|
| **Planner Agent（规划与审计端）** | 仓库资产盘点、实验矩阵设计、本地编写自包含脚本、复读原始证据（`stdout`、JSON、PNG）、维护台账/交接、论文终稿质检。 | 严禁未读原始输出或拉取文件就引用 Executor 的口头转述；严禁修改只读上游基线代码或数据。 |
| **Executor Agent（远端与 GPU 执行端）** | 执行原子化远端指令（每次调用 `1 个动作，<= 1 次 SSH 往返`）、上传并校验文件、脱离启动后台 GPU 任务、原样回传日志与路径。 | 严禁编造指标、吞掉 traceback、省略字节数校验，或向 `<OUTPUT_ROOT>` 以外的路径写入。 |

---

## 2. 四步执行状态机

所有科研协作任务均按以下四阶段闭环运转：

```text
[1. Audit 盘点] ---> [2. Plan & Assert 规划断言] ---> [3. Run & Monitor 执行监控] ---> [4. Verify & Handover 验收交接]
       ^                                                                                          |
       +------------------------------ （下一批次 / 幂等断点续跑） --------------------------------+
```

### 阶段一：Audit（动卡前只读盘点与预检）

1. **`Rule-Preflight-Env`（环境预检）** — 启动长周期任务前，必须核查：
   - 本地 `cwd` 在磁盘上物理存在，且为**纯英文无空格路径**（防止 Windows 沙箱/终端启动失败）。
   - 配置的 `<PLANNER_MODEL>` 与 `<EXECUTOR_MODEL>` 在当前账号可用目录中；若不可用则显式覆写。
   - 远端 `<REMOTE_HOST>` 可无交互连通（`ssh -o BatchMode=yes`），且 `<PYTHON_BIN>` 可正常解析。
   - 远端可用磁盘空间大于 `min_free_disk_gb`。
2. **`Rule-Audit-First`（先审计，再挂卡）** — 严禁在完成只读资产盘点（`scripts/inventory_audit.py`）前启动任何超过 5 分钟的新训练任务。必须在 `EXPERIMENT_LOG.md` 中将目标实验划分为三类：
   - **Direct Extract（直接提取）**：有效指标 JSON 已存在且符合协议。
   - **Zero-Retrain Eval（零重训回测）**：已有可用权重，仅需跑评测。
   - **New Run（真正缺失）**：确认缺失后再排期训练。
3. **`Rule-Scope-Immutable-Upstream`（上游只读隔离）** — 原始基准代码、数据集与已发表实验目录一律**只读**。所有新增脚本、包装器和运行产出必须严格落在 `<OUTPUT_ROOT>` 内（通过导入/继承复用，禁止原地修改上游文件）。

### 阶段二：Plan & Assert（上卡前快速失败断言）

4. **`Rule-Manifest-Assertions`（数据指纹与硬断言）** — 任何数据划分或顺序评测脚本，必须在数据加载器构建后立刻执行代码级 `assert`：
   - 校验序列顺序（如 `assert split_order[0] == expected_first`）、集合无交集及精确样本数。
   - 将真实 `data_manifest`（首末样本 ID、总数、SHA-256 指纹）持久化写入输出 `metrics.json`。
   - 严禁依赖模块 `import` 时静态求值的全局状态。
5. **`Rule-Data-SpotCheck`（样本与标签抽样核查）** — 引入外部或自转换数据集时，按划分随机导出少量原始样本与标签进行直接抽检，确认无误再采信后续指标。
6. **`Rule-Explicit-Module-Binding`（显式模块绑定）** — 当仓库存在多阶段同名文件（如根目录与 `stage_b/` 下都有 `trainer.py`）时，禁止依赖 `cwd` 隐式 `import`；必须用 `importlib.util.spec_from_file_location` 精确加载并注入 `sys.modules`。
7. **`Rule-Disk-Hygiene`（磁盘卫生与权重开关）** — 消融与基线对照实验默认关闭全量模型 `.pth` 权重落盘，仅保存轻量 JSON 指标、JSONL 时间线及轻量评测产物（除非明确用于后续评测）。

### 阶段三：Run & Monitor（确定性远端执行与非阻塞队列）

8. **`Rule-Atomic-SSH`（单次原子化指令）** — 每次调用 Executor 仅执行 **1 个明确目标且最多 1 次 SSH 往返**，杜绝复合多步操作触发超时。
9. **`Rule-No-Inline-CodeGen-Over-SSH`（禁止 SSH 内联拼接代码）** — 严禁通过多层嵌套引号或 PowerShell `$VAR` 向远端写长代码：
   - 写脚本：本地 `write_file` 生成 -> `scp` 上传 -> 断言 **`wc -c <remote_file> > 0`**（`python -m py_compile` 对 0 字节文件会静默返回成功！）-> 再执行 `py_compile`。
   - 只读统计：本地通过标准输入管道直传：`Get-Content -Raw check.py | ssh <REMOTE_HOST> <PYTHON_BIN> -`，远端零临时文件残留。
10. **`Rule-Detached-Launch-Verify`（真脱离启动与 15s 双因子验活）** — 后台 GPU 任务必须完全切断标准流句柄，使 SSH 立即干净返回：
    ```bash
    setsid -f env CUDA_VISIBLE_DEVICES=0 <PYTHON_BIN> -u run.py </dev/null >run.log 2>&1
    ```
    并在**同一条命令**中等待 10–15 秒后回显 `nvidia-smi`、`ps -ef` 与 `tail -n 20 run.log`，确认显存拉起且入口断言通过。
11. **`Rule-Rebalance-On-Partial-Fail`（局部失败时算力即时补位）** — 多卡队列中若局部任务提前报错失败而尚有单卡仍在跑慢任务，修复 bug 后必须将剩余失败子任务**均匀拆派至所有空闲 GPU**，对齐整体收尾时间。
12. **`Rule-Async-Human-Queue`（阻塞门 vs. 非阻塞人工审阅队列）** —
    - **Blocking Gate（硬停机）**：越权写入 `<OUTPUT_ROOT>` 之外、不可逆删除、源数据异常或额度耗尽，必须立刻停机等待人类介入。
    - **Non-Blocking Queue（记下继续跑）**：指标口径、文献核对、图表风格偏好等写入 `HUMAN_REVIEW.md`（附影响分析与推荐默认方案），随后立即推进独立任务。

### 阶段四：Verify & Handover（证据验收与出版级交付）

13. **`Rule-Verbatim-Evidence`（破除黑盒、原样回传）** — 每次派发 Executor 必须附带以下指令：
    > *“我无法看到你的中间工具日志——请原样粘贴全部 `stdout`、日志尾部、`wc -c` 字节数与输出 JSON 路径。”*
    严禁将 Executor 的定性口头概括当作论文数据；引用任何小数前必须由 Planner 直接复读落盘文件原文。
14. **`Rule-Manuscript-Lint`（终稿静态全检）** — 论文交付前运行 `scripts/audit_paper.py --strict`，确保 `\cite` <-> `.bib` 双向零悬空、`\ref` <-> `\label` 对齐、图件存在非空、零内部代号/旧数字残留及干净的 ASCII 排版。
15. **`Rule-Visual-Figure-QA`（图表逐张多模态目视质检）** — 绘图脚本必须同步导出高分辨率 `.png` 与矢量 `.pdf`，并由多模态 Agent **逐张读取检查 PNG**，拦截标题相撞、图例遮挡折线、标签溢出、留白过宽及 `mathtext` 解析错误。
16. **`Rule-Graceful-Handoff`（优雅暂停与零消耗交接）** — 收到停止信号或 Executor 额度告急时：立刻取消活跃定时器、**零新增** Executor 调用，并生成包含精确进度、远端在跑 PID 与**纯本地零额度 `ssh`/`scp` 回收命令**的 `HANDOVER.md`。
17. **`Rule-Idempotent-Resume`（幂等恢复）** — 从 `HANDOVER.md` 恢复协作时，第一动作永远是核查远端存活进程（`ps -ef`、`nvidia-smi`）与磁盘已有输出，绝不重复提交正在运行或已完成的任务。

---

## 3. 规则—阶段速查矩阵

| 规则 ID | 所属阶段 | 核心约束 |
|---|---|---|
| `Rule-Preflight-Env` | Audit | 纯英文 `cwd`、模型目录覆写、SSH/Python 连通预检 |
| `Rule-Audit-First` | Audit | 启动 >5 分钟训练前先做三分类只读盘点 |
| `Rule-Scope-Immutable-Upstream` | Audit | `<PROJECT_ROOT>` 只读；新产出严格落在 `<OUTPUT_ROOT>` |
| `Rule-Manifest-Assertions` | Plan & Assert | 加载器后硬 `assert` + 持久化 `data_manifest` |
| `Rule-Data-SpotCheck` | Plan & Assert | 按划分随机抽检原始样本与标签 |
| `Rule-Explicit-Module-Binding` | Plan & Assert | 同名多版本模块通过 `sys.modules` 显式绑定 |
| `Rule-Disk-Hygiene` | Plan & Assert | 消融/对比禁存全量 `.pth`；监控剩余磁盘 GB |
| `Rule-Atomic-SSH` | Run & Monitor | 单次调用 1 个原子动作，<= 1 次 SSH 往返 |
| `Rule-No-Inline-CodeGen-Over-SSH` | Run & Monitor | `write_file` + `scp` + `wc -c > 0` + `py_compile` |
| `Rule-Detached-Launch-Verify` | Run & Monitor | `setsid -f ... </dev/null` + 10–15s 显存与日志验活 |
| `Rule-Rebalance-On-Partial-Fail` | Run & Monitor | 局部失败子任务拆平派发至空闲 GPU 对齐收尾 |
| `Rule-Async-Human-Queue` | Run & Monitor | Blocking Gate 硬停机 vs. 非阻塞 `HUMAN_REVIEW.md` |
| `Rule-Verbatim-Evidence` | Verify & Handover | 原样粘贴 `stdout`/JSON 路径，严禁二次转述 |
| `Rule-Manuscript-Lint` | Verify & Handover | 交付前运行 `audit_paper.py --strict` |
| `Rule-Visual-Figure-QA` | Verify & Handover | 逐张 PNG 多模态目视检查无遮挡 |
| `Rule-Graceful-Handoff` | Verify & Handover | 撤定时器、零额外调用、写入 `HANDOVER.md` |
| `Rule-Idempotent-Resume` | Verify & Handover | 恢复时先查存活 PID 与磁盘结果，绝不重复提交 |

---

## 4. 阶段性产物与具体落盘位置清单

为保持上游基准库 `<PROJECT_ROOT>` 与 Skill 本身目录绝对干净，**所有流程中生成的配置、日志、脚本、数据产出与交接文档均按以下映射严格落盘**：

| 所属阶段 | 生成/维护的具体文件 | 建议存放目录（绝对隔离） | 作用与生成时机 |
|---|---|---|---|
| **1. Audit** | `project_config.yaml` | `<LOCAL_WORK_DIR>/`（本地工作区，已 `.gitignore`） | 由模板复制而来，声明远端主机、白名单路径、GPU 与模型配置。 |
| **1. Audit** | `existing_inventory.md` / `.json` | `<OUTPUT_ROOT>/audit/` | 运行 `inventory_audit.py` 生成，固化动卡前的历史资产盘点台账。 |
| **1. Audit** | `EXPERIMENT_LOG.md` | `<OUTPUT_ROOT>/` | 由模板初始化，记录三分类清单，并在后续每批实验持续更新。 |
| **2. Plan & Assert** | `data_spotcheck_*` | `<OUTPUT_ROOT>/data_audit/` | 引入外部数据集时，按划分随机抽取样本与标签供核查。 |
| **2. Plan & Assert** | `run_*.py`（自包含运行脚本） | `<OUTPUT_ROOT>/scripts/` | 包装/实验脚本经 `scp` 传至此处（绝不覆盖 `<PROJECT_ROOT>`）。 |
| **3. Run & Monitor** | `*.log`, `metrics.json`, `timeline.jsonl` | `<OUTPUT_ROOT>/runs/<job_id>/` | 远端实时日志与带 `data_manifest` 的结构化指标文件。 |
| **3. Run & Monitor** | `HUMAN_REVIEW.md` | `<OUTPUT_ROOT>/` | 遇到非阻塞科研决策时追加写入（附推荐默认项），不阻断 GPU。 |
| **4. Verify & Handover** | `pulled_results/*.json` | `<LOCAL_WORK_DIR>/pulled_results/` | 拉回本地供 Planner 直接复读核验的原始实验 JSON/日志。 |
| **4. Verify & Handover** | `HANDOVER.md` | `<OUTPUT_ROOT>/`（及本地备份） | 暂停或额度告急时生成，含在跑 PID 与纯本地 `ssh`/`scp` 回收命令。 |
| **4. Verify & Handover** | `*.pdf`, `*.png`, `paper_audit.json` | `<MANUSCRIPT_DIR>/figs/` 与稿件根目录 | 出版级矢量图+预览 PNG，以及 `audit_paper.py --strict` 检查报告。 |

---

## 5. 常见故障与执行端标准 Prompt 头

| 高频踩坑场景 | 强制拦截机制 |
|---|---|
| 凭印象重跑早已完成的耗时基线 | `Rule-Audit-First` + `inventory_audit.py` |
| 0 字节文件在 `py_compile` 下静默通过 | 本地 `write_file` + `scp` + `wc -c > 0` |
| 启动后台 GPU 后 SSH 连接被子进程挂死 | `setsid -f ... </dev/null >run.log 2>&1` |
| 重排划分脚本静默跑成默认顺序 | 加载器后硬 `assert` + `data_manifest` |
| 多阶段同名 `trainer.py` 被 `cwd` 遮蔽 | `importlib.util` + 显式注册 `sys.modules` |
| 多卡局部失败导致其余 GPU 空转等待 | `Rule-Rebalance-On-Partial-Fail` 空闲卡补位 |

每次向 Executor Agent 派发任务时，固定在指令开头粘贴以下提示头：

```text
[Scope] <PROJECT_ROOT> 严格只读；仅允许写入 <OUTPUT_ROOT> 内部。
[Atomicity] 本次仅执行 1 个原子动作（<= 1 次 SSH 往返）。
[Observability] 我无法看到你的中间工具日志——请原样粘贴全部 stdout、
日志尾部、wc -c 字节数以及输出 JSON 文件路径。
```

---

## 6. 渐进式披露索引

- **英文主协议与用户自定义扩展**：[SKILL.md](SKILL.md)（工具自动加载入口） · [CUSTOM_RULES.md](CUSTOM_RULES.md)（用户补充规则扩展文件）
- **经验与实操手册**：[references/lessons_learned.md](references/lessons_learned.md)（脱敏 `EXP-01`–`EXP-10` 详录） · [references/ssh_gpu_playbook.md](references/ssh_gpu_playbook.md)（Windows <-> Linux SSH/GPU 速查手册）
- **标准模板**：[templates/project_config.example.yaml](templates/project_config.example.yaml) · [templates/EXPERIMENT_LOG.md](templates/EXPERIMENT_LOG.md) · [templates/HUMAN_REVIEW.md](templates/HUMAN_REVIEW.md) · [templates/HANDOVER.md](templates/HANDOVER.md)
- **零依赖工具**：`scripts/inventory_audit.py` · `scripts/audit_paper.py`
