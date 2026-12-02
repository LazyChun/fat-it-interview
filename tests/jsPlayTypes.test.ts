import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import ts from "typescript";
import { describe, expect, it } from "vitest";
import { jsPlayCompilerOptions } from "../src/blocks/jsPlay/editorTypes";

const libDir = fileURLToPath(new URL("../node_modules/typescript/lib/", import.meta.url));

function readLib(fileName: string): string | undefined {
  const direct = path.join(libDir, fileName);
  if (fs.existsSync(direct) && fs.statSync(direct).isFile()) {
    return fs.readFileSync(direct, "utf8");
  }
  // Monaco 的 fileExists/readFile 会把 lib 选项里的 "esnext"、"dom"
  // 映射成 lib.esnext.d.ts、lib.dom.d.ts，文件名本身没有扩展名。
  const libized = path.join(libDir, `lib.${fileName}.d.ts`);
  if (fs.existsSync(libized) && fs.statSync(libized).isFile()) {
    return fs.readFileSync(libized, "utf8");
  }
  return undefined;
}

function completions(source: string, options: ts.CompilerOptions): string[] {
  const fileName = "file:///js-play/sample/board.js";
  const offset = source.length;
  const host: ts.LanguageServiceHost = {
    getCompilationSettings: () => options,
    getScriptFileNames: () => [fileName],
    getScriptVersion: () => "1",
    getScriptSnapshot: (name) => {
      const text = name === fileName ? source : readLib(name);
      return text === undefined ? undefined : ts.ScriptSnapshot.fromString(text);
    },
    getScriptKind: (name) => (name.endsWith(".ts") ? ts.ScriptKind.TS : ts.ScriptKind.JS),
    getCurrentDirectory: () => "",
    getDefaultLibFileName: () => "lib.esnext.full.d.ts",
    readFile: readLib,
    fileExists: (name) => readLib(name) !== undefined,
    useCaseSensitiveFileNames: () => true,
    directoryExists: () => true,
    getDirectories: () => [],
  };
  const service = ts.createLanguageService(host);
  const info = service.getCompletionsAtPosition(fileName, offset, {});
  return (info?.entries ?? []).map((entry) => entry.name);
}

describe("js play compiler options", () => {
  const options = jsPlayCompilerOptions(ts);

  it("keeps allowNonTsExtensions so Monaco can load the default libs", () => {
    expect(options.allowNonTsExtensions).toBe(true);
    expect(options.lib).toEqual(["esnext", "dom"]);
  });

  it("suggests the built-in timer APIs", () => {
    const names = completions("clear", options);
    expect(names).toEqual(
      expect.arrayContaining(["setTimeout", "setInterval", "clearTimeout", "clearInterval"]),
    );
  });
});
