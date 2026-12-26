/**
 * 把 Java 源码交给插件后端，由本机 JDK 编译运行。
 */

import type { FatNotesPluginSDK } from "fat-notes-sdk";

export interface JavaLogLine {
  level: "log" | "info" | "warn" | "error" | "system";
  text: string;
}

export interface JavaRunResult {
  ok: boolean;
  hasResult: boolean;
  result: unknown;
  error: string;
  logs: JavaLogLine[];
}

export interface JavaRunHandle {
  promise: Promise<JavaRunResult>;
  cancel: () => void;
}

export interface JavaHostResult {
  ok?: boolean;
  result?: unknown;
  logs?: unknown;
  error?: string;
}

const LOG_LEVELS = new Set<JavaLogLine["level"]>(["log", "info", "warn", "error", "system"]);
const INVOKE_TIMEOUT_SECONDS = 25;

function readLog(raw: unknown): JavaLogLine | null {
  if (!raw || typeof raw !== "object") return null;
  const level = (raw as { level?: unknown }).level;
  const text = (raw as { text?: unknown }).text;
  return {
    level:
      typeof level === "string" && LOG_LEVELS.has(level as JavaLogLine["level"])
        ? (level as JavaLogLine["level"])
        : "log",
    text: String(text ?? ""),
  };
}

export function toJavaRunResult(data: JavaHostResult | null | undefined): JavaRunResult {
  if (!data) {
    return {
      ok: false,
      hasResult: false,
      result: null,
      error: "运行失败",
      logs: [],
    };
  }
  const logs = Array.isArray(data.logs)
    ? data.logs.map(readLog).filter((line): line is JavaLogLine => line !== null)
    : [];
  return {
    ok: !!data.ok,
    hasResult: false,
    result: data.result ?? null,
    error: data.error || "",
    logs,
  };
}

export function runJava(sdk: FatNotesPluginSDK, code: string): JavaRunHandle {
  let cancelled = false;
  const promise = sdk.backend
    .invoke<JavaHostResult>("java.run", { code }, INVOKE_TIMEOUT_SECONDS)
    .then((data) => {
      if (cancelled) {
        return { ok: false, hasResult: false, result: null, error: "cancelled", logs: [] };
      }
      return toJavaRunResult(data);
    })
    .catch((error: unknown) => {
      if (cancelled) {
        return { ok: false, hasResult: false, result: null, error: "cancelled", logs: [] };
      }
      const message = error instanceof Error ? error.message : String(error);
      return { ok: false, hasResult: false, result: null, error: message || "运行失败", logs: [] };
    });
  return {
    promise,
    cancel: () => {
      cancelled = true;
    },
  };
}
