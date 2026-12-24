# 全局 Rules 精简兜底模板（可选）

Skill 按需触发。若小改动时 Agent 可能跳过本技能，可把下面这段放入全局 `AGENTS.md` / `CLAUDE.md` / User Rules，用来兜底硬规范，并在中大型任务中触发完整技能。

```markdown
## umuo 个人开发默认规范
- 涉及编码、架构设计、新项目初始化、技术调研或项目文档时，优先读取并遵循 `umuo-workstyle` 技能。
- 实现新功能先查现有工程与成熟开源库；做新系统按「需求与验收 → 开源 Spike → 架构设计 → 编码」推进。
- 按职责拆模块。Python 优先 `uv`（`ruff` + `pytest`）；Java 默认三层，大型多域项目初始化前先问三层还是 DDD，行为归属对象；前端优先严格 TypeScript + `pnpm` 或 `bun`。
- 新增与修改代码：默认 4 空格，禁用 Tab（项目锁定除外）；支持 `{}` 的语言中 `if/else/for/while/do` 始终带 `{}` 并换行；Java 类/接口/枚举/Record 使用多行中文 Javadoc，声明注解独立成行，禁止 `import xxx.*;`；XML 父子嵌套标签分行缩进。
- 公开代码、文档与配置不泄露本机绝对路径与真实密钥；`commit/push/deploy` 以当前任务明确授权为准。
- 交付前在目标项目运行 `check_style.py --cwd <项目根> --diff`；检查了 0 个文件不得视为通过。业务逻辑或缺陷修复代码须启动独立子 Agent 验收，拿到 `APPROVED` 才交付（超 3 轮未收敛再汇报用户）。
```
