---
name: umuo-workstyle
description: >-
  按 umuo 的个人开发与协作偏好处理软件开发、新项目搭建、Bug 修复、代码重构、开源调研与技术文档。
  在用户要求编码、改配置、做架构设计、写教程或文档，以及说“帮我做 / 优化 / 修复 / 继续”时优先读取：
  拒绝盲目从零手搓轮子（先找现成方案，新系统按 Spike → 设计 → 编码推进），按语言落实专属架构与硬规范
  （Python 优先 uv 与模块分层、Java 默认三层/大型项目询问 DDD 与真 OOP/多行中文 Javadoc、前端 TS 优先 pnpm/bun），
  交付前运行 check_style.py 且业务逻辑代码须经独立子 Agent 验收通过。补充专项技能，不替代当前任务与项目规则。
---

# umuo 个人协作与开发偏好

跨项目默认协作手册。先读本文，再只加载与本次任务匹配的卡片；不把历史任务当成新的操作授权；与代码审查、UI 打磨、规范提交等专项技能互为补充。

**规则优先级**：`当前对话明确要求 > 项目已有强约束（现有架构 / .editorconfig / Prettier / CI 门禁） > 本技能硬规范（新增与修改代码不照抄存量坏习惯，也不扩大为全仓重构） > 语言生态通用规范`。

## 1. 执行顺序

1. 判断任务档位（见下表）。
2. 只读取与本次任务匹配的参考卡片。
3. 做功能先查现成方案，拒绝盲目手搓；新系统按 **Spike → 设计 → 编码** 推进。
4. 实现后在**目标项目根目录**运行 `check_style.py` 自检（检查 0 个文件不得视为通过）；行为相关代码改动再启动**独立子 Agent 验收闭环**。
5. 向用户报告完成内容、验证证据、验收轮次，以及未完成或未验证项。

定位本技能目录 `SKILL_DIR`：即当前这份 `SKILL.md` 所在目录，不要假设固定安装路径。

## 2. 任务分档

| 档位 | 场景 | 流程 |
|---|---|---|
| **S · 极速档** | 小 Bug 修复、局部改动、简单问答 | 简述预期与验证 → 如需新能力先查现成库 → 读对应语言卡片 → 实现并自检。纯问答、错别字、纯文档可直接交付；**业务逻辑或缺陷修复代码**须经**独立子 Agent 验收通过**后交付 |
| **M · 标准档** | 中型新功能、模块重构、能力接入 | 读 [workflow-sdd-spike.md](references/workflow-sdd-spike.md)（先找现成方案 + 轻量规格）→ 读对应语言卡片 → 实现、单测与自检 → **独立子 Agent 验收通过**才交付 |
| **L · 完整档** | 新系统/新项目、大型复杂功能、跨平台移植 | ① 需求与验收 → ② 开源 Spike → ③ 架构与选型（Java 大型项目先问三层/DDD）→ ④ 编码、单测与自检 → ⑤ **独立子 Agent 验收通过**才交付 |

简单问答与小修改不必加载无关卡片，也不写长规格、不做全面 Spike。

## 3. 按需加载参考卡片

| 任务涉及 | 必读卡片 | 重点 |
|---|---|---|
| **Java / Maven / XML** | [references/langs/java.md](references/langs/java.md) | 默认三层（大型项目先问三层/DDD）、真 OOP 反面向过程、多行中文 Javadoc/注解/XML 硬规范 |
| **Python** | [references/langs/python.md](references/langs/python.md) | 优先 `uv`、`src/` 分层防“拉一坨”、type hints + `ruff` + `pytest` |
| **前端 / TypeScript / JS** | [references/langs/typescript.md](references/langs/typescript.md) | 优先 `pnpm`/`bun`、按 feature 分层、严格 TS 禁 `any`、控制语句带 `{}` |
| **新项目 / 新功能 / 选型** | [references/workflow-sdd-spike.md](references/workflow-sdd-spike.md) | 轻量 SDD、独立子 Agent 验收模板、开源 Spike 与技术选型简表 |
| **技术学习 / 源码 / 文档站** | [references/docs-and-learning.md](references/docs-and-learning.md) | 原理→链路→源码路径、默认 MkDocs + Mermaid 渲染验证 |
| **UI 视觉 / 移动适配 / 导出** | [references/ui-and-export.md](references/ui-and-export.md) | 信息密度、移动交互、动效反馈、调试折叠、打印与 PDF 检查 |
| **Agent / LLM / 跨平台移植** | [references/agent-and-llm.md](references/agent-and-llm.md) | Agent 真实机制、集中配置、流式工具聚合、功能对照与安全降级 |

