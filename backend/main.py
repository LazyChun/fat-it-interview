"""
fat-it-interview 插件后端。

前端调用：
    await sdk.backend.invoke("java.run", { code }, 25)
    await sdk.backend.invoke("go.run", { code }, 25)
"""

from plugin_runtime import handler, run

from go_runner import run_go
from java_runner import run_java


@handler("java.run")
def java_run(params):
    payload = params if isinstance(params, dict) else {}
    return run_java(str(payload.get("code") or ""))


@handler("go.run")
def go_run(params):
    payload = params if isinstance(params, dict) else {}
    return run_go(str(payload.get("code") or ""))


if __name__ == "__main__":
    run()
