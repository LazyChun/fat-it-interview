import { describe, expect, it } from "vitest";
import { DEFAULT_GO_SOURCE, readGoPlay } from "../src/blocks/goPlay/defaultSource";
import { prepareGoSource } from "../src/blocks/goPlay/prepare";
import { toGoRunResult } from "../src/blocks/goPlay/runSandbox";

describe("prepareGoSource", () => {
  it("keeps Go source unchanged", () => {
    const source = "package main\n\nfunc main() {}\n";
    expect(prepareGoSource(source)).toBe(source);
  });

  it("rejects an empty file", () => {
    expect(() => prepareGoSource("  \n")).toThrow(/空/);
  });
});

describe("toGoRunResult", () => {
  it("keeps println logs from the backend", () => {
    const result = toGoRunResult({
      ok: true,
      result: {},
      logs: [{ level: "log", text: "map[上海:80 北京:160]" }],
      error: "",
    });
    expect(result.ok).toBe(true);
    expect(result.logs).toEqual([{ level: "log", text: "map[上海:80 北京:160]" }]);
  });

  it("surfaces a backend error", () => {
    const result = toGoRunResult({
      ok: false,
      result: {},
      logs: [],
      error: "timeout",
    });
    expect(result).toMatchObject({ ok: false, error: "timeout", hasResult: false });
  });

  it("reports a missing result", () => {
    expect(toGoRunResult(undefined).error).toBe("运行失败");
  });
});

describe("readGoPlay", () => {
  it("falls back to the sample and the code-card style defaults", () => {
    expect(readGoPlay(undefined)).toMatchObject({
      source: DEFAULT_GO_SOURCE,
      theme: "dark",
      showConsole: true,
      consolePlacement: "bottom",
    });
    expect(DEFAULT_GO_SOURCE).toContain("fmt.Println(totals)");
  });

  it("keeps a saved theme and console placement", () => {
    const play = readGoPlay({
      goPlay: {
        source: 'fmt.Println(1)\n',
        theme: "light",
        showConsole: false,
        consolePlacement: "right",
      },
    });
    expect(play).toMatchObject({
      source: 'fmt.Println(1)\n',
      theme: "light",
      showConsole: false,
      consolePlacement: "right",
    });
  });
});
