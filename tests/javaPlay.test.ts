import { describe, expect, it } from "vitest";
import { DEFAULT_JAVA_SOURCE, readJavaPlay } from "../src/blocks/javaPlay/defaultSource";
import { prepareJavaSource } from "../src/blocks/javaPlay/prepare";
import { toJavaRunResult } from "../src/blocks/javaPlay/runSandbox";

describe("prepareJavaSource", () => {
  it("keeps Java source unchanged", () => {
    const source = "public class Main { public static void main(String[] args) {} }\n";
    expect(prepareJavaSource(source)).toBe(source);
  });

  it("rejects an empty file", () => {
    expect(() => prepareJavaSource("  \n")).toThrow(/空/);
  });
});

describe("toJavaRunResult", () => {
  it("keeps println logs from the backend", () => {
    const result = toJavaRunResult({
      ok: true,
      result: {},
      logs: [{ level: "log", text: "{北京=160, 上海=80}" }],
      error: "",
    });
    expect(result.ok).toBe(true);
    expect(result.logs).toEqual([{ level: "log", text: "{北京=160, 上海=80}" }]);
  });

  it("surfaces a backend error", () => {
    const result = toJavaRunResult({
      ok: false,
      result: {},
      logs: [],
      error: "timeout",
    });
    expect(result).toMatchObject({ ok: false, error: "timeout", hasResult: false });
  });

  it("reports a missing result", () => {
    expect(toJavaRunResult(undefined).error).toBe("运行失败");
  });
});

describe("readJavaPlay", () => {
  it("falls back to the sample and the code-card style defaults", () => {
    expect(readJavaPlay(undefined)).toMatchObject({
      source: DEFAULT_JAVA_SOURCE,
      theme: "dark",
      showConsole: true,
      consolePlacement: "bottom",
    });
    expect(DEFAULT_JAVA_SOURCE).toContain("System.out.println(totals)");
  });

  it("keeps a saved theme and console placement", () => {
    const play = readJavaPlay({
      javaPlay: {
        source: "System.out.println(1);\n",
        theme: "light",
        showConsole: false,
        consolePlacement: "right",
      },
    });
    expect(play).toMatchObject({
      source: "System.out.println(1);\n",
      theme: "light",
      showConsole: false,
      consolePlacement: "right",
    });
  });
});
