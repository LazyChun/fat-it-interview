"""
在本机 JDK 上编译并运行用户写下的 Java。

完整的类按原样编译。没有 class 时，把语句包进 Main.main。
只开放标准库，编译和运行都有超时，结束后删掉临时目录。
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple

RUN_TIMEOUT_SECONDS = 15
COMPILE_TIMEOUT_SECONDS = 20
MAX_SOURCE_CHARS = 200_000

CLASS_NAME_RE = re.compile(
    r"\bpublic\s+(?:final\s+|abstract\s+|strictfp\s+)*class\s+([A-Za-z_]\w*)"
)
ANY_TYPE_RE = re.compile(
    r"\b(?:class|interface|enum|record)\s+([A-Za-z_]\w*)"
)
PACKAGE_RE = re.compile(r"^\s*package\s+", re.M)
MAIN_RE = re.compile(r"\bpublic\s+static\s+void\s+main\s*\(")

WRAP_IMPORTS = """import java.io.*;
import java.math.*;
import java.util.*;
import java.util.stream.*;
"""


def _exe(name: str) -> str:
    return f"{name}.exe" if os.name == "nt" else name


def _tool_in(home: str, name: str) -> Optional[str]:
    path = os.path.join(home, "bin", _exe(name))
    return path if os.path.isfile(path) else None


def _search_roots() -> List[str]:
    roots: List[str] = []
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA") or ""
        program_files = [
            os.environ.get("ProgramFiles") or r"C:\Program Files",
            os.environ.get("ProgramFiles(x86)") or r"C:\Program Files (x86)",
        ]
        if local:
            roots.append(os.path.join(local, "Programs", "Java"))
        for base in program_files:
            roots.extend(
                [
                    os.path.join(base, "Java"),
                    os.path.join(base, "Eclipse Adoptium"),
                    os.path.join(base, "Microsoft"),
                    os.path.join(base, "Amazon Corretto"),
                    os.path.join(base, "Zulu"),
                    os.path.join(base, "BellSoft"),
                    os.path.join(base, "Android", "Android Studio", "jbr"),
                ]
            )
    else:
        roots.extend(
            [
                "/usr/lib/jvm",
                "/usr/local/lib/jvm",
                "/Library/Java/JavaVirtualMachines",
            ]
        )
    return [root for root in roots if root and os.path.isdir(root)]


def _walk_homes(root: str) -> List[str]:
    homes: List[str] = []
    if _tool_in(root, "javac"):
        homes.append(root)
    try:
        names = os.listdir(root)
    except OSError:
        return homes
    for name in names:
        child = os.path.join(root, name)
        if not os.path.isdir(child):
            continue
        if _tool_in(child, "javac"):
            homes.append(child)
            continue
        nested = os.path.join(child, "Contents", "Home")
        if os.path.isdir(nested) and _tool_in(nested, "javac"):
            homes.append(nested)
    homes.sort(reverse=True)
    return homes


def find_jdk() -> Tuple[Optional[str], Optional[str]]:
    """Return (javac, java) paths, or (None, None) when no JDK is found."""
    java_home = (os.environ.get("JAVA_HOME") or "").strip()
    homes: List[str] = []
    if java_home:
        homes.append(java_home)
    which_javac = shutil.which("javac")
    which_java = shutil.which("java")
    if which_javac and which_java:
        return which_javac, which_java
    for root in _search_roots():
        homes.extend(_walk_homes(root))
    seen = set()
    for home in homes:
        if home in seen:
            continue
        seen.add(home)
        javac = _tool_in(home, "javac")
        java = _tool_in(home, "java")
        if javac and java:
            return javac, java
    return None, None


def decode_output(data: Optional[bytes]) -> str:
    raw = data or b""
    for encoding in ("utf-8", "gbk", "mbcs"):
        try:
            return raw.decode(encoding)
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("utf-8", errors="replace")


def prepare_java_source(source: str) -> Tuple[str, str]:
    text = source or ""
    if not text.strip():
        raise ValueError("代码是空的")
    if len(text) > MAX_SOURCE_CHARS:
        raise ValueError("代码太长")
    if PACKAGE_RE.search(text):
        raise ValueError("请使用默认包，不要写 package")

    public = CLASS_NAME_RE.search(text)
    if public:
        return public.group(1), text

    typed = ANY_TYPE_RE.search(text)
    if typed:
        return typed.group(1), text

    imports: List[str] = []
    statements: List[str] = []
    for line in text.split("\n"):
        if line.strip().startswith("import "):
            imports.append(line.strip())
        else:
            statements.append(line)
    extra_imports = ("\n".join(imports) + "\n") if imports else ""
    body = "\n".join(("        " + line) if line.strip() else line for line in statements)
    wrapped = (
        WRAP_IMPORTS
        + extra_imports
        + "\npublic class Main {\n"
        + "    public static void main(String[] args) throws Exception {\n"
        + body
        + "\n    }\n}\n"
    )
    return "Main", wrapped


def _creation_flags() -> int:
    return 0x08000000 if sys.platform == "win32" else 0


def _run_cmd(cmd: List[str], timeout: float, cwd: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        timeout=timeout,
        creationflags=_creation_flags(),
    )


def _log_lines(text: str, level: str) -> List[Dict[str, str]]:
    lines: List[Dict[str, str]] = []
    for raw in (text or "").splitlines():
        lines.append({"level": level, "text": raw})
    return lines


def run_java(code: str) -> Dict[str, Any]:
    try:
        class_name, source = prepare_java_source(code)
    except ValueError as exc:
        return {"ok": False, "result": {}, "logs": [], "error": str(exc)}

    javac, java = find_jdk()
    if not javac or not java:
        return {
            "ok": False,
            "result": {},
            "logs": [],
            "error": "未找到 JDK。请安装 JDK，并确保 javac 可用。",
        }

    logs: List[Dict[str, str]] = []
    with tempfile.TemporaryDirectory(prefix="fat-java-play-") as work:
        source_path = os.path.join(work, f"{class_name}.java")
        with open(source_path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(source)
        try:
            compiled = _run_cmd(
                [javac, "-encoding", "UTF-8", "-d", work, source_path],
                COMPILE_TIMEOUT_SECONDS,
                work,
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

        if not MAIN_RE.search(source):
            return {
                "ok": False,
                "result": {},
                "logs": logs,
                "error": "没有找到 public static void main。请写上入口方法。",
            }

        try:
            ran = _run_cmd(
                [
                    java,
                    "-Dfile.encoding=UTF-8",
                    "-Dstdout.encoding=UTF-8",
                    "-Dstderr.encoding=UTF-8",
                    "-cp",
                    work,
                    class_name,
                ],
                RUN_TIMEOUT_SECONDS,
                work,
            )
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
