"""Focused tests for rewriting the versioned frontend asset URLs."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from fingerprint_site import expected_html


BASE = """<html lang="en"><link href="./styles.css">
<script src='./app.js?v=1111'></script>
<script src="./vendor/echarts.min.js"></script>"""


class FingerprintSiteTests(unittest.TestCase):
    def test_only_rewrites_exact_asset_attribute_values(self):
        html = BASE + '<a href="./app.js.map">map</a><p>See ./app.js</p>'
        patched = expected_html(html, "a1b2")
        self.assertIn('<link href="./styles.css?v=a1b2">', patched)
        self.assertIn("<script src='./app.js?v=a1b2'>", patched)
        self.assertIn('<a href="./app.js.map">map</a><p>See ./app.js</p>', patched)
        self.assertEqual(expected_html(patched, "a1b2"), patched)

    def test_rejects_duplicate_html_root(self):
        with self.assertRaisesRegex(ValueError, "Expected one HTML root"):
            expected_html(BASE + '<html lang="en">', "a1b2")

    def test_commented_assets_do_not_satisfy_live_reference_contract(self):
        with self.assertRaisesRegex(ValueError, "Expected one reference"):
            expected_html(BASE.replace("<script src='./app.js?v=1111'></script>",
                                      "<!-- <script src='./app.js?v=1111'></script> -->"), "a1b2")
        comment = '<!-- <link href="./styles.css"><html lang="en"> -->'
        result = expected_html(BASE + comment, "a1b2")
        self.assertTrue(result.endswith(comment))
        self.assertIn('<link href="./styles.css?v=a1b2">', result)
