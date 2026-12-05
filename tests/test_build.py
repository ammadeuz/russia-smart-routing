import ipaddress
import unittest

from build import domain_output, guard, ip_output, normalize, parse_source, subtract


class BuildTests(unittest.TestCase):
    def test_rule_types_are_not_interchangeable(self):
        rows = {
            ("domain", "example.com"): {"one", "two"},
            ("domain_suffix", "example.com"): {"one"},
            ("domain_suffix", "child.example.com"): {"two"},
            ("domain_keyword", "example"): {"one"},
        }
        output, masks, excluded = domain_output(rows, {"bank.example.com": ["direct"]}, set())
        self.assertEqual(set(output), set(rows) - {("domain_keyword", "example")})
        self.assertEqual(masks, ["bank.example.com"])
        self.assertIn("domain_keyword:example", excluded)
        self.assertEqual(normalize("domain_suffix", ".EXAMPLE.com."), ".example.com")

    def test_suffix_mask_respects_label_boundaries(self):
        rules = {("domain", "example.com"): {"source"},
                 ("domain_suffix", "notexample.com"): {"source"},
                 ("domain", "child.example.com"): {"source"}}
        kept, _, _ = domain_output(rules, {".example.com": ["direct"]}, set())
        self.assertEqual(set(kept), set(rules) - {("domain", "child.example.com")})

    def test_cidr_union_and_holes(self):
        rows = {("ip_cidr", "8.8.8.0/25"): {"a"}, ("ip_cidr", "8.8.8.128/25"): {"b"},
                ("ip_cidr", "2001:4860::/127"): {"b"}}
        masks = {ipaddress.ip_network("8.8.8.1/32")}
        kept, removed = ip_output(rows, masks)
        self.assertEqual(removed[("ip_cidr", "8.8.8.1/32")], {"8.8.8.0/25": ["a"]})
        actual = set().union(*(set(ipaddress.ip_network(v)) for _, v in kept))
        expected = set().union(*(set(ipaddress.ip_network(v)) for _, v in rows))
        self.assertEqual(expected - set(ipaddress.ip_network("8.8.8.1/32")), actual)
        merged, _ = ip_output(rows, set())
        self.assertEqual(merged[("ip_cidr", "8.8.8.0/24")], {
            "8.8.8.0/25": ["a"], "8.8.8.128/25": ["b"]})

    def test_subtraction_mask_spans_multiple_inputs(self):
        self.assertEqual(subtract([(0, 8), (16, 20), (24, 32)], [(7, 28)]), [(0, 6), (29, 32)])

    def test_bad_source_and_anomaly_fail_closed(self):
        for obj in ({"version": 3, "rules": []}, {"version": 3, "rules": [{"invert": True}]}):
            with self.assertRaises(ValueError):
                parse_source(obj)
        with self.assertRaises(ValueError):
            normalize("ip_cidr", "8.8.8.1/24")
        for value in (0, 69, 131):
            with self.assertRaises(ValueError):
                guard("sample", value, old=100)
        guard("sample", 70, old=100)
