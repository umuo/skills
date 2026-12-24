#!/usr/bin/env python3
"""umuo-workstyle 确定性代码规范与隐私自检脚本。

零外部依赖（仅使用 Python 3 标准库），用于在交付前自动扫描改动中的硬性规范违规：
- TAB_INDENT: 禁用 Tab 缩进（排除 Makefile、Go 等语法要求 Tab 的文件）
- SPACE_INDENT: 默认 4 空格缩进（项目 .editorconfig / Prettier 锁定其他宽度时沿用）
- NO_BRACE_CONTROL: Java / JS / TS / Kotlin / C# 等控制语句缺少花括号
- INLINE_CONTROL_BRACE: 控制语句花括号与语句体挤在同一行未换行
- JAVA_WILDCARD_IMPORT: Java 通配符导入（import xxx.*;）
- JAVA_INLINE_ANNOTATION: Java 声明注解与类/接口/枚举/Record/方法挤在同一行
- JAVA_SINGLE_LINE_JAVADOC: Java 类/接口/枚举/Record 使用单行 Javadoc
- JAVA_MISSING_JAVADOC: Java 类/接口/枚举/Record（含嵌套类型）缺少多行中文 Javadoc
- JAVA_JAVADOC_FORMAT: Java 类 Javadoc 未独立换行或缺少中文说明
- XML_INLINE_NESTING: XML 父子嵌套或兄弟标签挤在同一行
- PRIVACY_LEAK: 公开文件中疑似包含本机绝对路径或真实密钥

用法示例:
    python3 <skill-dir>/scripts/check_style.py --cwd /path/to/repo --diff
    python3 <skill-dir>/scripts/check_style.py --cwd /path/to/repo --staged
    python3 <skill-dir>/scripts/check_style.py --cwd /path/to/repo --base origin/master
    python3 <skill-dir>/scripts/check_style.py src/ pom.xml
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

# ---------- 常量与文件分类 ----------

C_LIKE_EXTS = {
    ".java",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".mjs",
    ".cjs",
    ".kt",
    ".kts",
    ".cs",
    ".cpp",
    ".cc",
    ".cxx",
    ".c",
    ".h",
    ".hpp",
    ".hh",
}
XML_EXTS = {".xml"}
JS_TS_EXTS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
INDENT_CHECK_EXTS = C_LIKE_EXTS | {".py", ".pyi"}
TAB_EXEMPT_NAMES = {"Makefile", "makefile", "GNUmakefile", ".gitmodules"}
TAB_EXEMPT_EXTS = {".mk", ".go", ".tsv", ".patch", ".diff"}
ALWAYS_SKIP_DIR_NAMES = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".idea",
    ".vscode",
}
OUTPUT_DIR_NAMES = {
    "target",
    "build",
    "dist",
    "out",
}
SKIP_FILE_NAMES = {
    "uv.lock",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "poetry.lock",
    "Cargo.lock",
}

PLACEHOLDER_USERS = {
    "user",
    "username",
    "yourname",
    "your-name",
    "your_name",
    "example",
    "alice",
    "bob",
    "demo",
    "test",
    "runner",
    "ubuntu",
    "root",
    "xxx",
    "placeholder",
    "name",
    "me",
}

PRIVACY_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("本机 macOS 路径", re.compile(r"/Users/([A-Za-z0-9._-]+)/")),
    ("本机 Linux 路径", re.compile(r"/home/([A-Za-z0-9._-]+)/")),
    ("本机 Windows 路径", re.compile(r"[A-Za-z]:\\Users\\([A-Za-z0-9._-]+)\\")),
    ("本机磁盘路径", re.compile(r"/Volumes/([A-Za-z0-9._\u4e00-\u9fff](?:[A-Za-z0-9._ \u4e00-\u9fff-]{0,39}[A-Za-z0-9._\u4e00-\u9fff-])?)/")),
    ("疑似 OpenAI/API 密钥", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("疑似 GitHub Token", re.compile(r"\b(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("疑似 AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("疑似 Google API Key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("疑似私钥头", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
]

JAVA_TYPE_DECL_RE = re.compile(
    r"^(?:public\s+|protected\s+|private\s+)?"
    r"(?:(?:abstract|final|static|sealed|non-sealed|strictfp)\s+)*"
    r"(?:class|interface|@interface|enum|record)\s+([A-Za-z_]\w*)\b"
)
JAVA_WILDCARD_IMPORT_RE = re.compile(r"^\s*import\s+(?:static\s+)?[\w.]+\.\*\s*;")
JAVA_DECL_AFTER_ANNO_RE = re.compile(
    r"^(?:public|protected|private|class|interface|@interface|enum|record|"
    r"abstract|final|static|synchronized|native|default|sealed|non-sealed|void)\b"
)
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
XML_TAG_RE = re.compile(r"<(/?)([A-Za-z_][\w:.-]*)(?:\s+(?:\"[^\"]*\"|'[^']*'|[^<>\"'])*)?\s*(/?)>")


@dataclass(frozen=True)
class Issue:
    """单条规范违规记录。"""

    file: str
    line: int
    rule: str
    message: str
    snippet: str = ""


@dataclass(frozen=True)
class Token:
    """供控制语句花括号检查使用的简化词法单元。"""

    kind: str  # "ident" | "punct"
    value: str
    line: int


# ---------- 基础辅助函数 ----------

def is_binary_bytes(raw: bytes) -> bool:
    """判断字节流是否可能是二进制文件。"""
    return b"\x00" in raw[:4096]


def should_skip_path(path: Path, base_dir: Path | None = None) -> bool:
    """跳过构建产物、依赖目录与锁文件。

    优先按相对 `base_dir` 的路径判定，避免仓库本身位于 `build/`、`out/` 等父目录下时全仓被跳过；
    任意位于 `src/` 下的 `build`/`target`/`dist`/`out`（如 `src/main/java/com/foo/build/`）视为源码包，不跳过。
    """
    if path.name in SKIP_FILE_NAMES:
        return True
    rel_path = path
    if base_dir is not None:
        try:
            rel_path = path.resolve().relative_to(base_dir.resolve())
        except ValueError:
            rel_path = path
    dir_parts = rel_path.parts[:-1]
    for idx, part in enumerate(dir_parts):
        if part in ALWAYS_SKIP_DIR_NAMES:
            return True
        if part in OUTPUT_DIR_NAMES and "src" not in dir_parts[:idx]:
            return True
    return False


def line_in_scope(line_no: int, changed_lines: set[int] | None) -> bool:
    """判断某一行是否处于本次需要检查的行集合中。"""
    return changed_lines is None or line_no in changed_lines


# ---------- 检查器 1：Tab 缩进 ----------

def check_tab_indent(path: Path, lines: list[str], changed_lines: set[int] | None) -> list[Issue]:
    """检查行首是否存在 Tab 缩进。"""
    if path.name in TAB_EXEMPT_NAMES or path.suffix.lower() in TAB_EXEMPT_EXTS:
        return []
    issues: list[Issue] = []
    for idx, line in enumerate(lines, start=1):
        if not line_in_scope(idx, changed_lines):
            continue
        if re.match(r"^ *\t", line):
            issues.append(
                Issue(
                    file=str(path),
                    line=idx,
                    rule="TAB_INDENT",
                    message="行首包含 Tab 缩进，请改用 4 个空格（或项目锁定的空格缩进）。",
                    snippet=line.rstrip(),
                )
            )
    return issues


# ---------- 检查器 1b：空格缩进宽度 ----------

def read_editorconfig_indent_size(path: Path) -> int | None:
    """向上查找 .editorconfig 中的 indent_size（尊重 root = true，近处优先）。"""
    resolved_size: int | None = None
    for parent in [path.parent, *path.parents]:
        config = parent / ".editorconfig"
        if config.is_file():
            try:
                text = config.read_text(encoding="utf-8")
            except OSError:
                text = ""
            size, is_root = _parse_editorconfig_indent_size(text, path)
            if resolved_size is None and size is not None:
                resolved_size = size
            if resolved_size is not None or is_root:
                break
        if parent == parent.parent:
            break
    return resolved_size


def _parse_editorconfig_indent_size(text: str, path: Path) -> tuple[int | None, bool]:
    """解析 .editorconfig 中与当前文件匹配的 indent_size 及 root 标志。"""
    suffix = path.suffix.lower()
    current_section = ""
    is_root = False
    generic_size: int | None = None
    specific_size: int | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current_section = line[1:-1].strip()
            continue
        if "=" not in line:
            continue
        key, value = [part.strip() for part in line.split("=", 1)]
        if not current_section:
            if key.lower() == "root" and value.lower() == "true":
                is_root = True
            continue
        if not _editorconfig_section_matches(current_section, path.name, suffix):
            continue
        if key == "indent_size" and value.isdigit():
            if current_section == "*":
                generic_size = int(value)
            else:
                specific_size = int(value)
    return (specific_size if specific_size is not None else generic_size), is_root


def _editorconfig_section_matches(section: str, filename: str, suffix: str) -> bool:
    """判断 editorconfig 节名是否匹配当前文件。"""
    if section == "*":
        return True
    if section == filename or section == f"*{suffix}":
        return True
    if section.startswith("*.{") and section.endswith("}"):
        candidates = {item.strip() for item in section[3:-1].split(",")}
        return suffix.lstrip(".") in candidates or filename in candidates
    return False


def read_prettier_indent_size(path: Path) -> int | None:
    """对前端 JS/TS 文件，向上查找 Prettier 配置中的 tabWidth（未显式指定时按 Prettier 默认 2 返回）。"""
    if path.suffix.lower() not in JS_TS_EXTS:
        return None
    for parent in [path.parent, *path.parents]:
        for name in (".prettierrc", ".prettierrc.json"):
            cfg = parent / name
            if cfg.is_file():
                try:
                    data = json.loads(cfg.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    data = None
                if isinstance(data, dict):
                    tab_width = data.get("tabWidth")
                    if isinstance(tab_width, int) and not isinstance(tab_width, bool):
                        return tab_width
                    return 2
        for yml_name in (".prettierrc.yml", ".prettierrc.yaml"):
            cfg = parent / yml_name
            if cfg.is_file():
                try:
                    text = cfg.read_text(encoding="utf-8")
                except OSError:
                    text = ""
                match = re.search(r"^\s*tabWidth\s*:\s*(\d+)\s*$", text, re.MULTILINE)
                return int(match.group(1)) if match else 2
        pkg = parent / "package.json"
        if pkg.is_file():
            try:
                data = json.loads(pkg.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                data = None
            if isinstance(data, dict):
                prettier_cfg = data.get("prettier")
                if isinstance(prettier_cfg, dict):
                    tab_width = prettier_cfg.get("tabWidth")
                    if isinstance(tab_width, int) and not isinstance(tab_width, bool):
                        return tab_width
                    return 2
        if parent == parent.parent:
            break
    return None


def _scan_skip_indent_lines(text: str, is_python: bool) -> set[int]:
    """收集不适合做倍距缩进检查的行号（多行字符串、块注释内部与未闭合括号/显式续行）。"""
    skip_lines: set[int] = set()
    n = len(text)
    i = 0
    line = 1
    paren_depth = 0
    in_triple: str | None = None
    in_backtick = False
    in_block_comment = False

    def mark_line_start(cur_line: int) -> None:
        if in_triple is not None or in_backtick or in_block_comment or paren_depth > 0:
            skip_lines.add(cur_line)

    while i < n:
        ch = text[i]
        if ch == "\n":
            line += 1
            i += 1
            mark_line_start(line)
            continue

        if in_block_comment:
            if ch == "*" and i + 1 < n and text[i + 1] == "/":
                in_block_comment = False
                i += 2
                continue
            i += 1
            continue

        if in_triple is not None:
            if ch == "\\":
                if i + 1 < n and text[i + 1] == "\n":
                    line += 1
                    mark_line_start(line)
                i += 2
                continue
            if text.startswith(in_triple, i):
                in_triple = None
                i += 3
                continue
            i += 1
            continue

        if in_backtick:
            if ch == "\\":
                if i + 1 < n and text[i + 1] == "\n":
                    line += 1
                    mark_line_start(line)
                i += 2
                continue
            if ch == "`":
                in_backtick = False
            i += 1
            continue

        if is_python:
            if ch == "#":
                end = text.find("\n", i)
                i = n if end == -1 else end
                continue
            if ch == "\\" and i + 1 < n and text[i + 1] == "\n":
                line += 1
                skip_lines.add(line)
                i += 2
                continue
            if text.startswith('"""', i) or text.startswith("'''", i):
                in_triple = text[i : i + 3]
                i += 3
                continue
            if ch in ('"', "'"):
                quote = ch
                i += 1
                while i < n and text[i] != "\n":
                    if text[i] == "\\":
                        if i + 1 < n and text[i + 1] == "\n":
                            line += 1
                            skip_lines.add(line)
                        i += 2
                        continue
                    if text[i] == quote:
                        i += 1
                        break
                    i += 1
                continue
        else:
            if ch == "/" and i + 1 < n and text[i + 1] == "/":
                end = text.find("\n", i)
                i = n if end == -1 else end
                continue
            if ch == "/" and i + 1 < n and text[i + 1] == "*":
                in_block_comment = True
                i += 2
                continue
            if text.startswith('"""', i):
                in_triple = '"""'
                i += 3
                continue
            if ch == "`":
                in_backtick = True
                i += 1
                continue
            if ch in ('"', "'"):
                quote = ch
                i += 1
                while i < n and text[i] != "\n":
                    if text[i] == "\\":
                        if i + 1 < n and text[i + 1] == "\n":
                            line += 1
                            skip_lines.add(line)
                        i += 2
                        continue
                    if text[i] == quote:
                        i += 1
                        break
                    i += 1
                continue

        open_chars = ("(", "[", "{") if is_python else ("(", "[")
        close_chars = (")", "]", "}") if is_python else (")", "]")
        if ch in open_chars:
            paren_depth += 1
        elif ch in close_chars and paren_depth > 0:
            paren_depth -= 1
        i += 1

    return skip_lines


