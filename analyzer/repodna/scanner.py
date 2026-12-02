from __future__ import annotations

import hashlib
import json
import os
import re
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from tree_sitter_language_pack import get_parser

SKIP = {".git", "node_modules", ".next", "dist", "build", "coverage", ".venv", "venv", "vendor", "__pycache__", ".idea"}
LANGUAGES = {".py": "python", ".js": "javascript", ".jsx": "javascript", ".ts": "typescript", ".tsx": "tsx", ".java": "java", ".go": "go", ".rs": "rust", ".rb": "ruby", ".c": "c", ".h": "c", ".cpp": "cpp", ".cs": "c_sharp", ".php": "php", ".swift": "swift", ".kt": "kotlin"}
IMPORT_TYPES = {"python": {"import_statement", "import_from_statement"}, "javascript": {"import_statement", "call_expression"}, "typescript": {"import_statement", "call_expression"}, "tsx": {"import_statement", "call_expression"}, "java": {"import_declaration"}, "go": {"import_declaration"}, "rust": {"use_declaration"}, "ruby": {"call"}}
FUNC_TYPES = {"function_definition", "function_declaration", "method_definition", "function_item", "method_declaration", "arrow_function", "class_definition", "class_declaration", "struct_item", "interface_declaration"}
IGNORE_DIRS = {"test", "tests", "spec", "specs", "__tests__"}

@dataclass
class FileRecord:
    path: str
    language: str
    lines: int
    bytes: int
    sha256: str
    imports: list[str]
    symbols: list[str]
    todos: int
    complexity: int

def _node_text(node, source: bytes) -> str:
    return source[node.start_byte:node.end_byte].decode("utf-8", "replace")

def _walk(node):
    yield node
    for child in node.children:
        yield from _walk(child)

def _symbol_name(node, source: bytes) -> str | None:
    for child in node.children:
        if child.type in {"identifier", "name", "type_identifier", "constant"}:
            return _node_text(child, source)[:120]
    return None

def parse_file(path: Path, root: Path) -> FileRecord | None:
    lang = LANGUAGES.get(path.suffix.lower())
    if not lang:
        return None
    try:
        source = path.read_bytes()
        if len(source) > 1_500_000 or b"\x00" in source:
            return None
        tree = get_parser(lang).parse(source)
    except Exception:
        return None
    imports: set[str] = set()
    symbols: list[str] = []
    complexity = 1
    import_nodes = IMPORT_TYPES.get(lang, set())
    for node in _walk(tree.root_node):
        if node.type in import_nodes:
            text = _node_text(node, source)
            if lang in {"javascript", "typescript", "tsx"}:
                match = re.search(r"(?:from\s*|import\s*\()\s*['\"]([^'\"]+)", text)
                if match: imports.add(match.group(1))
            elif lang == "python":
                match = re.search(r"(?:from\s+([\w.]+)|import\s+([\w.]+))", text)
                if match: imports.add(match.group(1) or match.group(2))
            else:
                imports.add(re.sub(r"^\s*(?:import|use)\s+|;|\s+as\s+.*$", "", text).strip().strip('"'))
        if node.type in FUNC_TYPES:
            name = _symbol_name(node, source)
            if name: symbols.append(name)
        if node.type in {"if_statement", "for_statement", "while_statement", "case_statement", "catch_clause", "conditional_expression", "elif_clause"}:
            complexity += 1
    text = source.decode("utf-8", "replace")
    todos = len(re.findall(r"\b(?:TODO|FIXME|XXX|HACK)\b", text, re.I))
    return FileRecord(path.relative_to(root).as_posix(), lang, max(1, len(source.splitlines())), len(source), hashlib.sha256(source).hexdigest(), sorted(imports), symbols, todos, complexity)

def _is_test(path: str) -> bool:
    parts = Path(path).parts
    return any(part.lower() in IGNORE_DIRS for part in parts) or bool(re.search(r"(^|[._-])(test|spec)([._-]|$)", Path(path).name, re.I))

