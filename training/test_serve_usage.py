#!/usr/bin/env python3
"""Regression tests for the fast usage-token path in serve_local.py."""

import os
import pathlib
import sys
import types
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "training"))


class FakeLlama:
    calls = 0

    def tokenize(self, blob, add_bos=False, special=False):
        type(self).calls += 1
        return [1, 2, 3]


class UsageTokenTests(unittest.TestCase):
    def setUp(self):
        # serve_local imports optional runtime modules at import time; provide
        # tiny stubs so this unit test stays CPU-only and deterministic.
        self._old = os.environ.get("BLOCKUS_EXACT_USAGE_TOKENS")
        os.environ["BLOCKUS_EXACT_USAGE_TOKENS"] = "0"

    def tearDown(self):
        if self._old is None:
            os.environ.pop("BLOCKUS_EXACT_USAGE_TOKENS", None)
        else:
            os.environ["BLOCKUS_EXACT_USAGE_TOKENS"] = self._old

    def test_fast_estimate_does_not_tokenize(self):
        import serve_local

        serve_local.EXACT_USAGE_TOKENS = False
        serve_local.llm = FakeLlama()
        FakeLlama.calls = 0
        msgs = [{"role": "system", "content": "a" * 40}, {"role": "user", "content": "b" * 20}]
        self.assertEqual(serve_local._approx_input_tokens(msgs), 15)
        self.assertEqual(FakeLlama.calls, 0)

    def test_exact_mode_still_works(self):
        import serve_local

        serve_local.EXACT_USAGE_TOKENS = True
        serve_local.llm = FakeLlama()
        FakeLlama.calls = 0
        msgs = [{"role": "user", "content": "test"}]
        self.assertEqual(serve_local._approx_input_tokens(msgs), 3)
        self.assertEqual(FakeLlama.calls, 1)


if __name__ == "__main__":
    unittest.main()