def check_space_indent(path: Path, text: str, lines: list[str], changed_lines: set[int] | None) -> list[Issue]:
    """检查代码文件是否遵循默认 4 空格或项目锁定的缩进宽度。"""
    suffix = path.suffix.lower()
    if suffix not in INDENT_CHECK_EXTS:
        return []
    expected = read_editorconfig_indent_size(path)
    if expected is None:
        expected = read_prettier_indent_size(path)
    if expected is None:
        expected = 4
    if expected <= 1:
        return []

    skip_lines = _scan_skip_indent_lines(text, is_python=suffix in {".py", ".pyi"})
    issues: list[Issue] = []
    for idx, line in enumerate(lines, start=1):
        if not line_in_scope(idx, changed_lines) or idx in skip_lines:
            continue
        if not line.strip() or line.startswith("\t"):
            continue
        stripped = line.lstrip(" ")
        if stripped.startswith(("*", "//", "#", "/*", "<!--")):
            continue
        leading = len(line) - len(stripped)
        if leading == 0:
            continue
        if leading % expected != 0:
            issues.append(
                Issue(
                    file=str(path),
                    line=idx,
                    rule="SPACE_INDENT",
                    message=f"缩进宽度为 {leading} 个空格，默认应按 {expected} 空格一级缩进（项目锁定除外）。",
                    snippet=line.rstrip(),
                )
            )
    return issues


