import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, ROOT)

from go_runner import find_go, prepare_go_source, run_go  # noqa: E402


class PrepareGoSourceTest(unittest.TestCase):
    def test_keeps_package_main(self):
        source = 'package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Println(1)\n}\n'
        self.assertEqual(prepare_go_source(source), source)

    def test_wraps_statements_in_main(self):
        prepared = prepare_go_source('fmt.Println("hi")\n')
        self.assertIn("package main", prepared)
        self.assertIn("func main()", prepared)
        self.assertIn('import "fmt"', prepared)
        self.assertIn('fmt.Println("hi")', prepared)

    def test_rejects_empty_and_other_packages(self):
        with self.assertRaises(ValueError):
            prepare_go_source("  \n")
        with self.assertRaises(ValueError):
            prepare_go_source("package demo\n\nfunc Hello() {}\n")


class RunGoTest(unittest.TestCase):
    def test_runs_the_default_sample_when_go_exists(self):
        if not find_go():
            self.skipTest("Go not found")
        result = run_go(
            """
            package main

            import "fmt"

            func main() {
                totals := map[string]int{"北京": 160, "上海": 80}
                fmt.Println(totals)
            }
            """
        )
        self.assertTrue(result["ok"], result.get("error"))
        texts = [line["text"] for line in result["logs"]]
        self.assertTrue(any("北京" in text and "上海" in text for text in texts), texts)

    def test_wraps_and_prints(self):
        if not find_go():
            self.skipTest("Go not found")
        result = run_go('fmt.Println("wrapped")\n')
        self.assertTrue(result["ok"], result.get("error"))
        texts = [line["text"] for line in result["logs"]]
        self.assertIn("wrapped", texts)


if __name__ == "__main__":
    unittest.main()
