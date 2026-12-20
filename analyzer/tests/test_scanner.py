"""Scanner guard tests for RepoDNA (ARA 429).

tree-sitter is stubbed with an empty-tree parser: these tests cover the
walk/skip rules, fingerprint, risk scoring inputs and report writing,
without executing any analyzed code.
"""
import sys
import tempfile
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class _Node:
    type = "module"
    children = []
    start_byte = 0
    end_byte = 0


class _Tree:
    root_node = _Node()


class _Parser:
    def parse(self, source):
        return _Tree()


stub = types.ModuleType("tree_sitter_language_pack")
stub.get_parser = lambda lang: _Parser()
sys.modules.setdefault("tree_sitter_language_pack", stub)

from repodna.scanner import (  # noqa: E402
    SKIP,
    _is_test,
    _module,
    analyze_repository,
    parse_file,
    write_report,
)


class TestScanner(unittest.TestCase):
    def make_repo(self, files):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for rel, body in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")
        return root

    def test_missing_repository_raises(self):
        with self.assertRaises(ValueError):
            analyze_repository("/caminho/que/nao/existe/repodna")

    def test_skips_dependencies_build_and_hidden_dirs(self):
        root = self.make_repo({
            "app/main.py": "x = 1\n",
            "node_modules/lib/index.js": "y = 2\n",
            "dist/bundle.js": "z = 3\n",
            ".hidden/secret.py": "w = 4\n",
            "README.md": "não é código\n",
        })
        report = analyze_repository(root)
        self.assertEqual([f["path"] for f in report["files"]], ["app/main.py"])
        self.assertIn("node_modules", SKIP)

    def test_fingerprint_is_stable_and_content_sensitive(self):
        root = self.make_repo({"a.py": "x = 1\n"})
        first = analyze_repository(root)["repository"]["fingerprint"]
        second = analyze_repository(root)["repository"]["fingerprint"]
        self.assertEqual(first, second)
        (root / "a.py").write_text("x = 2\n", encoding="utf-8")
        changed = analyze_repository(root)["repository"]["fingerprint"]
        self.assertNotEqual(first, changed)

    def test_todos_and_score_bounds(self):
        root = self.make_repo({"a.py": "# TODO: revisar\n# FIXME: depois\nx = 1\n"})
        report = analyze_repository(root)
        self.assertEqual(report["summary"]["todos"], 2)
        self.assertGreaterEqual(report["summary"]["architecture_score"], 0)
        self.assertLessEqual(report["summary"]["architecture_score"], 100)

    def test_parse_file_rejects_unknown_binary_and_huge(self):
        root = self.make_repo({"a.txt": "oi\n"})
        self.assertIsNone(parse_file(root / "a.txt", root))
        binary = root / "b.py"
        binary.write_bytes(b"x = 1\x00\n")
        self.assertIsNone(parse_file(binary, root))
        huge = root / "c.py"
        huge.write_bytes(b"#" * 1_500_001)
        self.assertIsNone(parse_file(huge, root))

    def test_is_test_and_module_helpers(self):
        self.assertTrue(_is_test("tests/test_app.py"))
        self.assertTrue(_is_test("src/app.test.ts"))
        self.assertFalse(_is_test("src/app.py"))
        self.assertEqual(_module("src/deep/file.py"), "src/deep")
        self.assertEqual(_module("main.py"), "main.py")

    def test_write_report_creates_parent_dirs(self):
        root = self.make_repo({"a.py": "x = 1\n"})
        target = write_report(analyze_repository(root), root / "out" / "r.json")
        self.assertTrue(target.is_file())
        self.assertIn('"schema_version": "1.0"', target.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