# ---------- 检查器 2：Java / JS / TS 控制语句花括号 ----------

def tokenize_c_like(text: str) -> list[Token]:
    """轻量词法扫描器：剥离注释与字符串字面量，提取标识符与符号 token。"""
    tokens: list[Token] = []
    n = len(text)
    i = 0
    line = 1

    while i < n:
        ch = text[i]
        if ch == "\n":
            line += 1
            i += 1
            continue
        if ch.isspace():
            i += 1
            continue

        # 单行注释
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            end = text.find("\n", i)
            if end == -1:
                break
            i = end
            continue

        # 块注释
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            if end == -1:
                break
            line += text.count("\n", i, end + 2)
            i = end + 2
            continue

        # Java 文本块 """..."""
        if text.startswith('"""', i):
            end = text.find('"""', i + 3)
            if end == -1:
                break
            line += text.count("\n", i, end + 3)
            i = end + 3
            tokens.append(Token("ident", "__STR__", line))
            continue

        # 字符串或模板字面量（普通单/双引号遇未转义换行即止，防止 JS/TS 正则内单个引号污染后续行）
        if ch in ('"', "'", "`"):
            quote = ch
            allow_newline = quote == "`"
            i += 1
            while i < n:
                cur = text[i]
                if cur == "\\":
                    if i + 1 < n and text[i + 1] == "\n":
                        line += 1
                    i += 2
                    continue
                if cur == "\n":
                    if not allow_newline:
                        break
                    line += 1
                if cur == quote:
                    i += 1
                    break
                i += 1
            tokens.append(Token("ident", "__STR__", line))
            continue

        # 标识符或关键字
        if ch.isalpha() or ch in ("_", "$"):
            start = i
            while i < n and (text[i].isalnum() or text[i] in ("_", "$")):
                i += 1
            tokens.append(Token("ident", text[start:i], line))
            continue

        # 其他符号
        tokens.append(Token("punct", ch, line))
        i += 1

    return tokens