def _module(path: str) -> str:
    parts = Path(path).parts
    return "/".join(parts[:2]) if len(parts) > 1 else parts[0]

def analyze_repository(repo: str | Path, history: bool = False) -> dict[str, Any]:
    root = Path(repo).expanduser().resolve()
    if not root.is_dir(): raise ValueError(f"Repository directory not found: {root}")
    records = []
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP and not d.startswith(".")]
        for filename in files:
            item = parse_file(Path(current) / filename, root)
            if item: records.append(item)
    records.sort(key=lambda r: r.path)
    lang_count, module_data = Counter(), defaultdict(lambda: {"files": 0, "lines": 0, "todos": 0, "complexity": 0, "symbols": 0, "tests": 0})
    edges = Counter(); import_count = Counter()
    known_modules = {_module(rec.path) for rec in records}
    for rec in records:
        lang_count[rec.language] += 1
        mod = _module(rec.path); d = module_data[mod]
        d["files"] += 1; d["lines"] += rec.lines; d["todos"] += rec.todos; d["complexity"] += rec.complexity; d["symbols"] += len(rec.symbols); d["tests"] += int(_is_test(rec.path))
        for imp in rec.imports:
            import_count[imp] += 1
            target = None
            if imp.startswith((".", "@/", "~/")):
                normalized = imp.lstrip("./@~")
                for candidate in known_modules:
                    if candidate == normalized or candidate.startswith(normalized.rstrip("/") + "/") or normalized.split("/")[0] in candidate:
                        target = candidate; break
            if target and target != mod: edges[(mod, target)] += 1
    # Mark old, low-activity areas as review candidates; age is only available when git history is requested.
    modules = []
    for name, d in module_data.items():
        risk = min(100, d["todos"] * 8 + max(0, d["complexity"] - d["files"] * 5) * 2 + (18 if d["tests"] == 0 and d["files"] >= 3 else 0))
        d["risk"] = risk
        d["status"] = "review" if risk >= 45 else "healthy" if risk < 20 else "watch"
        modules.append({"name": name, **d})
    modules.sort(key=lambda m: (-m["risk"], m["name"]))
    total_lines = sum(r.lines for r in records); total_todos = sum(r.todos for r in records)
    score = max(0, min(100, 100 - total_todos * 2 - sum(m["risk"] for m in modules) // max(1, len(modules)) // 2))
    output: dict[str, Any] = {"schema_version": "1.0", "generated_at": datetime.now(timezone.utc).isoformat(), "repository": {"name": root.name, "path": str(root), "fingerprint": hashlib.sha256("".join(r.sha256 for r in records).encode()).hexdigest()[:16]}, "summary": {"files": len(records), "lines": total_lines, "modules": len(modules), "languages": len(lang_count), "todos": total_todos, "architecture_score": score, "dependencies": sum(import_count.values())}, "languages": [{"name": k, "files": v} for k,v in lang_count.most_common()], "modules": modules, "edges": [{"source": a, "target": b, "weight": w} for (a,b),w in edges.most_common()], "dependencies": [{"name": k, "references": v} for k,v in import_count.most_common(30)], "files": [asdict(r) for r in records]}
    if history:
        try:
            import subprocess
            commits = subprocess.check_output(["git", "-C", str(root), "log", "--format=%H|%cs|%s", "-n", "12"], text=True, stderr=subprocess.DEVNULL).splitlines()
            output["history"] = [{"hash": c.split("|",2)[0][:8], "date": c.split("|",2)[1], "message": c.split("|",2)[2]} for c in commits if c.count("|") >= 2]
        except Exception: output["history"] = []
    return output

def write_report(report: dict[str, Any], output: str | Path) -> Path:
    target = Path(output); target.parent.mkdir(parents=True, exist_ok=True); target.write_text(json.dumps(report, indent=2), encoding="utf-8"); return target
