"""Tests for src/pii.py (BONUS PII mask, issue #22). ~50 synthetic strings, en + de formats.
Run: python3 -m unittest tests.test_pii -v
"""
import os
import unittest
from unittest import mock

from src import pii

# (text, [raw PII values that must not survive], expected tokens in order of appearance)
CASES = [
    # --- email
    ("Contact me at john.doe@example.com please", ["john.doe@example.com"], ["[EMAIL]"]),
    ("Mail: anna-lena.mueller+support@firma.co.uk", ["anna-lena.mueller+support@firma.co.uk"], ["[EMAIL]"]),
    ("cc it-team@sub.domain.de and boss@corp.com", ["it-team@sub.domain.de", "boss@corp.com"], ["[EMAIL]", "[EMAIL]"]),
    ("Schreiben Sie an max_mustermann@web.de.", ["max_mustermann@web.de"], ["[EMAIL]"]),
    ("USER@EXAMPLE.ORG reported it", ["USER@EXAMPLE.ORG"], ["[EMAIL]"]),
    # --- IPv4
    ("Server 192.168.1.10 is down", ["192.168.1.10"], ["[IP]"]),
    ("from 10.0.0.1 to 172.16.254.3", ["10.0.0.1", "172.16.254.3"], ["[IP]", "[IP]"]),
    ("Gateway: 8.8.8.8.", ["8.8.8.8"], ["[IP]"]),
    ("IP-Adresse 255.255.255.0 als Maske", ["255.255.255.0"], ["[IP]"]),
    ("ping 127.0.0.1:8080 fails", ["127.0.0.1"], ["[IP]"]),
    # --- phone, international / German
    ("Call me at +49 170 1234567 asap", ["+49 170 1234567", "1234567"], ["[PHONE]"]),
    ("Tel. +49 (0)30 1234567", ["1234567", "+49"], ["[PHONE]"]),
    ("Telefon: 0049 89 12345678", ["12345678", "0049"], ["[PHONE]"]),
    ("Rufen Sie mich unter 0170 1234567 an.", ["0170 1234567"], ["[PHONE]"]),
    ("Festnetz 030/1234567", ["030/1234567"], ["[PHONE]"]),
    ("Büro: 089-12345678", ["089-12345678"], ["[PHONE]"]),
    ("mobil 0151 234 567 89", ["0151 234 567 89", "234 567"], ["[PHONE]"]),
    ("+44 20 7946 0958 is our London office", ["7946 0958"], ["[PHONE]"]),
    ("+41 44 668 18 00", ["668 18 00"], ["[PHONE]"]),
    ("+4915112345678", ["4915112345678"], ["[PHONE]"]),
    # --- phone, US
    ("Phone (555) 123-4567", ["123-4567", "(555)"], ["[PHONE]"]),
    ("call 555-123-4567 today", ["555-123-4567"], ["[PHONE]"]),
    ("or 555.123.4567", ["555.123.4567"], ["[PHONE]"]),
    ("+1 (555) 123-4567 ext", ["123-4567"], ["[PHONE]"]),
    ("Vorwahl (030) 1234567", ["1234567"], ["[PHONE]"]),
    # --- account numbers
    ("IBAN DE89370400440532013000", ["DE89370400440532013000"], ["[ACCT]"]),
    ("IBAN: DE89 3704 0044 0532 0130 00 bitte", ["DE89 3704", "0532 0130"], ["[ACCT]"]),
    ("GB82 WEST 1234 5698 7654 32", ["GB82", "5698 7654"], ["[ACCT]"]),
    ("Card 4111 1111 1111 1111 was charged", ["4111 1111 1111 1111", "1111"], ["[ACCT]"]),
    ("Karte 5500-0000-0000-0004", ["5500-0000-0000-0004"], ["[ACCT]"]),
    ("Kundennummer: 123456", ["123456"], ["[ACCT]"]),
    ("customer number 7788991", ["7788991"], ["[ACCT]"]),
    ("account no. 98765432", ["98765432"], ["[ACCT]"]),
    ("Kontonummer 0532013000", ["0532013000"], ["[ACCT]"]),
    ("Vertragsnummer 55443322", ["55443322"], ["[ACCT]"]),
    ("reference 12345678901 on the invoice", ["12345678901"], ["[ACCT]"]),
    # --- mixed
    ("Hi, I'm at jane@acme.io / +49 170 7654321, server 10.1.2.3, IBAN DE89370400440532013000",
     ["jane@acme.io", "7654321", "10.1.2.3", "DE89370400440532013000"],
     ["[EMAIL]", "[PHONE]", "[IP]", "[ACCT]"]),
    ("Bitte an a.b@c.de oder 0170 1234567, Kundennr 445566",
     ["a.b@c.de", "0170 1234567", "445566"], ["[EMAIL]", "[PHONE]", "[ACCT]"]),
]