def find_matching_paren(tokens: list[Token], open_idx: int) -> int | None:
    """从 '(' 位置找到配对的 ')' 下标。"""
    depth = 0
    for idx in range(open_idx, len(tokens)):
        if tokens[idx].kind == "punct":
            if tokens[idx].value == "(":
                depth += 1
            elif tokens[idx].value == ")":
                depth -= 1
                if depth == 0:
                    return idx
    return None


def check_control_braces(path: Path, text: str, lines: list[str], changed_lines: set[int] | None) -> list[Issue]:
    """检查 Java / JS / TS 的 if/else/for/while/do 是否携带花括号。"""
    if path.suffix.lower() not in C_LIKE_EXTS:
        return []

    tokens = tokenize_c_like(text)
    issues: list[Issue] = []
    count = len(tokens)

    for idx, tok in enumerate(tokens):
        if tok.kind != "ident" or tok.value not in {"if", "else", "for", "while", "do"}:
            continue
        if not line_in_scope(tok.line, changed_lines):
            continue

        # 排除属性访问（如 obj.if / obj.do）、标签名（如 else:）与 C/C++/C# 预处理指令（如 #if / #else）
        if idx > 0 and tokens[idx - 1].kind == "punct" and tokens[idx - 1].value in {".", ":", "#"}:
            continue
        if idx + 1 < count and tokens[idx + 1].kind == "punct" and tokens[idx + 1].value == ":":
            continue

        if tok.value in {"if", "for", "while"}:
            paren_idx = idx + 1
            # 支持 JS/TS 的 for await (...)
            if tok.value == "for" and paren_idx < count and tokens[paren_idx].value == "await":
                paren_idx += 1
            if paren_idx >= count or tokens[paren_idx].value != "(":
                continue
            close_idx = find_matching_paren(tokens, paren_idx)
            if close_idx is None or close_idx + 1 >= count:
                continue
            next_tok = tokens[close_idx + 1]
            # 放行 do { ... } while (...); 末尾的分号
            if tok.value == "while" and next_tok.value == ";":
                continue
            if next_tok.value != "{":
                issues.append(
                    Issue(
                        file=str(path),
                        line=tok.line,
                        rule="NO_BRACE_CONTROL",
                        message=f"控制语句 `{tok.value}` 缺少 `{{}}` 花括号（单行卫语句也须带花括号并换行）。",
                        snippet=lines[tok.line - 1].rstrip() if tok.line <= len(lines) else "",
                    )
                )
            elif close_idx + 2 < count and tokens[close_idx + 2].line == next_tok.line and tokens[close_idx + 2].value != "}":
                issues.append(
                    Issue(
                        file=str(path),
                        line=next_tok.line,
                        rule="INLINE_CONTROL_BRACE",
                        message=f"控制语句 `{tok.value}` 的 `{{` 后语句体挤在同一行，请换行缩进。",
                        snippet=lines[next_tok.line - 1].rstrip() if next_tok.line <= len(lines) else "",
                    )
                )
        elif tok.value == "else":
            if idx + 1 >= count:
                continue
            next_tok = tokens[idx + 1]
            if next_tok.value not in {"{", "if"}:
                issues.append(
                    Issue(
                        file=str(path),
                        line=tok.line,
                        rule="NO_BRACE_CONTROL",
                        message="控制语句 `else` 缺少 `{}` 花括号。",
                        snippet=lines[tok.line - 1].rstrip() if tok.line <= len(lines) else "",
                    )
                )
            elif next_tok.value == "{" and idx + 2 < count and tokens[idx + 2].line == next_tok.line and tokens[idx + 2].value != "}":
                issues.append(
                    Issue(
                        file=str(path),
                        line=next_tok.line,
                        rule="INLINE_CONTROL_BRACE",
                        message="控制语句 `else` 的 `{` 后语句体挤在同一行，请换行缩进。",
                        snippet=lines[next_tok.line - 1].rstrip() if next_tok.line <= len(lines) else "",
                    )
                )
        elif tok.value == "do":
            if idx + 1 >= count:
                continue
            next_tok = tokens[idx + 1]
            if next_tok.value != "{":
                issues.append(
                    Issue(
                        file=str(path),
                        line=tok.line,
                        rule="NO_BRACE_CONTROL",
                        message="控制语句 `do` 缺少 `{}` 花括号。",
                        snippet=lines[tok.line - 1].rstrip() if tok.line <= len(lines) else "",
                    )
                )
            elif idx + 2 < count and tokens[idx + 2].line == next_tok.line and tokens[idx + 2].value != "}":
                issues.append(
                    Issue(
                        file=str(path),
                        line=next_tok.line,
                        rule="INLINE_CONTROL_BRACE",
                        message="控制语句 `do` 的 `{` 后语句体挤在同一行，请换行缩进。",
                        snippet=lines[next_tok.line - 1].rstrip() if next_tok.line <= len(lines) else "",
                    )
                )

    return issues


