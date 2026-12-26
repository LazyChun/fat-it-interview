/**
 * 把 Go 源码交给插件后端，由本机 Go 编译运行。
 */

import type { FatNotesPluginSDK } from "fat-notes-sdk";

export interface GoLogLine {
  level: "log" | "info" | "warn" | "error" | "system";
  text: string;
}

export interface GoRunResult {
  ok: boolean;
  hasResult: boolean;
  result: unknown;
  error: string;
  logs: GoLogLine[];
}

export interface GoRunHandle {
  promise: Promise<GoRunResult>;
  cancel: () => void;
}

export interface GoHostResult {
  ok?: boolean;
  result?: unknown;
  logs?: unknown;
  error?: string;
}

const LOG_LEVELS = new Set<GoLogLine["level"]>(["log", "info", "warn", "error", "system"]);
const INVOKE_TIMEOUT_SECONDS = 25;

function readLog(raw: unknown): GoLogLine | null {
  if (!raw || typeof raw !== "object") return null;
  const level = (raw as { level?: unknown }).level;
  const text = (raw as { text?: unknown }).text;
  return {
    level:
      typeof level === "string" && LOG_LEVELS.has(level as GoLogLine["level"])
        ? (level as GoLogLine["level"])
        : "log",
    text: String(text ?? ""),
  };
}

export function toGoRunResult(data: GoHostResult | null | undefined): GoRunResult {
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
    ? data.logs.map(readLog).filter((line): line is GoLogLine => line !== null)
    : [];
  return {
    ok: !!data.ok,
    hasResult: false,
    result: data.result ?? null,
    error: data.error || "",
    logs,
  };
}

export function runGo(sdk: FatNotesPluginSDK, code: string): GoRunHandle {
  let cancelled = false;
  const promise = sdk.backend
    .invoke<GoHostResult>("go.run", { code }, INVOKE_TIMEOUT_SECONDS)
    .then((data) => {
      if (cancelled) {
        return { ok: false, hasResult: false, result: null, error: "cancelled", logs: [] };
      }
      return toGoRunResult(data);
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