# Must come out unchanged: ticket ids, dates, times, versions, short numbers, prices.
UNCHANGED = [
    "See TKT-03412 and TKT-00001 for details.",
    "Since 2026-11-21 the sync fails.",
    "Seit dem 21.11.2026 um 10:30 Uhr.",
    "Release 2.4.1 broke it, 10.2.3 was fine.",
    "Error 403 on 3 of 12 machines.",
    "It costs 49.99 EUR per month and 20% more for 5 users.",
    "Windows 11, build 22631, Python 3.9",
    "Termin am 05/11/2026 oder 11-05-2026",
    "Order #4521 and room 1204",
    "Port 8080 and 443 are open",
    "I cannot log in to the portal",
    "",
]


class TestMask(unittest.TestCase):
    def test_none_and_empty(self):
        self.assertEqual(pii.mask(None), ("", 0))
        self.assertEqual(pii.mask(""), ("", 0))

    def test_cases_mask_all_originals(self):
        self.assertGreaterEqual(len(CASES) + len(UNCHANGED), 50)
        for text, raws, tokens in CASES:
            with self.subTest(text=text):
                out, n = pii.mask(text)
                for raw in raws:
                    self.assertNotIn(raw, out)
                self.assertEqual(n, len(tokens), out)
                found = [t for t in _tokens_in_order(out)]
                self.assertEqual(found, tokens, out)

    def test_unchanged(self):
        for text in UNCHANGED:
            with self.subTest(text=text):
                self.assertEqual(pii.mask(text), (text, 0))

    def test_order_ip_before_phone(self):
        out, _ = pii.mask("host 192.168.100.200")
        self.assertEqual(out, "host [IP]")

    def test_idempotent(self):
        for text, _raws, _tokens in CASES:
            once, _ = pii.mask(text)
            self.assertEqual(pii.mask(once), (once, 0), once)

    def test_names_and_addresses_not_caught(self):
        # Documented limitation (eval/README.md): no name or address detection.
        text = "Max Mustermann, Hauptstraße 5, 10115 Berlin"
        self.assertEqual(pii.mask(text), (text, 0))


class TestAssertMasked(unittest.TestCase):
    def test_raises_on_raw_pii(self):
        for text, _raws, _tokens in CASES:
            with self.subTest(text=text):
                with self.assertRaises(pii.PIIError):
                    pii.assert_masked(text)

    def test_passes_after_mask(self):
        for text, _raws, _tokens in CASES:
            pii.assert_masked(pii.mask(text)[0])
        for text in UNCHANGED + [None]:
            pii.assert_masked(text)

    def test_piierror_is_valueerror(self):
        self.assertTrue(issubclass(pii.PIIError, ValueError))


class TestEnabled(unittest.TestCase):
    def test_default_on(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SENTINEL_PII_MASK", None)
            self.assertTrue(pii.enabled())

    def test_off_values(self):
        for v in ("0", "false", "off", "NO"):
            with mock.patch.dict(os.environ, {"SENTINEL_PII_MASK": v}):
                self.assertFalse(pii.enabled(), v)
        with mock.patch.dict(os.environ, {"SENTINEL_PII_MASK": "1"}):
            self.assertTrue(pii.enabled())


def _tokens_in_order(text):
    import re
    return re.findall(r"\[(?:EMAIL|IP|PHONE|ACCT)\]", text)


if __name__ == "__main__":
    unittest.main()