# ---------- 检查器 3：Java 通配符导入与类多行中文 Javadoc ----------

def _strip_java_non_code_lines(text: str) -> list[str]:
    """逐字符剥离 Java 注释、普通字符串、字符字面量与文本块内容，保持与原文严格行号对齐。"""
    out: list[str] = []
    n = len(text)
    i = 0
    in_block_comment = False
    in_text_block = False

    while i < n:
        ch = text[i]
        if ch == "\n":
            out.append("\n")
            i += 1
            continue

        if in_block_comment:
            if ch == "*" and i + 1 < n and text[i + 1] == "/":
                in_block_comment = False
                out.append("  ")
                i += 2
                continue
            out.append(" ")
            i += 1
            continue

        if in_text_block:
            # 正确处理 JEP 378 文本块内的转义序列（如 \""" 与 \\）
            if ch == "\\":
                if i + 1 < n and text[i + 1] == "\n":
                    out.append(" \n")
                    i += 2
                    continue
                out.append("  ")
                i += 2
                continue
            if text.startswith('"""', i):
                in_text_block = False
                out.append("   ")
                i += 3
                continue
            out.append(" ")
            i += 1
            continue

        # 单行注释
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            end = text.find("\n", i)
            if end == -1:
                out.append(" " * (n - i))
                break
            out.append(" " * (end - i))
            i = end
            continue

        # 块注释
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            in_block_comment = True
            out.append("  ")
            i += 2
            continue

        # Java 文本块起点 """
        if text.startswith('"""', i):
            in_text_block = True
            out.append("   ")
            i += 3
            continue

        # 普通字符串与字符字面量（保留引号外的声明注解括号结构）
        if ch in ('"', "'"):
            quote = ch
            out.append(quote)
            i += 1
            while i < n and text[i] != "\n":
                if text[i] == "\\":
                    out.append("  ")
                    i += 2
                    continue
                if text[i] == quote:
                    out.append(quote)
                    i += 1
                    break
                out.append(" ")
                i += 1
            continue

        out.append(ch)
        i += 1

    return "".join(out).splitlines()


def check_java_rules(path: Path, text: str, lines: list[str], changed_lines: set[int] | None) -> list[Issue]:
    """检查 Java 通配符导入、声明注解独立成行与类/接口/枚举/Record 的多行中文 Javadoc。"""
    if path.suffix.lower() != ".java":
        return []
    if path.name in {"package-info.java", "module-info.java"}:
        return []

    code_lines = _strip_java_non_code_lines(text)
    issues: list[Issue] = []

    for idx, code_line in enumerate(code_lines, start=1):
        raw_line = lines[idx - 1]
        stripped = code_line.strip()
        if not stripped:
            continue

        if JAVA_WILDCARD_IMPORT_RE.match(code_line) and line_in_scope(idx, changed_lines):
            issues.append(
                Issue(
                    file=str(path),
                    line=idx,
                    rule="JAVA_WILDCARD_IMPORT",
                    message="禁止使用通配符导入（`import ....*;`），请改为显式逐项导入。",
                    snippet=raw_line.rstrip(),
                )
            )
            continue

        # 检查声明注解是否与类/方法声明挤在同一行（跳过 @interface 定义本身）
        if stripped.startswith("@") and not stripped.startswith("@interface") and line_in_scope(idx, changed_lines):
            rest = _after_leading_annotation(stripped)
            if rest and JAVA_DECL_AFTER_ANNO_RE.match(rest):
                issues.append(
                    Issue(
                        file=str(path),
                        line=idx,
                        rule="JAVA_INLINE_ANNOTATION",
                        message="Java 声明注解应放在声明上方并独立成行，不要与类或方法声明挤在同一行。",
                        snippet=raw_line.rstrip(),
                    )
                )

        match = JAVA_TYPE_DECL_RE.match(stripped)
        if not match:
            continue
        type_name = match.group(1)
        doc_issue = _inspect_type_javadoc(path, lines, idx, type_name, changed_lines)
        if doc_issue is not None:
            issues.append(doc_issue)

    return issues


