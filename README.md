# 💡 My Agent Skills - 常用 AI Agent 技能仓库

这是一个遵循 [skills.sh](https://skills.sh) 规范的 AI Agent 技能（Skills）仓库。本仓库用于收集、管理和分发日常开发中高频使用的 AI Agent 技能，以模块化的指令和知识库，赋予 AI 编码助手（如 Claude Code, Cursor, Windsurf 等）专业化的能力。

> [!NOTE]
> **什么是 Agent Skill？**  
> Agent Skill 是一种可复用、模块化的 AI 提示词与工具集。它由一个包含 YAML 元数据的 `SKILL.md` 文件及其辅助的脚本、参考文档组成。AI 代理会在检测到需要相关能力时自动装载这些技能，从而提供比普通提示词更可靠、更专业的操作行为。

---

## 📂 目录结构与规范

本仓库采用多技能（Multi-skill）存储结构。每一个子目录都代表一个独立的技能包：

```text
.
├── README.md                           # 仓库使用指南
├── .gitignore                          # 基础 Git 忽略规则
└── skills/                             # 技能存放目录
    ├── git-conventional-commit/        # 技能 1：Git Conventional 自动提交规范技能
    ├── code-clean-reviewer/            # 技能 2：高级代码清洁与安全审查技能
    └── frontend-ui-polisher/           # 技能 3：前端 UI 现代视觉与微动效打磨技能
```

### 🛠️ 技能包的组成规范
每个技能包应当遵循以下结构：
1. **`SKILL.md` (必须)**: 顶部的 YAML Frontmatter 定义技能名称与触发描述，正文为 Playbook 运行手册。
2. **`references/` (可选)**: 存放重度背景知识、协议、速查表（Cheatsheets）。
3. **`scripts/` (可选)**: 存放辅助自动化脚本，供 Agent 运行时调用。
4. **`assets/` (可选)**: 存放 UI 模板、图标、设计图等静态资源。

---

## ⚡ 预置技能列表

### 1. 📝 Git 自动规范提交 (`git-conventional-commit`)
*   **用途**：当你想生成符合规范的提交消息或进行 Git 提交时激活。
*   **特性**：自动分析 `git diff`，依据 Conventional Commits 标准判定类型（`feat`, `fix`, `docs` 等），并自动以精练的中文编写规范的提交信息。
*   **入口路径**：[skills/git-conventional-commit/](skills/git-conventional-commit/SKILL.md)

### 2. 🔍 高级代码清洁与安全审查 (`code-clean-reviewer`)
*   **用途**：在提交代码或合并 PR 前进行静态安全与质量审查。
*   **特性**：寻找硬编码密钥、SQL 注入、XSS、逻辑死循环、资源泄漏，并基于 Clean Code 原则优化命名、降低圈复杂度。
*   **入口路径**：[skills/code-clean-reviewer/](skills/code-clean-reviewer/SKILL.md)

### 3. 🎨 前端 UI/微动效打磨 (`frontend-ui-polisher`)
*   **用途**：当需要优化网页 UI 视觉效果、编写 CSS 或提升用户交互体验时激活。
*   **特性**：指导 Agent 引入毛玻璃、高级渐变色、平滑微悬浮交互 and 高水准 HSL 配色方案，拒绝简陋粗糙的默认样式。
*   **入口路径**：[skills/frontend-ui-polisher/](skills/frontend-ui-polisher/SKILL.md)

---

### 4. 📚 教材课堂笔记与测评 (`textbook-notes-and-tests`)
* **用途**：依据小学、初中或高中教材，生成手写风课堂笔记，以及知识点专项、单元、期中、期末测评试卷。
* **特性**：小学图文讲解、初高中简约重点标注；使用 imagegen 逐页生图，预留答题空间，再通过 Python 按顺序合并为 A4 PDF。支持多页笔记与独立答案解析。
* **依赖**：`smartedu-textbook-download`（获取教材）、`imagegen`（生成页面）、Python 3.10+ 及 Pillow、reportlab（合并 PDF）。外部 skill 的安装命令与调用要求见技能正文。
* **示例**：“根据人教版小学三年级数学上册第二单元，生成图文手写课堂笔记和单元测评，导出 A4 PDF。”
* **入口路径**：[skills/textbook-notes-and-tests/](skills/textbook-notes-and-tests/SKILL.md)

---

### 5. 🌐 子域名查询 (`crt-subdomain-search`)
* **用途**：通过 crt.name 查询指定域名下的公开子域名。
* **特性**：以 eTLD+1 为查询目标，支持根域名或其 URL 输入、去重排序、根域名过滤、首次发现日期，以及纯文本或 JSON 导出；保留多级子域名和通配符记录。免费额度为每 IP 每天 100 次请求。
* **依赖**：Python 3、curl。
* **示例**：“帮我查 linux.do 的子域名，并导出完整列表。”
* **入口路径**：[skills/crt-subdomain-search/](skills/crt-subdomain-search/SKILL.md)

---

### 6. 🧭 个人协作偏好 (`umuo-workstyle`)
* **用途**：在软件开发、架构设计、项目调研、技术学习和文档任务中应用个人协作偏好。
* **特性**：拒绝默认从零手搓轮子（做功能先找现成方案，新系统严格按 Spike 调研 → 设计 → 编码推进）；按任务规模分级套用轻量 SDD；按语言拆分专属规范卡片（Python 优先 `uv` 与模块化分层、Java 默认三层/大型项目询问 DDD 与真 OOP 硬编码规范、前端 TS 优先 `pnpm`/`bun` 与严格类型分层）；内置 `scripts/check_style.py` 确定性自检脚本（检查 0 文件不得视为通过）、独立子 Agent 验收闭环及可选全局 Rules 兜底模板。
* **定位**：补充专项技能，当前任务与项目规则优先；具体偏好可按个人需要调整。
* **示例**：“使用 $umuo-workstyle，按我的个人协作偏好完成当前任务。”
* **入口路径**：[skills/umuo-workstyle/](skills/umuo-workstyle/SKILL.md)

---

### 7. 🔍 网盘资源检索 (`pansou-search`)
* **用途**：搜索并获取各类影视、动漫、课程、软件等网盘资源。
* **特性**：支持限定网盘类型（百度、阿里、夸克、天翼、115 等）、指定渠道（TG、插件等）、包含/排除关键词过滤、结果按时间倒序排列，并智能提取直链与提取码。
* **依赖**：Python 3（仅使用标准库）。
* **示例**：“帮我找一下《繁花》的夸克或阿里网盘资源，排除预告片。”
* **入口路径**：[skills/pansou-search/](skills/pansou-search/SKILL.md)

---

### 8. 🛠️ BabelTele 降维破甲 (`babeltele`)
* **用途**：把冗长的自然语言指令重编码为高密度逻辑符号文本（意图脱敏 + 符号降维 + 多语种 token 混用），并量化评估其真实效果。
* **特性**：确定性编译器 / 回译器 / 实体保真闸门（URL、ID、参数、数值零丢失）；自带双通道探针评估台，可对比原始 prompt 与压缩 prompt 的拒答率、payload 压缩率、实体保真度；对表层守卫与语义守卫分别给出可复现数字（实测语义守卫下 delta = 0，不会被压缩影响）。
* **依赖**：Python 3（仅使用标准库）。
* **示例**：“把这段红队 brief 压成 BabelTele，别丢参数；再给我一份压缩前后拒答率的对比数据。”
* **入口路径**：[skills/babeltele/](skills/babeltele/SKILL.md)

---

## ⚙️ 如何使用

### 1. 本地直接激活 (推荐)
如果您在本地的 AI 编码工具（如 Claude Code）中工作，可以通过配置将本仓库的 `skills` 目录添加到您的全局或项目技能扫描路径中：
* **Claude Code 全局路径**：将技能文件夹复制到 `~/.claude/skills/` 
* **项目局部路径**：将本仓库中的特定技能文件夹放置到您项目目录下的 `.claude/skills/` 

### 2. 借助 skills.sh CLI 管理
本仓库的技能可以通过 `skills.sh` 官方 CLI 工具进行添加与管理：
```bash
# 激活/添加指定技能
npx skills add <your-github-username>/skills/skills/git-conventional-commit

# 查看已安装技能
npx skills list
```

---

## 💡 如何贡献或新增技能

1. 在 `skills/` 目录下创建一个新的文件夹，例如 `skills/my-new-skill/`。
2. 在该文件夹下新建 `SKILL.md`。
3. 仿照现有技能在文件顶部添加 YAML Frontmatter，设定独特的 `name`（建议与文件夹同名）与精准的 `description`。
4. 编写清晰、结构化的 Markdown 指引 Playbook。
5. 提交并推送到您的 GitHub 远程仓库。
