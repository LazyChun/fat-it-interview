/**
 * 把 lodash 的类型交给 Monaco，这样 import 和全局 _ 会有补全。
 */
import type { Monaco } from "@monaco-editor/react";
import { editorLibs } from "../reactPlay/generated/editorLibs";

let registered = false;

const LODASH_GLOBAL = `declare const _: _.LoDashStatic;\n`;

interface TsEnums {
  ScriptTarget: { ESNext: number };
  ModuleKind: { ESNext: number };
  ModuleResolutionKind: { NodeJs: number };
}

/**
 * Monaco 的 setCompilerOptions 会整份替换默认配置。
 * 必须留下 allowNonTsExtensions：指定 lib 后，Monaco 把 "esnext"、"dom"
 * 读成没有扩展名的脚本。少了这个开关，这些默认库不会进入语言服务，
 * setTimeout / setInterval / clearTimeout / clearInterval 就没有补全。
 */
export function jsPlayCompilerOptions(typescript: TsEnums) {
  return {
    target: typescript.ScriptTarget.ESNext,
    module: typescript.ModuleKind.ESNext,
    moduleResolution: typescript.ModuleResolutionKind.NodeJs,
    lib: ["esnext", "dom"],
    allowJs: true,
    checkJs: false,
    allowNonTsExtensions: true,
    allowSyntheticDefaultImports: true,
    esModuleInterop: true,
    noEmit: true,
  };
}

export function configureJsPlayMonaco(monacoNs: Monaco): void {
  const typescript = monacoNs.languages.typescript;
  if (!typescript?.javascriptDefaults) return;
  const defaults = typescript.javascriptDefaults;
  try {
    defaults.setCompilerOptions(jsPlayCompilerOptions(typescript));
    if (registered) return;
    registered = true;
    for (const lib of editorLibs) {
      if (!lib.path.includes("@types/lodash/")) continue;
      defaults.addExtraLib(lib.content, lib.path);
    }
    defaults.addExtraLib(LODASH_GLOBAL, "file:///js-play/lodash-global.d.ts");
  } catch (error) {
    registered = false;
    console.error(error);
  }
}
