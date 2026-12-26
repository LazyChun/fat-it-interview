/** 新卡片里的示例。用户改完后保存在 options.goPlay.source。 */
export const DEFAULT_GO_SOURCE = `package main

import "fmt"

func main() {
	cities := []string{"北京", "上海", "北京"}
	amounts := []int{120, 80, 40}
	totals := map[string]int{}
	for i, city := range cities {
		totals[city] += amounts[i]
	}
	fmt.Println(totals)
}
`;

export type GoPlayTheme = "dark" | "light";
export type GoPlayConsolePlacement = "bottom" | "right";

export interface GoPlayOptions {
  source: string;
  theme: GoPlayTheme;
  showConsole: boolean;
  consolePlacement: GoPlayConsolePlacement;
}

export const DEFAULT_GO_PLAY: GoPlayOptions = {
  source: DEFAULT_GO_SOURCE,
  theme: "dark",
  showConsole: true,
  consolePlacement: "bottom",
};

export function readGoPlay(config: unknown): GoPlayOptions {
  const raw =
    config && typeof config === "object"
      ? (config as { goPlay?: Partial<GoPlayOptions> }).goPlay
      : undefined;
  return {
    source: typeof raw?.source === "string" ? raw.source : DEFAULT_GO_SOURCE,
    theme: raw?.theme === "light" ? "light" : "dark",
    showConsole: raw?.showConsole !== false,
    consolePlacement: raw?.consolePlacement === "right" ? "right" : "bottom",
  };
}
