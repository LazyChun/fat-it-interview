"""
在本机 Go 上编译并运行用户写下的 Go。

完整的 package main 按原样编译。没有 package 时，把语句包进 func main。
只开放标准库，编译和运行都有超时，结束后删掉临时目录。
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional

RUN_TIMEOUT_SECONDS = 15
COMPILE_TIMEOUT_SECONDS = 20
MAX_SOURCE_CHARS = 200_000

PACKAGE_RE = re.compile(r"^\s*package\s+(\w+)", re.M)
MAIN_RE = re.compile(r"\bfunc\s+main\s*\(")


def _exe(name: str) -> str:
    return f"{name}.exe" if os.name == "nt" else name


def find_go() -> Optional[str]:
    which = shutil.which("go")
    if which:
        return which
    candidates: List[str] = []
    goroot = (os.environ.get("GOROOT") or "").strip()
    if goroot:
        candidates.append(os.path.join(goroot, "bin", _exe("go")))
    if os.name == "nt":
        program_files = [
            os.environ.get("ProgramFiles") or r"C:\Program Files",
            os.environ.get("ProgramFiles(x86)") or r"C:\Program Files (x86)",
        ]
        local = os.environ.get("LOCALAPPDATA") or ""
        for base in program_files:
            candidates.append(os.path.join(base, "Go", "bin", _exe("go")))
        candidates.append(os.path.join(r"C:\Go", "bin", _exe("go")))
        if local:
            candidates.append(os.path.join(local, "Programs", "Go", "bin", _exe("go")))
    else:
        candidates.extend(
            [
                "/usr/local/go/bin/go",
                "/usr/lib/go/bin/go",
                os.path.expanduser("~/go/bin/go"),
                os.path.expanduser("~/sdk/go/bin/go"),
            ]
        )
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return None


def decode_output(data: Optional[bytes]) -> str:
    raw = data or b""
    for encoding in ("utf-8", "gbk", "mbcs"):
        try:
            return raw.decode(encoding)
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("utf-8", errors="replace")


def _split_imports(text: str) -> tuple[List[str], List[str]]:
    imports: List[str] = []
    statements: List[str] = []
    lines = text.split("\n")
    index = 0
    while index < len(lines):
        stripped = lines[index].strip()
        if stripped.startswith("import ("):
            block = [lines[index]]
            index += 1
            while index < len(lines) and lines[index].strip() != ")":
                block.append(lines[index])
                index += 1
            if index < len(lines):
                block.append(lines[index])
                index += 1
            imports.append("\n".join(block))
            continue
        if stripped.startswith("import "):
            imports.append(stripped)
        else:
            statements.append(lines[index])
        index += 1
    return imports, statements


def prepare_go_source(source: str) -> str:
    text = source or ""
    if not text.strip():
        raise ValueError("代码是空的")
    if len(text) > MAX_SOURCE_CHARS:
        raise ValueError("代码太长")

    package = PACKAGE_RE.search(text)
    if package:
        if package.group(1) != "main":
            raise ValueError("请使用 package main")
        if not MAIN_RE.search(text):
            raise ValueError("没有找到 func main。请写上入口函数。")
        return text

    if MAIN_RE.search(text):
        return "package main\n\n" + text

    imports, statements = _split_imports(text)
    import_text = "\n".join(imports)
    body = "\n".join(statements)
    if "fmt." in body and '"fmt"' not in import_text and "`fmt`" not in import_text:
        import_text = ('import "fmt"\n' + import_text).rstrip()
    indented = "\n".join(("\t" + line) if line.strip() else line for line in statements)
    header = "package main\n"
    if import_text.strip():
        header += "\n" + import_text.rstrip() + "\n"
    return header + "\nfunc main() {\n" + indented + "\n}\n"


def _creation_flags() -> int:
    return 0x08000000 if sys.platform == "win32" else 0


def _run_cmd(
    cmd: List[str],
    timeout: float,
    cwd: str,
    env: Dict[str, str],
) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        timeout=timeout,
        creationflags=_creation_flags(),
        env=env,
    )


def _log_lines(text: str, level: str) -> List[Dict[str, str]]:
    return [{"level": level, "text": raw} for raw in (text or "").splitlines()]


def _go_env(go_bin: str) -> Dict[str, str]:
    env = dict(os.environ)
    env["GO111MODULE"] = "on"
    env["GOPROXY"] = "off"
    env["GOSUMDB"] = "off"
    env["GOTOOLCHAIN"] = "local"
    env["CGO_ENABLED"] = "0"
    if not (env.get("GOROOT") or "").strip():
        root = os.path.dirname(os.path.dirname(go_bin))
        if os.path.isdir(os.path.join(root, "src")):
            env["GOROOT"] = root
    return env


def run_go(code: str) -> Dict[str, Any]:
    try:
        source = prepare_go_source(code)
    except ValueError as exc:
        return {"ok": False, "result": {}, "logs": [], "error": str(exc)}

    go_bin = find_go()
    if not go_bin:
        return {
            "ok": False,
            "result": {},
            "logs": [],
            "error": "未找到 Go。请安装 Go，并确保 go 可用。",
        }

    logs: List[Dict[str, str]] = []
    binary_name = "play.exe" if os.name == "nt" else "play"
    env = _go_env(go_bin)
    with tempfile.TemporaryDirectory(prefix="fat-go-play-") as work:
        with open(os.path.join(work, "main.go"), "w", encoding="utf-8", newline="\n") as handle:
            handle.write(source)
        with open(os.path.join(work, "go.mod"), "w", encoding="utf-8", newline="\n") as handle:
            handle.write("module play\n\ngo 1.21\n")
        binary = os.path.join(work, binary_name)
        try:
            compiled = _run_cmd(
                [go_bin, "build", "-o", binary, "."],
                COMPILE_TIMEOUT_SECONDS,
                work,
                env,
            )
        except subprocess.TimeoutExpired:
            return {"ok": False, "result": {}, "logs": [], "error": "timeout"}
        except OSError as exc:
            return {"ok": False, "result": {}, "logs": [], "error": str(exc)}

        compile_err = decode_output(compiled.stderr).strip()
        compile_out = decode_output(compiled.stdout).strip()
        if compiled.returncode != 0:
            detail = compile_err or compile_out or "编译失败"
            return {"ok": False, "result": {}, "logs": [], "error": detail}
        if compile_err:
            logs.extend(_log_lines(compile_err, "warn"))
        if compile_out:
            logs.extend(_log_lines(compile_out, "log"))

        try:
            ran = _run_cmd([binary], RUN_TIMEOUT_SECONDS, work, env)
        except subprocess.TimeoutExpired:
            return {"ok": False, "result": {}, "logs": logs, "error": "timeout"}
        except OSError as exc:
            return {"ok": False, "result": {}, "logs": logs, "error": str(exc)}

        stdout = decode_output(ran.stdout)
        stderr = decode_output(ran.stderr)
        logs.extend(_log_lines(stdout, "log"))
        if ran.returncode != 0:
            detail = stderr.strip() or f"进程退出码 {ran.returncode}"
            if stderr.strip():
                logs.extend(_log_lines(stderr, "error"))
            return {"ok": False, "result": {}, "logs": logs, "error": detail}
        if stderr.strip():
            logs.extend(_log_lines(stderr, "warn"))
        return {"ok": True, "result": {}, "logs": logs, "error": ""}
