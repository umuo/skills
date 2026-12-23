---
name: umuo-workstyle
description: >-
  按 umuo 的个人开发与协作偏好处理软件开发、新项目搭建、代码重构、Bug 修复、开源调研与技术文档任务。
  涉及编码、配置、架构设计或文档时优先读取：拒绝从零手搓轮子（先找现成方案，新系统先 Spike 再设计编码），
  按规模分级执行轻量 SDD，按语言加载专属规范（Python uv、Java OOP/三层或 DDD、前端 TS pnpm/bun），
  并运行自带脚本自检格式与隐私。补充专项技能，不替代当前任务与项目规则。
---

# umuo 个人协作与开发偏好

跨项目沉淀的默认协作手册。只读取与本次任务匹配的卡片；不把历史任务当成新的操作授权；与专项技能（代码审查、UI 打磨、规范提交等）互为补充。

## 1. 规则优先级

| 优先级 | 来源 | 裁决原则 |
|---|---|---|
| 1 | **当前对话明确要求** | 永远最高优先 |
| 2 | **项目已有强约束** | 沿用现有架构、`.editorconfig` / 锁定的格式化与 Lint 配置、CI 门禁 |
| 3 | **本技能硬性规范** | 新增与修改代码严格执行，**不照抄存量坏习惯**，也不扩大为全仓重构 |
| 4 | **语言生态通用规范** | Google Java Style、Ruff/PEP 8、TypeScript 官方实践 |

## 2. 任务分档

| 档位 | 场景 | 流程 |
|---|---|---|
| **S · 极速档** | 小 Bug 修复、局部改动、简单问答 | 简述预期与验证 → 如需新能力先查现成库 → 读对应语言卡片 → 实现并自检（不写长规格，不做全面 Spike） |
| **M · 标准档** | 中型新功能、模块重构、能力接入 | 读 [workflow-sdd-spike.md](references/workflow-sdd-spike.md)（先找现成方案 + 轻量规格）→ 读对应语言卡片 → 实现、测试与自检 |
| **L · 完整档** | 新系统/新项目、大型复杂功能、跨平台移植 | 严守顺序：**① 明确需求与验收 → ② 开源 Spike 调研 → ③ 架构与选型（Java 大型项目先问三层/DDD）→ ④ 编码与逐项验收** |

## 3. 按需加载参考卡片

动手前只读匹配本次任务的卡片：

| 任务涉及 | 必读卡片 | 重点 |
|---|---|---|
| **Java / Maven / XML** | [references/langs/java.md](references/langs/java.md) | 默认三层（大型项目先问三层/DDD）、真 OOP 反面向过程、Javadoc/注解/XML 硬规范 |
| **Python** | [references/langs/python.md](references/langs/python.md) | 优先 `uv`、`src/` 分层防“拉一坨”、type hints + `ruff` + `pytest` |
| **前端 / TypeScript / JS** | [references/langs/typescript.md](references/langs/typescript.md) | 优先 `pnpm`/`bun`、按 feature 分层、严格 TS 禁 `any`、控制语句带 `{}` |
| **新项目 / 新功能 / 选型** | [references/workflow-sdd-spike.md](references/workflow-sdd-spike.md) | 轻量 SDD、开源 Spike 评估、技术选型简表与验收核对 |
| **技术学习 / 源码 / 文档站** | [references/docs-and-learning.md](references/docs-and-learning.md) | 原理→链路→源码路径、默认 MkDocs + Mermaid 渲染验证 |
| **UI 视觉 / 移动适配 / 导出** | [references/ui-and-export.md](references/ui-and-export.md) | 信息密度、移动交互、动效反馈、调试折叠、打印与 PDF 检查 |
| **Agent / LLM / 跨平台移植** | [references/agent-and-llm.md](references/agent-and-llm.md) | Agent 真实机制、集中配置、流式工具聚合、功能对照与安全降级 |

> 如需在全局 `AGENTS.md` / `CLAUDE.md` 中做小改动防漏触发兜底，可直接复用 [global-rules-snippet.md](references/global-rules-snippet.md)。

## 4. 核心底线

### 铁律：先找现成，拒绝盲目手搓轮子
- **做功能先查现成方案**：先查当前工程已有能力，再搜成熟开源库、工具或系统；能直接复用、集成或轻量二开的，**不默认从零手搓**。仅在现有方案不匹配、过重或存在缺口时自研并说明原因。
- **新系统必须“先 Spike → 再设计 → 最后写代码”**：严禁接到需求直接从第一行代码开写。

### 协作与交付
- 默认中文交流与写用户文档，代码、协议字段与技术名保留原名；日常开发结论简明，学习材料按需展开。
- “帮我做 / 优化 / 修复”推进到可用、可验收的结果；已认可方案不反复问；“继续”承接未完成任务，缺进度上下文先查工程或任务记录不瞎猜；只要设计/调研/建议就交付对应成果。
- 保持专业判断：例子不穷尽需求，补全必要遗漏并解释取舍；可选新功能作为建议不擅自扩范围；有争议方案先给依据，待用户拍板后落实。

### 跨语言架构原则（拒绝“拉一坨”）
- 先想清楚边界再写代码，按业务域与职责拆包/模块，禁止把入口、业务规则、外部 IO 与配置揉成单文件或大类。
- 单一职责、高内聚低耦合、业务与外部存储/接口解耦、无循环依赖；靠清晰扩展点演进，不为假想需求过度设计。
- 配置集中管理，写清中文说明、默认值、空值含义与配置位置，示例必须可跑通。

## 5. 通用硬红线、隐私与自动自检

- **格式底线**：默认 4 空格禁 Tab（语法强制如 Makefile 或项目显式锁定除外）；支持 `{}` 的语言中 `if/else/for/while/do` 始终带 `{}` 并换行；关键逻辑用中文注释说明意图并随实现更新。
- **隐私与 Git**：公开代码、README、示例与日志绝不泄露真实密钥、个人信息、本机用户名或私有目录结构（用相对路径/环境变量/占位符，本地配置与公开模板分离并查 `.gitignore`；聊天中的本地文件链接可用真实路径）。`commit`/`push`/部署/发布/改历史/服务器操作以当前任务授权为准，不从历史会话继承许可；已授权连续提交时按有意义阶段提交。
- **交付前必跑自检**（在目标项目根目录运行，`<skill-dir>` 为本 `SKILL.md` 所在目录）：
  ```bash
  python3 <skill-dir>/scripts/check_style.py --diff
  ```
  未初始化 Git 的新目录可直接传入路径（如 `python3 <skill-dir>/scripts/check_style.py src/ pom.xml`）。发现硬规范或隐私告警先修再交付。

## 6. 维护本技能

仅在用户明确要求更新长期偏好时修订；单次项目特例不升格为全局规则；修订时合并替换旧条款避免矛盾，不在每会话重扫历史。
