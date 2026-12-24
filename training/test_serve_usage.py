#!/usr/bin/env python3
"""Regression tests for the fast usage-token path in serve_local.py."""

import ast
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SERVE_LOCAL = ROOT / "training" / "serve_local.py"


def load_usage_function():
    source = SERVE_LOCAL.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(SERVE_LOCAL))
    nodes = [
        node for node in tree.body
        if isinstance(node, (ast.Assign, ast.FunctionDef))
        and (
            (isinstance(node, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == "EXACT_USAGE_TOKENS" for t in node.targets))
            or (isinstance(node, ast.FunctionDef) and node.name == "_approx_input_tokens")
        )
    ]
    namespace = {"os": __import__("os")}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(SERVE_LOCAL), "exec"), namespace)
    return namespace["_approx_input_tokens"], namespace


class FakeLlama:
    calls = 0

    def tokenize(self, blob, add_bos=False, special=False):
        type(self).calls += 1
        return [1, 2, 3]


class UsageTokenTests(unittest.TestCase):
    def test_fast_estimate_does_not_tokenize(self):
        function, namespace = load_usage_function()
        namespace["EXACT_USAGE_TOKENS"] = False
        fake = FakeLlama()
        namespace["llm"] = fake
        FakeLlama.calls = 0
        msgs = [
            {"role": "system", "content": "a" * 40},
            {"role": "user", "content": "b" * 20},
        ]
        self.assertEqual(function(msgs), 15)
        self.assertEqual(FakeLlama.calls, 0)

    def test_exact_mode_still_works(self):
        function, namespace = load_usage_function()
        namespace["EXACT_USAGE_TOKENS"] = True
        fake = FakeLlama()
        namespace["llm"] = fake
        FakeLlama.calls = 0
        msgs = [{"role": "user", "content": "test"}]
        self.assertEqual(function(msgs), 3)
        self.assertEqual(FakeLlama.calls, 1)


if __name__ == "__main__":
    unittest.main()
