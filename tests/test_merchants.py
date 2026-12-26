from __future__ import annotations

import unittest

from subwatch.merchants import normalize_merchant


class MerchantTests(unittest.TestCase):
    def test_processors_punctuation_and_trailing_references(self) -> None:
        self.assertEqual(normalize_merchant("PAYPAL *EXAMPLE 12345678"), "EXAMPLE")
        self.assertEqual(normalize_merchant("Example-Plan recurring"), "EXAMPLE PLAN")
        self.assertEqual(normalize_merchant("Example_Plan"), "EXAMPLE PLAN")

    def test_nfkc_and_fallback(self) -> None:
        self.assertEqual(normalize_merchant("ＮＥＴＦＬＩＸ"), "NETFLIX")
        self.assertEqual(normalize_merchant("***"), "UNKNOWN")

    def test_short_numeric_service_names_are_preserved(self) -> None:
        self.assertEqual(normalize_merchant("STUDIO 37"), "STUDIO 37")


if __name__ == "__main__":
    unittest.main()
