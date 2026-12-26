/** 运行前的检查。完整源码交给本机 JDK，不在浏览器里改写。 */
const EMPTY_SOURCE = "代码是空的";

export function prepareJavaSource(source: string): string {
  if (!source.trim()) {
    throw new Error(EMPTY_SOURCE);
  }
  return source;
}
