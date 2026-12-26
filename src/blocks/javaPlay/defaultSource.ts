/** 新卡片里的示例。用户改完后保存在 options.javaPlay.source。 */
export const DEFAULT_JAVA_SOURCE = `import java.util.LinkedHashMap;
import java.util.Map;

public class Main {
    public static void main(String[] args) {
        String[] cities = {"北京", "上海", "北京"};
        int[] amounts = {120, 80, 40};
        Map<String, Integer> totals = new LinkedHashMap<>();
        for (int i = 0; i < cities.length; i++) {
            totals.put(cities[i], totals.getOrDefault(cities[i], 0) + amounts[i]);
        }
        System.out.println(totals);
    }
}
`;

export type JavaPlayTheme = "dark" | "light";
export type JavaPlayConsolePlacement = "bottom" | "right";

export interface JavaPlayOptions {
  source: string;
  theme: JavaPlayTheme;
  showConsole: boolean;
  consolePlacement: JavaPlayConsolePlacement;
}

export const DEFAULT_JAVA_PLAY: JavaPlayOptions = {
  source: DEFAULT_JAVA_SOURCE,
  theme: "dark",
  showConsole: true,
  consolePlacement: "bottom",
};

export function readJavaPlay(config: unknown): JavaPlayOptions {
  const raw =
    config && typeof config === "object"
      ? (config as { javaPlay?: Partial<JavaPlayOptions> }).javaPlay
      : undefined;
  return {
    source: typeof raw?.source === "string" ? raw.source : DEFAULT_JAVA_SOURCE,
    theme: raw?.theme === "light" ? "light" : "dark",
    showConsole: raw?.showConsole !== false,
    consolePlacement: raw?.consolePlacement === "right" ? "right" : "bottom",
  };
}