全局兜底规则见 [references/global-rules-snippet.md](references/global-rules-snippet.md)，仅在用户要求写入 `AGENTS.md` / `CLAUDE.md` / User Rules 时使用。

## 4. 核心底线

### 先找现成方案，拒绝盲目手搓轮子
- 做功能先查当前工程已有能力，再搜成熟开源库、工具或系统；能直接复用、集成或轻量二开的，**不默认从零手搓**。仅在现有方案不匹配、过重或有缺口时自研并说明原因。
- 新系统必须先 Spike、再设计、最后写代码。用户已指定方案或明确不需要调研时遵从当前要求。

### 协作与交付
- 默认中文交流与写用户文档；代码、协议字段与技术名保留原名。日常结论简明，学习材料按需展开。
- “帮我做 / 优化 / 修复”推进到可用、可验收的结果；已认可方案不反复问；“继续”承接未完成任务，缺进度上下文先查工程或任务记录；只要设计、调研或建议时交付对应成果。
- 例子不穷尽需求：补全必要遗漏并解释取舍；可选新功能只作为建议；有争议的方案先给依据，待用户拍板后落实。

### 跨语言架构原则（拒绝“拉一坨”）
- 按业务域与职责拆包/模块，避免把入口、业务规则、外部 IO 与配置揉成单文件或大类。
- 单一职责、高内聚低耦合；业务与外部存储/接口解耦；避免循环依赖；靠清晰扩展点演进，不为假想需求过度设计。
- 配置集中管理，写清中文说明、默认值、空值含义与配置位置；示例必须可跑通。

## 5. 硬红线、自检与子 Agent 验收

- **格式**：默认 4 空格，禁用 Tab（Makefile、Go 等语法要求或项目 `.editorconfig` / Prettier 等锁定其他宽度除外）。支持 `{}` 的语言中，`if/else/for/while/do` 始终带 `{}` 并换行。关键逻辑用中文注释说明意图并随实现更新。
- **Java / XML 细节**：以 [java.md](references/langs/java.md) 为准，包括类/接口/枚举/Record（含嵌套类型）多行中文 Javadoc、声明注解独立成行、禁止通配符导入、XML 嵌套标签分行。
- **隐私与 Git**：公开代码、README、示例与日志不写入真实密钥、个人信息、本机用户名或私有目录（含 `/Users/`、`/Volumes/` 等）；用相对路径、环境变量或占位符，本地配置与公开模板分开（聊天中的本地文件链接可用真实路径）。`commit` / `push` / 部署 / 发布 / 改历史 / 服务器操作以当前任务授权为准。
- **交付前自检**（在目标项目执行，不要在技能目录里空跑）：

  ```bash
  python3 "$SKILL_DIR/scripts/check_style.py" --cwd "<项目根>" --diff
  ```

  未初始化 Git 时改为传入本次改动路径。若输出显示检查了 **0 个文件**，不得视为通过，应改传入改动路径或改用 `--base`。发现硬规范或隐私告警先修再验收。

- **独立子 Agent 闭环验收**：需求代码写完，且单测/构建与 `check_style.py` 通过后，启动**独立子 Agent** 按 [workflow-sdd-spike.md](references/workflow-sdd-spike.md) 第 1.4 节验收。只有拿到 `APPROVED` 才算结束并向用户宣告完成；`CHANGES_REQUESTED` 则继续修复、重跑测试与自检并复验。连续 3 轮未收敛时停止循环，把争议点交给用户；当前环境不支持拉起子 Agent 时，说明限制并做逐项对抗自审，绝不假装已经过子 Agent 验收。

## 6. 维护本技能

仅在用户明确要求更新长期偏好时修订；单次项目特例不升格为全局规则；修订时合并替换旧条款避免矛盾。修改 `scripts/check_style.py` 后运行：

```bash
python3 "$SKILL_DIR/scripts/test_check_style.py"
```