def _after_leading_annotation(stripped: str) -> str:
    """剥离行首单个注解（含可选括号参数），返回同行剩余内容。"""
    match = re.match(r"^@[A-Za-z_][\w.]*", stripped)
    if not match:
        return ""
    pos = match.end()
    n = len(stripped)
    while pos < n and stripped[pos].isspace():
        pos += 1
    if pos < n and stripped[pos] == "(":
        depth = 0
        in_str: str | None = None
        while pos < n:
            ch = stripped[pos]
            if in_str:
                if ch == "\\":
                    pos += 2
                    continue
                if ch == in_str:
                    in_str = None
            else:
                if ch in ('"', "'"):
                    in_str = ch
                elif ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        pos += 1
                        break
            pos += 1
        if depth != 0:
            return ""
    return stripped[pos:].strip()


def _inspect_type_javadoc(
    path: Path,
    lines: list[str],
    decl_line: int,
    type_name: str,
    changed_lines: set[int] | None,
) -> Issue | None:
    """沿类型声明向上跳过注解与空行，核验其 Javadoc 是否为多行中文形态。"""
    cursor = decl_line - 2  # 转为 0-based 下标
    paren_balance = 0

    # 跳过紧邻声明上方的注解（含多行注解）和空行
    while cursor >= 0:
        text = lines[cursor].strip()
        if not text:
            cursor -= 1
            continue
        if paren_balance > 0:
            paren_balance += text.count(")") - text.count("(")
            cursor -= 1
            continue
        if text.startswith("@"):
            cursor -= 1
            continue
        if text.endswith(")") and "@" not in text:
            # 可能是多行注解的结束行，向上回溯找对应的 @Annotation
            probe = cursor
            balance = text.count(")") - text.count("(")
            while probe > 0 and balance > 0:
                probe -= 1
                probe_text = lines[probe].strip()
                balance += probe_text.count(")") - probe_text.count("(")
            if lines[probe].strip().startswith("@"):
                cursor = probe - 1
                continue
        break

    # 计算本次改动是否触及该类型声明或其紧邻注释区
    check_range = set(range(max(1, cursor + 1), decl_line + 1))
    if changed_lines is not None and not (check_range & changed_lines):
        return None

    if cursor < 0 or not lines[cursor].strip().endswith("*/"):
        return Issue(
            file=str(path),
            line=decl_line,
            rule="JAVA_MISSING_JAVADOC",
            message=f"类型 `{type_name}` 缺少多行中文 Javadoc 注释。",
            snippet=lines[decl_line - 1].rstrip(),
        )

    end_idx = cursor
    start_idx = end_idx
    while start_idx >= 0 and "/*" not in lines[start_idx]:
        start_idx -= 1

    if start_idx < 0 or not lines[start_idx].strip().startswith("/**"):
        return Issue(
            file=str(path),
            line=decl_line,
            rule="JAVA_MISSING_JAVADOC",
            message=f"类型 `{type_name}` 上方不是 Javadoc（需以 `/**` 开头的多行中文注释）。",
            snippet=lines[decl_line - 1].rstrip(),
        )

    # 若仅修改了注释块内部，也需要纳入作用域判断
    doc_range = set(range(start_idx + 1, decl_line + 1))
    if changed_lines is not None and not (doc_range & changed_lines):
        return None

    if start_idx == end_idx:
        return Issue(
            file=str(path),
            line=start_idx + 1,
            rule="JAVA_SINGLE_LINE_JAVADOC",
            message=f"类型 `{type_name}` 的 Javadoc 被压成了单行，请拆分为 `/**` 与 `*/` 独立成行的多行中文 Javadoc。",
            snippet=lines[start_idx].rstrip(),
        )

    start_text = lines[start_idx].strip()
    end_text = lines[end_idx].strip()
    block_text = "\n".join(lines[start_idx : end_idx + 1])

    if start_text != "/**" or end_text != "*/":
        return Issue(
            file=str(path),
            line=start_idx + 1,
            rule="JAVA_JAVADOC_FORMAT",
            message=f"类型 `{type_name}` 的 Javadoc 需保证 `/**` 与 `*/` 各自独立成行。",
            snippet=lines[start_idx].rstrip(),
        )

    if not CJK_RE.search(block_text):
        return Issue(
            file=str(path),
            line=start_idx + 1,
            rule="JAVA_JAVADOC_FORMAT",
            message=f"类型 `{type_name}` 的 Javadoc 缺少中文说明。",
            snippet=lines[start_idx + 1].rstrip() if start_idx + 1 <= end_idx else "",
        )

    return None


# ---------- 检查器 4：XML 父子嵌套同行检查 ----------

