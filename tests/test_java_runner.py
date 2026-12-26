import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, ROOT)

from java_runner import find_jdk, prepare_java_source, run_java  # noqa: E402


class PrepareJavaSourceTest(unittest.TestCase):
    def test_keeps_a_public_class(self):
        source = "public class Demo {\n    public static void main(String[] args) {}\n}\n"
        name, prepared = prepare_java_source(source)
        self.assertEqual(name, "Demo")
        self.assertEqual(prepared, source)

    def test_wraps_statements_in_main(self):
        name, prepared = prepare_java_source('System.out.println("hi");\n')
        self.assertEqual(name, "Main")
        self.assertIn("public static void main", prepared)
        self.assertIn('System.out.println("hi");', prepared)

    def test_hoists_imports_when_wrapping(self):
        name, prepared = prepare_java_source(
            "import java.util.ArrayList;\nSystem.out.println(new ArrayList<String>());\n"
        )
        self.assertEqual(name, "Main")
        self.assertTrue(prepared.index("import java.util.ArrayList;") < prepared.index("class Main"))

    def test_rejects_empty_and_package(self):
        with self.assertRaises(ValueError):
            prepare_java_source("  \n")
        with self.assertRaises(ValueError):
            prepare_java_source("package demo;\npublic class Main {}\n")


class RunJavaTest(unittest.TestCase):
    def test_runs_the_default_sample_when_jdk_exists(self):
        javac, java = find_jdk()
        if not javac or not java:
            self.skipTest("JDK not found")
        result = run_java(
            """
            import java.util.LinkedHashMap;
            import java.util.Map;
            public class Main {
                public static void main(String[] args) {
                    Map<String, Integer> totals = new LinkedHashMap<>();
                    totals.put("北京", 160);
                    totals.put("上海", 80);
                    System.out.println(totals);
                }
            }
            """
        )
        self.assertTrue(result["ok"], result.get("error"))
        texts = [line["text"] for line in result["logs"]]
        self.assertTrue(any("北京" in text and "上海" in text for text in texts), texts)

    def test_wraps_and_prints(self):
        javac, java = find_jdk()
        if not javac or not java:
            self.skipTest("JDK not found")
        result = run_java('System.out.println("wrapped");\n')
        self.assertTrue(result["ok"], result.get("error"))
        texts = [line["text"] for line in result["logs"]]
        self.assertIn("wrapped", texts)


if __name__ == "__main__":
    unittest.main()
