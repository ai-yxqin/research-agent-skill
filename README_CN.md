# research-agent-skill

[![Version](https://img.shields.io/badge/version-v0.1.0-blue.svg)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/scripts-Python%203%20stdlib%20only-yellow.svg)](scripts/)

**[English](README.md)** | **[中文文档](README_CN.md)** | **[英文主协议](SKILL.md)** | **[中文协议镜像](SKILL_CN.md)**

一套沉淀自真实机器学习/AI 科研一线、经过完整投稿周期验证的 **双 Agent（Planner + Executor）科研协作 Skill（v0.1.0）**——覆盖从历史实验资产盘点、远端多卡 GPU 调度到出版级 LaTeX/图表质检的全流程。

---

## 为什么需要这个 Skill？

在真实使用 AI Agent 协同跑科研实验时，最昂贵的失败往往不是模型不收敛，而是以下 5 类隐蔽的工程与科研陷阱：

1. **盲目重跑烧卡**：论文初稿表格滞后于代码实验目录，Agent 凭印象重跑早已完成的高耗时基线实验。
2. **SSH 0 字节与引号崩坏**：Windows PowerShell 向 Linux SSH 拼接内联代码时触发 `$VAR` 展开或生成 **0 字节文件**，而 `python -m py_compile` 对空文件会静默返回 `0`。
3. **静默实验偏差**：底层模块在 `import` 时静态求值全局变量，导致“重排顺序评测”脚本无报错地跑成了默认顺序。
4. **跨 Agent 工具黑盒**：只听取执行 Agent 的口头定性总结（“指标提升”），极易掩盖尾部报错、参数量口径偏差或小数点幻觉。
5. **长跑中断与算力浪费**：额度告急、部分 GPU 失败或人工犹豫卡点，导致定时器空转、空闲 GPU 闲置或恢复后重复提交任务。

`research-agent-skill` 采用**渐进式披露（Progressive Disclosure）**结构，将实战规则浓缩进 `SKILL.md` / `SKILL_CN.md`、用户扩展规则（`CUSTOM_RULES.md`）、参考手册（`references/`）、标准模板（`templates/`）以及 2 个**零第三方依赖**的 Python 标准库 CLI 工具（`scripts/`）。

---

## 双 Agent 协同架构与 4 步状态机

```mermaid
flowchart LR
    U["科研作者 (Human)"] <-->|"非阻塞决策队列 (HUMAN_REVIEW.md)"| P["Planner Agent (规划 / 审计 / 质检)"]
    P -->|"1. Audit (inventory_audit.py)"| P
    P -->|"2. Plan & Assert (EXPERIMENT_LOG.md)"| P
    P -->|"3. 原子任务 + 原文回传约束 (单次 SSH)"| E["Executor Agent (远端 CLI / GPU 执行)"]
    E -->|"scp + wc -c + setsid -f"| G["远端 GPU 节点 (<REMOTE_HOST>)"]
    G -->|"15s 显存与日志双因子验活"| E
    E -->|"原样 stdout / JSON 路径"| P
    P -->|"4. Verify & Manuscript QA (audit_paper.py)"| M["可投稿论文终稿与图件"]
    P -.->|"额度告急 / 暂停交接 (HANDOVER.md)"| U
```

### 核心协议亮点

- **先审计，再挂卡（`Rule-Audit-First`）**：启动任何超 5 分钟训练前，先只读扫描全仓，将任务严格切分为 *已有数值直接提取* / *已有权重零重训评测* / *真正缺失新跑* 三类。
- **确定性远端交付（`Rule-No-Inline-CodeGen-Over-SSH`）**：本地 `write_file` 写好后 `scp` 上传，先断言 `wc -c > 0` 再 `py_compile`，并用 `setsid -f ... </dev/null` 真脱离启动。
- **非阻塞人工队列（`Rule-Async-Human-Queue`）**：口径选择、文献核对等写入 `HUMAN_REVIEW.md` 并附推荐默认值后继续推进；仅遇越权/数据异常/额度耗尽等 Blocking Gate 时硬停机。
- **零转述证据链（`Rule-Verbatim-Evidence`）**：所有论文数据必须锚定到已拉取复读的原始 JSON 或 `stdout` 原文。
- **优雅交接与幂等恢复（`Rule-Graceful-Handoff`）**：额度耗尽时立刻撤销定时器、零额外消耗生成 `HANDOVER.md`，附纯本地 `ssh`/`scp` 手动回收命令。

---

## 真实脱敏 Case Study

本工作流提炼自一篇冲击**顶级学术期刊**的机器学习/AI 科研论文完整修改与实验补全周期。

### 迭代前后对比（独立 AI 审稿评价对照）

| 阶段 | 审稿结论评估 | 核心诊断 |
|---|---|---|
| **初始初稿（Before）** | 直接投稿大概率收到 **大修（Major Revision）甚至拒稿** | 虽然科学诚实度高（多种子实验、主动汇报负面结果），但在**主实验竞争力、基线完整性**及**学术叙事（去 AI 实验日志味）**上存在明显硬伤。 |
| **工作流迭代后（After）** | **具备直接投稿顶级同行评审学术期刊的成熟论文水准** | 精准填平全部硬伤，理论高度、实验闭环与叙事连贯性实现质的飞跃。 |

### 量化工程收益

- **大幅节省 GPU 算力**：通过 Phase 1 `inventory_audit.py` 资产盘点，从历史日志与权重中无损找回高耗时对照实验，避免重复训练。
- **SSH 0 字节与引号故障归零**：切换至 `write_file + scp + wc -c` 原子化单步指令后，单次执行耗时稳定可控，彻底消除超时与空文件假编译问题。
- **拦截静默实验偏差**：入口 `data_manifest` 硬断言及时拦下因模块导入期全局变量导致的“顺序错位”实验。
- **论文引用与图件 100% 闭环**：`audit_paper.py` 一次核验全部文献与交叉引用零悬空、零内部代号残留；多模态逐 PNG 审阅在交付前拦下标题撞车、图例遮挡曲线及 `mathtext` 解析异常。

---

## 3 分钟快速上手

### 1. 克隆仓库

```bash
git clone https://github.com/ai-yxqin/research-agent-skill.git
cd research-agent-skill
```

### 2. 接入你常用的 Agent 工具

<details open>
<summary><b>Antigravity</b></summary>

复制或软链接到全局或工作区 Skills 目录即可自动识别：
```bash
mkdir -p .agent/skills
cp -r research-agent-skill .agent/skills/research-agent-skill
```
Antigravity 会自动读取 `SKILL.md` 的 YAML 元数据，并按渐进式披露按需加载 `references/`。

</details>

<details>
<summary><b>Codex CLI</b></summary>

在项目根目录 `AGENTS.md` 中引用 `SKILL.md`，或放入 `~/.codex/skills/research-agent-skill/`：
```markdown
## Research Workflow
所有远端 GPU 实验调度与论文质检严格遵循 `skills/research-agent-skill/SKILL.md`。
```

</details>

<details>
<summary><b>Claude Code</b></summary>

放入 `.claude/skills/research-agent-skill/` 或在 `CLAUDE.md` 中引用：
```bash
mkdir -p .claude/skills
cp -r research-agent-skill .claude/skills/research-agent-skill
```

</details>

<details>
<summary><b>Cursor</b></summary>

将 `SKILL.md` 加入 `.cursor/rules/`（或在 Composer 中 `@SKILL.md`），并在实验沙盒目录 `<OUTPUT_ROOT>` 中复用 `templates/` 下的模板。

</details>

### 3. 自定义规则扩展与阶段产物落盘位置

- **补充个人/课题组规则（`CUSTOM_RULES.md`）**：无需改动 `SKILL.md`，直接把个人习惯、Slurm 集群规范或学科特定检查写进 [CUSTOM_RULES.md](CUSTOM_RULES.md)，Agent 会在 Phase 1 自动读取并叠加生效。
- **阶段性产物放哪里**：原始仓库 `<PROJECT_ROOT>` 与 Skill 目录本身始终保持只读干净。全流程生成的文件（`existing_inventory.md`、`EXPERIMENT_LOG.md`、`HUMAN_REVIEW.md`、`HANDOVER.md`、日志及 `metrics.json`）均严格写入 `<OUTPUT_ROOT>/` 或 `<MANUSCRIPT_DIR>/`（完整目录映射见 [SKILL_CN.md](SKILL_CN.md) 第 4 节）。

### 4. 运行零依赖标准库审计工具

两个脚本均**仅依赖 Python 3.8+ 标准库**（无需 `pip install`）：

```bash
# 1. 实验前只读盘点日志与权重体积（EXP-01）
python scripts/inventory_audit.py \
  --root /path/to/research-project \
  --output existing_inventory.md \
  --json-out existing_inventory.json

# 2. 终稿 LaTeX / BibTeX / 图件与禁用词全检（EXP-10）
python scripts/audit_paper.py \
  --tex-dir ./manuscript \
  --forbid InternalCodename \
  --forbid Exp-1A \
  --check-figs \
  --check-unicode \
  --strict
```

---

## 新手实战引导（单 Agent / 双 Agent 模式与前期壁垒锁定）

第一次上手不知道怎么发第一句话？请先选定工作模式，完成**前期壁垒初始化**，再直接复制对应首轮 Prompt 发给你的 Agent——确保它找得到项目、清楚目标、并且死守只读隔离与证据链红线。

### 工作模式对比：单 Agent vs. 双 Agent

| 工作模式 | 适用工具组合 | 运作方式与适用场景 |
|---|---|---|
| **单 Agent 模式** | **Claude Code**、**Cursor** 或 **Antigravity** 单端使用 | 同一个 Agent 依次扮演 Planner 与 Executor 完成 4 步状态机，依然严格遵守全部规则壁垒（只读上游、先审计后挂卡、Manifest 断言、论文全检）。适合单机开发或轻量实验。 |
| **双 Agent 模式** | **Planner**（如 Antigravity）+ **Executor**（如通过 MCP 调用的 Codex CLI） | **职责与信任硬隔离**：Planner 负责盘点、本地写脚本、复读原始输出与论文质检；Executor 只负责每次 `<= 1 次 SSH 往返` 的原子远端操作并原样贴回 `stdout`/路径。适合远端多卡 GPU 长跑流水线。 |

### 第一步：初始化模板并锁定前期壁垒（Pre-Flight Check）

发送首轮对话前，先花 1 分钟把配置与台账模板初始化进你的沙盒目录：

```bash
# 1. 复制配置文件到你的纯英文工作目录（已配置 .gitignore 不会误上传）
cp templates/project_config.example.yaml ./project_config.yaml

# 2. 在可写沙盒 <OUTPUT_ROOT> 中初始化运行台账与审阅/交接队列
mkdir -p <OUTPUT_ROOT>/audit <OUTPUT_ROOT>/scripts <OUTPUT_ROOT>/runs
cp templates/EXPERIMENT_LOG.md <OUTPUT_ROOT>/EXPERIMENT_LOG.md
cp templates/HUMAN_REVIEW.md   <OUTPUT_ROOT>/HUMAN_REVIEW.md
cp templates/HANDOVER.md       <OUTPUT_ROOT>/HANDOVER.md
```

**开跑前 4 项确认清单**（在 `project_config.yaml` 中填好）：
1. **项目定位与纯英文路径**：确认 `local_ascii_cwd` 与 `<PROJECT_ROOT>` 物理存在且无空格/中文（`Rule-Preflight-Env`）。
2. **只读 vs. 可写壁垒**：明确哪些目录属于只读 `immutable_upstream_dirs`（`<PROJECT_ROOT>`），哪些允许写入（`<OUTPUT_ROOT>`）。
3. **算力与环境**：确认 `<REMOTE_HOST>`（单 Agent 本地跑可填 `localhost`）、`<PYTHON_BIN>` 路径及可用 GPU 编号。
4. **个人补充规则（可选）**：把团队或集群特殊要求写入 [CUSTOM_RULES.md](CUSTOM_RULES.md)。

### 第二步：复制即用的首轮触发 Prompt

<details open>
<summary><b>选项 1 — 单 Agent 模式首轮 Prompt</b></summary>

```text
请先完整阅读 `SKILL.md`（或 `SKILL_CN.md`）、`CUSTOM_RULES.md` 以及我工作区中的 `project_config.yaml`，并严格按【单 Agent 模式】执行：
- 本次任务目标：<填写你的科研目标，例如：补齐缺失消融实验并完成论文终稿引用与图件审计>。
- 严格只读上游目录（<PROJECT_ROOT>）：<填写项目源码与数据路径> —— 严禁修改其中任何文件。
- 唯一可写沙盒目录（<OUTPUT_ROOT>）：<填写独立实验输出路径> —— 所有新脚本、日志与产出必须落在此处。
- 先只执行 Phase 1（Audit），禁止直接挂卡：
  1. 校验本地 cwd 存在性、Python 路径与可用磁盘空间；
  2. 运行 `scripts/inventory_audit.py --root <PROJECT_ROOT>`，在 `<OUTPUT_ROOT>/EXPERIMENT_LOG.md` 输出三分类资产盘点表（直接提取 / 零重训回测 / 真正缺失）；
  3. 盘点完成后暂停并向我汇报结果与分批执行计划，经我确认再启动 GPU 任务。
```

</details>

<details>
<summary><b>选项 2 — 双 Agent 模式首轮 Prompt（Planner + Executor）</b></summary>

```text
你作为 Planner Agent，严格遵循 `SKILL.md` 与 `CUSTOM_RULES.md` 运转，所有远端 SSH/GPU 操作委派给 Executor Agent（`<EXECUTOR_MODEL>`）：
- 环境配置：先读取 `project_config.yaml` 获取 `<REMOTE_HOST>`、`<PYTHON_BIN>` 与可用 GPU 列表。
- 绝对路径壁垒：`<PROJECT_ROOT>` 严格只读；任何新脚本、日志和指标必须落在 `<OUTPUT_ROOT>` 内部。
- 委派铁律：每次调用 Executor 严守 `Rule-Atomic-SSH`（1 个原子动作、<= 1 次 SSH 往返），脚本必须走 `write_file + scp + wc -c > 0` 再 `py_compile`，并强制附带 `Rule-Verbatim-Evidence` 原文回传声明。
- 先做 Phase 1（Audit）：完成 SSH/磁盘预检与 `inventory_audit.py` 盘点，更新 `<OUTPUT_ROOT>/EXPERIMENT_LOG.md`（非阻塞疑点写入 `<OUTPUT_ROOT>/HUMAN_REVIEW.md`），汇总验证后先让我确认方案再挂卡。
```

</details>

---

## 仓库目录结构

```text
research-agent-skill/
├── SKILL.md                        # 核心 4 步执行协议（157 行）
├── SKILL_CN.md                     # 同步中文协议镜像（方便阅读与修改）
├── CUSTOM_RULES.md                 # 用户可自由补充的扩展规则文件
├── README.md                       # 英文主文档
├── README_CN.md                    # 中文文档
├── LICENSE                         # MIT 开源协议
├── .gitignore
├── references/
│   ├── lessons_learned.md          # 脱敏版 EXP-01 ~ EXP-10 实战踩坑详录
│   └── ssh_gpu_playbook.md         # Windows <-> Linux SSH/SCP/setsid/sys.modules 手册
├── templates/
│   ├── project_config.example.yaml # 主机、路径白名单、GPU 与模型配置模板
│   ├── EXPERIMENT_LOG.md           # 三分类资产盘点、队列追踪与证据锚点模板
│   ├── HUMAN_REVIEW.md             # Blocking Gate 与非阻塞人工审阅队列模板
│   └── HANDOVER.md                 # 额度告急交接与零消耗手动回收模板
└── scripts/
    ├── inventory_audit.py          # 纯标准库 CLI：实验日志与权重只读盘点器
    └── audit_paper.py              # 纯标准库 CLI：LaTeX/BibTeX/图件/禁用词审计器
```

---

## V2 Roadmap（确定性代码基础设施层）

V1 刻意保持轻量与跨工具可移植性；后续 V2 计划演进以下确定性 Python/Hook 基础设施模块：

- **`SafeRemoteRunner`**：内置 `scp` + SHA-256 校验、`setsid -f` 脱离封装、15 秒显存/日志自动验活以及 SSH `ControlMaster` 连接复用。
- **`RunRegistry`**：本地持久化 `runs_registry.json` 状态账本（记录 `job_id, script, pid, expected_output, status`），支持断线自动幂等续传与多卡动态工作池均衡补位。
- **`PathGuard Hook`**：Pre-Tool 路径白名单拦截器，从系统层确保远端写入绝不越出 `<OUTPUT_ROOT>`。
- **`DatasetManifestVerifier`**：标准化数据集防重合/顺序断言库、样本 SHA-256 指纹生成器与数据/标签抽样检查器。

---

## 开源协议

本项目基于 [MIT License](LICENSE) 开源。