def check_xml_inline_nesting(path: Path, lines: list[str], changed_lines: set[int] | None) -> list[Issue]:
    """检查 XML 文件是否存在父子嵌套或兄弟标签挤在同一行的问题。"""
    if path.suffix.lower() not in XML_EXTS:
        return []

    issues: list[Issue] = []
    in_comment = False
    in_cdata = False

    for idx, raw_line in enumerate(lines, start=1):
        cleaned = raw_line

        if in_comment:
            end = cleaned.find("-->")
            if end == -1:
                continue
            cleaned = cleaned[end + 3 :]
            in_comment = False

        if in_cdata:
            end = cleaned.find("]]>")
            if end == -1:
                continue
            cleaned = cleaned[end + 3 :]
            in_cdata = False

        # 剔除行内完整注释、CDATA 与 XML 处理指令/DOCTYPE
        cleaned = re.sub(r"<!--.*?-->", "", cleaned)
        cleaned = re.sub(r"<!\[CDATA\[.*?\]\]>", "", cleaned)
        cleaned = re.sub(r"<\?.*?\?>", "", cleaned)
        cleaned = re.sub(r"<!DOCTYPE[^>]*>", "", cleaned)

        if "<!--" in cleaned:
            cleaned = cleaned[: cleaned.find("<!--")]
            in_comment = True
        if "<![CDATA[" in cleaned:
            cleaned = cleaned[: cleaned.find("<![CDATA[")]
            in_cdata = True

        if not line_in_scope(idx, changed_lines):
            continue

        tags = XML_TAG_RE.findall(cleaned)
        if len(tags) <= 1:
            continue

        # 仅放行最内层叶节点：<tag>text</tag>（两个标签、同名且先开后闭、均非自闭合）
        is_single_leaf = (
            len(tags) == 2
            and tags[0][0] == ""
            and tags[0][2] == ""
            and tags[1][0] == "/"
            and tags[1][2] == ""
            and tags[0][1] == tags[1][1]
        )
        if not is_single_leaf:
            issues.append(
                Issue(
                    file=str(path),
                    line=idx,
                    rule="XML_INLINE_NESTING",
                    message="XML 父子嵌套或同级多个标签挤在同一行，请拆分为多行并逐级缩进。",
                    snippet=raw_line.rstrip(),
                )
            )

    return issues


# ---------- 检查器 5：疑似本机隐私路径与真实密钥 ----------

def check_privacy_leaks(path: Path, lines: list[str], changed_lines: set[int] | None) -> list[Issue]:
    """扫描公开代码中可能误写入的本机路径和真实密钥。"""
    # 跳过本检查脚本自身（包含正则定义）
    if path.resolve() == Path(__file__).resolve():
        return []

    issues: list[Issue] = []
    for idx, line in enumerate(lines, start=1):
        if not line_in_scope(idx, changed_lines):
            continue
        if "check_style: ignore" in line:
            continue

        for label, pattern in PRIVACY_PATTERNS:
            for match in pattern.finditer(line):
                matched = match.group(0)
                if match.lastindex:
                    username = match.group(1).lower()
                    if username in PLACEHOLDER_USERS or username.startswith("<"):
                        continue
                # 排除明显的示例/占位密钥
                upper = matched.upper()
                if any(marker in upper for marker in ("EXAMPLE", "XXXX", "00000000", "DUMMY", "FAKE")):
                    continue
                issues.append(
                    Issue(
                        file=str(path),
                        line=idx,
                        rule="PRIVACY_LEAK",
                        message=f"疑似泄露{label}，请改用相对路径、环境变量或占位符。",
                        snippet=line.rstrip(),
                    )
                )
                break

    return issues


# ---------- Git Diff 解析与目标收集 ----------

def parse_git_diff_added_lines(diff_text: str) -> dict[Path, set[int]]:
    """解析 `git diff -U0` 输出，返回每个文件新增或修改的行号集合。"""
    changed: dict[Path, set[int]] = {}
    current_file: Path | None = None
    hunk_re = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")

    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            current_file = Path(line[6:])
            changed.setdefault(current_file, set())
        elif line.startswith("+++ /dev/null"):
            current_file = None
        elif current_file is not None and line.startswith("@@ "):
            match = hunk_re.match(line)
            if not match:
                continue
            start = int(match.group(1))
            count = int(match.group(2)) if match.group(2) is not None else 1
            if count > 0:
                changed[current_file].update(range(start, start + count))

    return changed


def run_git(args: list[str], cwd: Path) -> str:
    """执行 git 子命令并返回标准输出。"""
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"git {' '.join(args)} 执行失败")
    return proc.stdout


def collect_git_targets(mode: str, base: str | None, cwd: Path) -> tuple[Path, dict[Path, set[int] | None]]:
    """根据 git 模式收集仓库根目录及待检查文件与改动行集合。"""
    try:
        repo_root = Path(run_git(["rev-parse", "--show-toplevel"], cwd).strip())
    except RuntimeError as exc:
        raise RuntimeError(
            f"目录 `{cwd}` 不是 Git 仓库，无法使用 --diff/--staged/--base；"
            "请直接传入文件或目录路径扫描（例如：python3 check_style.py src/ pom.xml）。"
        ) from exc
    targets: dict[Path, set[int] | None] = {}

    if mode == "staged":
        diff_out = run_git(["diff", "--cached", "-U0", "--no-color"], repo_root)
        for rel_path, line_set in parse_git_diff_added_lines(diff_out).items():
            full = repo_root / rel_path
            if full.is_file():
                targets[full] = line_set
        return repo_root, targets

    diff_args = ["diff", "-U0", "--no-color"]
    if base:
        diff_args.append(base)
    else:
        diff_args.append("HEAD")

    try:
        diff_out = run_git(diff_args, repo_root)
    except RuntimeError:
        # 兼容尚无提交的新仓库：退回仅检查暂存与未跟踪文件
        diff_out = run_git(["diff", "--cached", "-U0", "--no-color"], repo_root)

    for rel_path, line_set in parse_git_diff_added_lines(diff_out).items():
        full = repo_root / rel_path
        if full.is_file():
            targets[full] = line_set

    # 未跟踪的新增文件做整文件扫描
    untracked = run_git(["ls-files", "--others", "--exclude-standard"], repo_root)
    for rel in untracked.splitlines():
        if not rel.strip():
            continue
        full = repo_root / rel.strip()
        if full.is_file():
            targets[full] = None

    return repo_root, targets


