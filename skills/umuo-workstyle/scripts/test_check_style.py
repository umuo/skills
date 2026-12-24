#!/usr/bin/env python3
"""check_style.py 的回归测试。"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "check_style.py"


def run_checker(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    """运行自检脚本并返回完整进程结果。"""
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(cwd) if cwd is not None else None,
        capture_output=True,
        text=True,
        check=False,
    )


class CheckStyleTest(unittest.TestCase):
    """覆盖硬规范漏检、误报与空扫描告警。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write(self, relative: str, content: str) -> Path:
        """写入样例文件并返回绝对路径。"""
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def test_java_hard_rules(self) -> None:
        """缺 Javadoc、单行 Javadoc、通配符导入与无花括号控制语句都应失败。"""
        self.write(
            "NoJavadoc.java",
            "import java.util.*;\n"
            "\n"
            "public class NoJavadoc {\n"
            "    /** 单行嵌套注释 */\n"
            "    public static class BadInner {\n"
            "    }\n"
            "    public void run() {\n"
            "        if (true) return;\n"
            "    }\n"
            "}\n",
        )
        result = run_checker(str(self.root / "NoJavadoc.java"))
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("JAVA_WILDCARD_IMPORT", result.stdout)
        self.assertIn("JAVA_MISSING_JAVADOC", result.stdout)
        self.assertIn("JAVA_SINGLE_LINE_JAVADOC", result.stdout)
        self.assertIn("NO_BRACE_CONTROL", result.stdout)

    def test_standard_java_passes(self) -> None:
        """标准布局的合规 Java 文件应通过。"""
        self.write(
            "Standard.java",
            "package demo;\n"
            "\n"
            "import java.util.List;\n"
            "\n"
            "/**\n"
            " * 标准布局：包名、导入后再写类注释。\n"
            " */\n"
            "public class Standard {\n"
            "    public void run(List<String> items) {\n"
            "        if (items.isEmpty()) {\n"
            "            return;\n"
            "        }\n"
            "    }\n"
            "}\n",
        )
        result = run_checker(str(self.root / "Standard.java"))
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("[PASS]", result.stdout)

    def test_nested_type_requires_javadoc(self) -> None:
        """嵌套类型缺少 Javadoc 时应失败。"""
        self.write(
            "Nested.java",
            "/**\n"
            " * 外层类型。\n"
            " */\n"
            "public class Nested {\n"
            "    public static class Inner {\n"
            "    }\n"
            "}\n",
        )
        result = run_checker(str(self.root / "Nested.java"))
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("JAVA_MISSING_JAVADOC", result.stdout)
        self.assertIn("Inner", result.stdout)

    def test_src_build_is_not_skipped(self) -> None:
        """`src/build` 是源码目录，不能按构建产物跳过。"""
        self.write(
            "src/build/Hidden.java",
            "public class Hidden {\n"
            "    public void run() {\n"
            "        if (true) return;\n"
            "    }\n"
            "}\n",
        )
        result = run_checker(str(self.root / "src"))
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("Hidden.java", result.stdout)

    def test_project_build_dir_is_skipped(self) -> None:
        """项目根下的 build 目录仍视为构建产物。"""
        self.write(
            "build/Generated.java",
            "public class Generated {\n"
            "    public void run() {\n"
            "        if (true) return;\n"
            "    }\n"
            "}\n",
        )
        result = run_checker(str(self.root))
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("[WARN]", result.stdout)

    def test_two_space_indent_fails_by_default(self) -> None:
        """未锁定缩进时，2 空格代码应失败。"""
        self.write(
            "TwoSpace.java",
            "/**\n"
            " * 两空格缩进。\n"
            " */\n"
            "public class TwoSpace {\n"
            "  public void run(boolean ok) {\n"
            "    if (ok) {\n"
            "      return;\n"
            "    }\n"
            "  }\n"
            "}\n",
        )
        self.write(
            "two_space.py",
            "def run(ok):\n"
            "  if ok:\n"
            "    return 1\n"
            "  return 0\n",
        )
        java_result = run_checker(str(self.root / "TwoSpace.java"))
        py_result = run_checker(str(self.root / "two_space.py"))
        self.assertEqual(java_result.returncode, 1, java_result.stdout)
        self.assertIn("SPACE_INDENT", java_result.stdout)
        self.assertEqual(py_result.returncode, 1, py_result.stdout)
        self.assertIn("SPACE_INDENT", py_result.stdout)

    def test_editorconfig_can_lock_two_space_indent(self) -> None:
        """项目 .editorconfig 锁定 2 空格时应沿用项目宽度。"""
        self.write(
            ".editorconfig",
            "root = true\n"
            "\n"
            "[*]\n"
            "indent_size = 4\n"
            "\n"
            "[*.java]\n"
            "indent_size = 2\n",
        )
        self.write(
            "Locked.java",
            "/**\n"
            " * 项目锁定两空格。\n"
            " */\n"
            "public class Locked {\n"
            "  public void run(boolean ok) {\n"
            "    if (ok) {\n"
            "      return;\n"
            "    }\n"
            "  }\n"
            "}\n",
        )
        result = run_checker(str(self.root / "Locked.java"))
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_kotlin_missing_braces(self) -> None:
        """Kotlin 控制语句缺少花括号时应失败。"""
        self.write(
            "Main.kt",
            "fun main() {\n"
            "    if (true) return\n"
            "}\n",
        )
        result = run_checker(str(self.root / "Main.kt"))
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("NO_BRACE_CONTROL", result.stdout)

    def test_privacy_detects_home_and_volume_paths(self) -> None:
        """本机家目录与磁盘路径（含带空格卷名）都应检出，文档提及目录前缀不应误报。"""
        home_path = "/Users/" + "janedoe/secret"  # check_style: ignore
        volume_path = "/Volumes/" + "Work Disk/project"  # check_style: ignore
        self.write(
            "leak.md",
            f"home: {home_path}\n"
            f"disk: {volume_path}\n"
            "placeholder: /Users/user/demo\n"
            "doc: 不要写入 `/Volumes/` 等路径；不要写入 /Volumes/或 /Users/ 路径；支持 `a / b`。\n",
        )
        result = run_checker(str(self.root / "leak.md"))
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("PRIVACY_LEAK", result.stdout)
        self.assertIn(home_path, result.stdout)
        self.assertIn(volume_path, result.stdout)
        self.assertNotIn("/Users/user/demo", result.stdout)
        self.assertNotIn("不要写入", result.stdout)

    def test_empty_diff_is_not_pass(self) -> None:
        """干净仓库的 --diff 不能报 PASS。"""
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.name", "test"], cwd=self.root, check=True)
        self.write("README.md", "ok\n")
        subprocess.run(["git", "add", "README.md"], cwd=self.root, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=self.root, check=True)

        result = run_checker("--cwd", str(self.root), "--diff", "--json")
        self.assertEqual(result.returncode, 2, result.stdout)
        payload = json.loads(result.stdout)
        self.assertFalse(payload["passed"])
        self.assertEqual(payload["checked_files"], 0)
        self.assertIn("warning", payload)

    def test_xml_inline_nesting(self) -> None:
        """XML 父子标签同行应失败，叶节点单行闭合可通过。"""
        self.write(
            "pom.xml",
            "<project>\n"
            "    <includes><include>*.java</include></includes>\n"
            "</project>\n",
        )
        bad = run_checker(str(self.root / "pom.xml"))
        self.assertEqual(bad.returncode, 1, bad.stdout)
        self.assertIn("XML_INLINE_NESTING", bad.stdout)

        self.write(
            "ok.xml",
            "<project>\n"
            "    <includes>\n"
            "        <include>*.java</include>\n"
            "    </includes>\n"
            "</project>\n",
        )
        good = run_checker(str(self.root / "ok.xml"))
        self.assertEqual(good.returncode, 0, good.stdout)

    def test_inline_control_brace_and_java_inline_annotation(self) -> None:
        """控制语句同行花括号与 Java 同行声明注解都应失败，参数注解应放行。"""
        self.write(
            "InlineBad.java",
            "/**\n"
            " * 同行格式测试。\n"
            " */\n"
            "@Service public class InlineBad {\n"
            "    @Override public void run(int x) {\n"
            "        if (x > 0) { return; }\n"
            "    }\n"
            "    public void ok(@RequestParam String id) {\n"
            "        if (id != null) {\n"
            "            return;\n"
            "        }\n"
            "    }\n"
            "}\n",
        )
        result = run_checker(str(self.root / "InlineBad.java"))
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("JAVA_INLINE_ANNOTATION", result.stdout)
        self.assertIn("INLINE_CONTROL_BRACE", result.stdout)
        self.assertNotIn("@RequestParam", result.stdout)

    def test_java_text_block_does_not_false_positive(self) -> None:
        """Java 文本块内的 2 空格 JSON 和示例类文本不应误报。"""
        self.write(
            "TextBlockDemo.java",
            "/**\n"
            " * 文本块防误报示例。\n"
            " */\n"
            "public class TextBlockDemo {\n"
            "    String json = \"\"\"\n"
            "        {\n"
            "          \"a\": 1\n"
            "        }\n"
            "        \"\"\";\n"
            "    String sample = \"\"\"\n"
            "        public class FakeInString {}\n"
            "        \"\"\";\n"
            "}\n",
        )
        result = run_checker(str(self.root / "TextBlockDemo.java"))
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_python_docstring_and_hanging_indent_pass(self) -> None:
        """Python 三引号文档列表与 PEP 8 括号续行对齐不应误报 SPACE_INDENT。"""
        self.write(
            "clean.py",
            "def demo(a: int, b: int) -> int:\n"
            "    \"\"\"函数说明。\n"
            "\n"
            "    说明:\n"
            "      - 第一项\n"
            "      - 第二项\n"
            "    \"\"\"\n"
            "    return max(a,\n"
            "               b)\n",
        )
        result = run_checker(str(self.root / "clean.py"))
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_prettier_two_space_ts_passes(self) -> None:
        """前端项目通过 .prettierrc 锁定 tabWidth=2 时不应误报 SPACE_INDENT。"""
        self.write(".prettierrc", "{\"tabWidth\": 2}\n")
        self.write(
            "app.ts",
            "export function ok(flag: boolean): number {\n"
            "  if (flag) {\n"
            "    return 1;\n"
            "  }\n"
            "  return 0;\n"
            "}\n",
        )
        result = run_checker(str(self.root / "app.ts"))
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_prettier_monorepo_and_default_tab_width_pass(self) -> None:
        """monorepo 子包 package.json 无 prettier 字段时应继续向上查找根 .prettierrc，且省略 tabWidth 默认为 2。"""
        self.write(".prettierrc", "{\"singleQuote\": true}\n")
        self.write("packages/web/package.json", "{\"name\": \"web\"}\n")
        self.write(
            "packages/web/src/index.ts",
            "export function ok(flag: boolean): number {\n"
            "  if (flag) {\n"
            "    return 1;\n"
            "  }\n"
            "  return 0;\n"
            "}\n",
        )
        result = run_checker(str(self.root / "packages/web/src/index.ts"))
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_editorconfig_root_stops_parent_lookup(self) -> None:
        """内层 .editorconfig 声明 root = true 且未设 indent_size 时，应截断外层 2 空格并回退默认 4 空格。"""
        self.write(".editorconfig", "[*]\nindent_size = 2\n")
        self.write("sub/.editorconfig", "root = true\n")
        self.write(
            "sub/app.py",
            "def f(ok):\n"
            "  if ok:\n"
            "    return 1\n"
            "  return 0\n",
        )
        result = run_checker(str(self.root / "sub/app.py"))
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("SPACE_INDENT", result.stdout)

    def test_cpp_and_csharp_preprocessor_directives_pass(self) -> None:
        """C++ 和 C# 的 #if / #else 预处理指令不应误报 NO_BRACE_CONTROL。"""
        self.write(
            "demo.cpp",
            "#if (DEBUG)\n"
            "int x = 1;\n"
            "#else\n"
            "int x = 2;\n"
            "#endif\n",
        )
        self.write(
            "Demo.cs",
            "#if (NET8_0)\n"
            "public class Demo {\n"
            "    public void Run(bool ok) {\n"
            "        if (ok) {\n"
            "            return;\n"
            "        }\n"
            "    }\n"
            "}\n"
            "#else\n"
            "public class Fallback {\n"
            "}\n"
            "#endif\n",
        )
        cpp_res = run_checker(str(self.root / "demo.cpp"))
        cs_res = run_checker(str(self.root / "Demo.cs"))
        self.assertEqual(cpp_res.returncode, 0, cpp_res.stdout)
        self.assertEqual(cs_res.returncode, 0, cs_res.stdout)

    def test_python_dict_continuation_and_escaped_newline(self) -> None:
        """Python 字典 {} 挂起续行与字符串 \\换行不应误报或造成行号偏移。"""
        self.write(
            "dict_ok.py",
            "def build() -> dict[str, int]:\n"
            "    text = \"hello \\\n"
            "  world\"\n"
            "    data = {\n"
            "      \"a\": 1,\n"
            "      \"b\": 2,\n"
            "    }\n"
            "    return data\n",
        )
        good = run_checker(str(self.root / "dict_ok.py"))
        self.assertEqual(good.returncode, 0, good.stdout)

        self.write(
            "dict_bad.py",
            "def build() -> int:\n"
            "    text = \"hello \\\n"
            "  world\"\n"
            "  bad = 1\n"
            "    return bad\n",
        )
        bad = run_checker(str(self.root / "dict_bad.py"))
        self.assertEqual(bad.returncode, 1, bad.stdout)
        self.assertIn(":4 [SPACE_INDENT]", bad.stdout)

    def test_java_text_block_edge_cases(self) -> None:
        """Java 行尾注释含三引号、同行闭合再开启文本块与转义三引号均应正确处理。"""
        self.write(
            "EdgeBlocks.java",
            "/**\n"
            " * 文本块边界测试。\n"
            " */\n"
            "public class EdgeBlocks {\n"
            "    String a = \"ok\"; // note uses \"\"\"\n"
            "    String b = \"\"\"\n"
            "        line1 \\\"\"\" still inside\n"
            "        public class FakeInsideEscaped {}\n"
            "        \"\"\" + \"\"\"\n"
            "        public class FakeInsideSecond {}\n"
            "        \"\"\";\n"
            "    public static class RealMissingDoc {\n"
            "    }\n"
            "}\n",
        )
        result = run_checker(str(self.root / "EdgeBlocks.java"))
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("RealMissingDoc", result.stdout)
        self.assertNotIn("FakeInsideEscaped", result.stdout)
        self.assertNotIn("FakeInsideSecond", result.stdout)

    def test_repo_under_build_parent_and_nested_src_build_package(self) -> None:
        """仓库位于外部 build/ 父目录下以及 src/main/.../build/ 源码包都不应被误跳过。"""
        repo = self.root / "build" / "my-repo"
        self.write(
            "build/my-repo/src/main/java/com/foo/build/Builder.java",
            "public class Builder {\n"
            "    public void run() {\n"
            "        if (true) return;\n"
            "    }\n"
            "}\n",
        )
        result = run_checker("--cwd", str(repo), "src")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("Builder.java", result.stdout)
        self.assertIn("JAVA_MISSING_JAVADOC", result.stdout)
        self.assertIn("NO_BRACE_CONTROL", result.stdout)


if __name__ == "__main__":
    unittest.main()
