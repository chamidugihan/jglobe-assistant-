import os
import re
import ast
from pathlib import Path
from typing import List, Dict, Any

SUPPORTED_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".php", ".sql", 
    ".html", ".css", ".java", ".cs", ".go", ".json"
}

IGNORED_DIRS = {
    ".git", ".venv", "venv", "node_modules", "__pycache__", 
    "dist", "build", ".idea", ".vscode", ".pytest_cache", 
    ".mypy_cache", "target", "bin", "obj"
}

class CodeScanner:
    """
    High-performance static codebase scanner.
    Traverses directories, reads code files, and applies fast AST/heuristic pre-checks.
    """
    def __init__(self, max_file_size_kb: int = 500):
        self.max_file_size = max_file_size_kb * 1024

    def scan_directory(self, target_path: str) -> Dict[str, Any]:
        """
        Scans all source files in the specified directory.
        Returns detailed summary and list of parsed files.
        """
        root = Path(target_path).resolve()
        if not root.exists():
            return {"error": f"Path '{target_path}' does not exist on this machine."}
        if not root.is_dir():
            return {"error": f"Path '{target_path}' is a file, not a directory."}

        files_scanned = []
        total_lines = 0
        static_alerts = []

        for dirpath, dirnames, filenames in os.walk(root):
            # Prune ignored directories in-place
            dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS and not d.startswith(".")]

            for filename in filenames:
                file_path = Path(dirpath) / filename
                suffix = file_path.suffix.lower()

                if suffix in SUPPORTED_EXTENSIONS and not filename.endswith(".bak"):
                    try:
                        size = file_path.stat().st_size
                        if size > self.max_file_size:
                            continue

                        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                            content = f.read()

                        rel_path = file_path.relative_to(root).as_posix()
                        line_count = len(content.splitlines())
                        total_lines += line_count

                        # Run static heuristics pre-check
                        heuristics = self._run_static_heuristics(rel_path, content, suffix)
                        static_alerts.extend(heuristics)

                        files_scanned.append({
                            "relative_path": rel_path,
                            "absolute_path": str(file_path),
                            "extension": suffix,
                            "line_count": line_count,
                            "size_bytes": size,
                            "content": content,
                            "static_alerts": heuristics
                        })
                    except Exception as e:
                        print(f"[Scanner] Could not read {file_path}: {e}")

        return {
            "root_path": str(root),
            "total_files": len(files_scanned),
            "total_lines": total_lines,
            "static_alerts_count": len(static_alerts),
            "static_alerts": static_alerts,
            "files": files_scanned
        }

    def _run_static_heuristics(self, rel_path: str, content: str, ext: str) -> List[Dict[str, Any]]:
        """Fast regex & AST heuristics for immediate vulnerability indicators."""
        alerts = []
        lines = content.splitlines()

        # Heuristic 1: Hardcoded Secrets (API keys, Tokens, Passwords)
        secret_patterns = [
            (r"(sk-[a-zA-Z0-9_\-]{20,})", "Hardcoded OpenAI / API Secret Token"),
            (r"(AKIA[0-9A-Z]{16})", "Hardcoded AWS Access Key"),
            (r"(password\s*=\s*['\"][^'\"]{3,}['\"])", "Hardcoded Plaintext Password Assignment"),
            (r"(jwt_secret\s*=\s*['\"][^'\"]+['\"])", "Hardcoded JWT Secret Key")
        ]
        for line_num, line in enumerate(lines, 1):
            for pat, desc in secret_patterns:
                if re.search(pat, line, re.IGNORECASE):
                    alerts.append({
                        "file": rel_path,
                        "line": line_num,
                        "severity": "CRITICAL",
                        "category": "Cryptographic Failure / Secret Exposure",
                        "snippet": line.strip()[:100],
                        "message": desc
                    })

        # Heuristic 2: SQL Injection indicators in Python / JS
        sql_patterns = [
            (r"execute\s*\(\s*f['\"].*?(SELECT|INSERT|UPDATE|DELETE|DROP).*?\{.*?\}", "SQL Injection: Dynamic f-string string interpolation in query execution"),
            (r"execute\s*\(\s*['\"].*?(SELECT|INSERT|UPDATE|DELETE).*?%.*?%", "SQL Injection: Unparameterized % formatting in SQL execution")
        ]
        for line_num, line in enumerate(lines, 1):
            for pat, desc in sql_patterns:
                if re.search(pat, line, re.IGNORECASE):
                    alerts.append({
                        "file": rel_path,
                        "line": line_num,
                        "severity": "CRITICAL",
                        "category": "Injection (SQLi)",
                        "snippet": line.strip()[:100],
                        "message": desc
                    })

        # Heuristic 3: Dangerous Executions (eval, exec, os.system, shell=True)
        danger_patterns = [
            (r"\beval\s*\(", "Dangerous function: eval() allows arbitrary code execution"),
            (r"\bexec\s*\(", "Dangerous function: exec() allows arbitrary code execution"),
            (r"os\.system\s*\(", "Insecure process execution: os.system() is vulnerable to command injection"),
            (r"subprocess\.(Popen|run|call)\s*\(.*?shell\s*=\s*True", "Command Injection Risk: subprocess called with shell=True")
        ]
        for line_num, line in enumerate(lines, 1):
            for pat, desc in danger_patterns:
                if re.search(pat, line):
                    alerts.append({
                        "file": rel_path,
                        "line": line_num,
                        "severity": "HIGH",
                        "category": "Remote Code Execution / Injection",
                        "snippet": line.strip()[:100],
                        "message": desc
                    })

        # Heuristic 4: Python AST Analysis (if Python file)
        if ext == ".py":
            try:
                tree = ast.parse(content)
                for node in ast.walk(tree):
                    # Check for bare except: clause (swallows all exceptions, causes silent bugs)
                    if isinstance(node, ast.ExceptHandler) and node.type is None:
                        alerts.append({
                            "file": rel_path,
                            "line": getattr(node, "lineno", 0),
                            "severity": "MEDIUM",
                            "category": "Crash Risk / Bad Practice",
                            "snippet": "except:",
                            "message": "Bare except clause catches all exceptions (including SystemExit & KeyboardInterrupt), masking critical bugs."
                        })
            except Exception:
                pass

        return alerts

# Global scanner instance
code_scanner = CodeScanner()
