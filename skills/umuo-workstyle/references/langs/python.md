# Python 开发与架构规范

写或修改 Python 项目与脚本时遵循本文件。目标：**用现代工具链（`uv` + `ruff` + `pytest`）规范起步，保持清晰的模块架构，绝不把逻辑“拉成一坨”**。

## 1. 项目初始化与依赖管理

- **优先复用成熟库，不手搓轮子**：需要实现解析、调度、HTTP、CLI、数据校验等通用能力时，先查现成成熟包并通过 `uv add` 接入，避免从零手写脆弱的替代实现。
- **优先使用 `uv`**：新项目与工具工程优先使用 `uv` 初始化和管理环境（`uv init`、`pyproject.toml`、`uv.lock`、`uv add`、`uv run`），避免手搓零散的 `requirements.txt` 或直接往系统全局环境 `pip install`。
- **老项目适配**：若现有仓库已经使用 Poetry / PDM / pipenv / 固定 venv，沿用项目现有方式，不擅自迁移工具链。
- **脚本与工程区分**：单次临时小脚本可使用 Python 标准库或 PEP 723 内联元数据（`uv run script.py`）；只要有明确复用价值或超过一个职责，直接建标准 `pyproject.toml` 项目。

## 2. 架构思维：拒绝“拉一坨”

无论项目大小，写之前先想清楚模块边界，避免把参数解析、业务规则、网络请求、文件读写和输出格式化全塞进一个几百上千行的 `main.py`。

- **推荐目录组织（`src/` 布局）**：
  ```text
  project/
  ├── pyproject.toml
  ├── src/<package_name>/
  │   ├── cli.py          # 或 api/：只做入参解析、依赖组装与结果展示
  │   ├── config.py       # 配置模型与环境变量加载（集中管理）
  │   ├── models.py       # 领域数据结构 / dataclass / Pydantic 模型
  │   ├── core/           # 核心业务逻辑（尽量纯函数/面向领域对象，不绑死外部 IO）
  │   └── adapters/       # 外部交互（HTTP、数据库、文件系统、第三方 SDK）
  └── tests/              # 对应核心逻辑与关键边界的 pytest 用例
  ```
- **核心与边界分离**：核心逻辑不直接 `print()`、不直接 `sys.exit()`、不硬编码读取命令行参数，这样既容易阅读，又能直接写单元测试。
- **面向对象与模块化结合**：有状态、有生命周期或成组行为的概念用类封装（或 `dataclass` + 方法），无状态转换用清晰短函数，按业务域分模块，不堆砌超大 `utils.py`。

```python
# Bad: 入口、HTTP 请求、业务筛选、写文件全部揉在一个函数里
def run():
    resp = requests.get("https://api.example.com/items", timeout=10).json()
    out = [x["name"] for x in resp if x.get("active") and x["score"] > 60]
    Path("result.txt").write_text("\n".join(out))

# Good: 拆分模型、纯业务过滤、外部 IO 适配器，入口只做编排
def filter_qualified_items(items: Sequence[Item], min_score: int = 60) -> list[Item]:
    """筛选启用且分值达标的条目。"""
    return [item for item in items if item.active and item.score > min_score]
```

## 3. 编码、类型与质量工具

- **缩进与格式**：4 空格缩进，禁用 Tab；默认使用 **`ruff`** 做格式化（`ruff format`）与静态检查（`ruff check`），并在 `pyproject.toml` 中配置规则（如行宽、导入排序 `I`、常见错误 `E/F/B/UP`）。
- **类型注解（Type Hints）**：公开函数、方法参数与返回值、数据结构字段默认补充清晰的类型注解（优先使用现代内置语法 `list[str]`、`dict[str, Any]`、`X | None`）。复杂配置或外部输入优先用 `dataclass` 或 `Pydantic` 建模，避免到处传递字段不明的裸 `dict`。
- **错误处理**：捕获具体异常，避免裸 `except:` 或吞掉异常静默失败；面向用户的错误提示写清原因与下一步动作。
- **中文文档与注释**：模块、类及核心函数写清晰的中文 docstring 说明职责与边界；复杂逻辑用中文注释解释“为什么这样做”，不复述代码字面意思。
- **测试默认 `pytest`**：针对核心业务规则、数据解析、状态变化与修复的 Bug 编写 `pytest` 用例（通过 `uv run pytest` 执行）。

## 4. 交付前检查与子 Agent 验收

1. 运行格式化与检查：`uv run ruff check .`（或项目配置的检查命令）以及 `uv run pytest`。
2. 运行本技能自带的规范自检脚本排查 Tab 与隐私路径/密钥泄露：
   ```bash
   python3 <skill-dir>/scripts/check_style.py --diff
   ```
3. **启动独立子 Agent 验收**：把需求/验收标准、改动内容、测试结果与本卡片交给独立子 Agent 审查（核对需求完整性、模块拆分不“拉一坨”、测试有效性与规范）；拿到 `APPROVED` 才交付，否则继续修复、重测并复验。
4. 报告实际运行过的命令、通过结果、验收轮次及尚未覆盖的验证项。