def collect_path_targets(raw_paths: Iterable[str]) -> dict[Path, tuple[set[int] | None, Path]]:
    """收集显式指定的文件或目录，返回 `{文件路径: (变更行集合, 相对路径判定基准目录)}`。"""
    targets: dict[Path, tuple[set[int] | None, Path]] = {}
    for raw in raw_paths:
        p = Path(raw).resolve()
        if p.is_file():
            targets[p] = (None, p.parent)
        elif p.is_dir():
            # 以传入目录的父目录为基准：既剥离仓库外部祖先目录，又保留目录自身名称（如显式传入 `src`）
            scan_base = p.parent
            for child in sorted(p.rglob("*")):
                if child.is_file() and not should_skip_path(child, base_dir=scan_base):
                    targets[child] = (None, scan_base)
    return targets


# ---------- 编排与 CLI 入口 ----------

def check_file(path: Path, changed_lines: set[int] | None, base_dir: Path | None = None) -> list[Issue]:
    """对单个文件依次执行适用的检查器。"""
    if should_skip_path(path, base_dir=base_dir) or not path.is_file():
        return []
    try:
        raw = path.read_bytes()
    except OSError:
        return []
    if is_binary_bytes(raw):
        return []

    text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines()

    issues: list[Issue] = []
    issues.extend(check_tab_indent(path, lines, changed_lines))
    issues.extend(check_space_indent(path, text, lines, changed_lines))
    issues.extend(check_control_braces(path, text, lines, changed_lines))
    issues.extend(check_java_rules(path, text, lines, changed_lines))
    issues.extend(check_xml_inline_nesting(path, lines, changed_lines))
    issues.extend(check_privacy_leaks(path, lines, changed_lines))
    return sorted(issues, key=lambda item: (item.line, item.rule))


def format_report(issues: list[Issue], checked_count: int) -> str:
    """生成人类与 AI 均易读的文本检查报告。"""
    if checked_count == 0:
        return (
            "[WARN] 已检查 0 个文件，不能视为自检通过。"
            "请确认 --cwd 指向目标项目，或显式传入本次改动路径；若改动已提交，改用 --base。"
        )
    if not issues:
        return f"[PASS] 已检查 {checked_count} 个文件，未发现硬性规范或隐私违规。"

    out = [f"[FAIL] 已检查 {checked_count} 个文件，发现 {len(issues)} 处规范/隐私问题："]
    for issue in issues:
        out.append(f"- {issue.file}:{issue.line} [{issue.rule}] {issue.message}")
        if issue.snippet:
            out.append(f"    > {issue.snippet.strip()}")
    return "\n".join(out)


def build_parser() -> argparse.ArgumentParser:
    """构建命令行参数解析器。"""
    parser = argparse.ArgumentParser(description="umuo-workstyle 代码规范与隐私自检工具")
    parser.add_argument("paths", nargs="*", help="显式指定要扫描的文件或目录")
    parser.add_argument("--cwd", help="指定目标仓库或工作目录（默认当前目录）")
    parser.add_argument("--diff", action="store_true", help="扫描 git 工作区未提交改动与新文件（默认行为）")
    parser.add_argument("--staged", action="store_true", help="仅扫描 git 暂存区改动")
    parser.add_argument("--base", help="对比指定 git ref（如 origin/master）的改动")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出检查结果")
    return parser


def main(argv: list[str] | None = None) -> int:
    """命令行主入口。"""
    args = build_parser().parse_args(argv)
    cwd = Path(args.cwd).resolve() if args.cwd else Path.cwd()

    try:
        if args.paths:
            resolved_paths = [
                str((cwd / p) if not Path(p).is_absolute() else Path(p))
                for p in args.paths
            ]
            path_entries = collect_path_targets(resolved_paths)
        elif args.staged:
            scan_base, git_targets = collect_git_targets("staged", None, cwd)
            path_entries = {p: (lines, scan_base) for p, lines in git_targets.items()}
        elif args.base:
            scan_base, git_targets = collect_git_targets("diff", args.base, cwd)
            path_entries = {p: (lines, scan_base) for p, lines in git_targets.items()}
        else:
            scan_base, git_targets = collect_git_targets("diff", None, cwd)
            path_entries = {p: (lines, scan_base) for p, lines in git_targets.items()}
    except RuntimeError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    all_issues: list[Issue] = []
    checked_count = 0
    for path, (changed_lines, effective_base) in sorted(path_entries.items()):
        if should_skip_path(path, base_dir=effective_base):
            continue
        checked_count += 1
        all_issues.extend(check_file(path, changed_lines, base_dir=effective_base))

    empty_scan = checked_count == 0
    if args.json:
        payload = {
            "passed": (not empty_scan) and len(all_issues) == 0,
            "checked_files": checked_count,
            "issue_count": len(all_issues),
            "issues": [asdict(item) for item in all_issues],
        }
        if empty_scan:
            payload["warning"] = (
                "已检查 0 个文件，不能视为自检通过。"
                "请确认 --cwd 指向目标项目，或显式传入本次改动路径；若改动已提交，改用 --base。"
            )
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(format_report(all_issues, checked_count))

    if empty_scan:
        return 2
    return 0 if not all_issues else 1


if __name__ == "__main__":
    raise SystemExit(main())
