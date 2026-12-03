# ruff: noqa: PT009, D101, D102
"""Parsers for the login form and the storefront config."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "custom_components" / "coop_bonus")
)

from parse import parse_form, return_url_from, service_access


class ParseTest(unittest.TestCase):
    def test_form(self) -> None:
        html = (
            '<form method="POST" action="https://login.coop.se/connect/authorize">'
            '<input type="hidden" name="client_id" value="coopse_prod" />'
            '<input type="hidden" name="state" value="abc" />'
            "</form>"
        )
        action, fields = parse_form(html)
        self.assertEqual(action, "https://login.coop.se/connect/authorize")
        self.assertEqual(fields, [("client_id", "coopse_prod"), ("state", "abc")])

    def test_service_access(self) -> None:
        html = (
            '<script>window.coopSettings = {"loginUrl":"/default-login",'
            '"serviceAccess":{"extApimUrl":"https://external.api.coop.se/",'
            '"extApimSubscriptionKey":"secret"}};</script>'
        )
        access = service_access(html)
        self.assertEqual(access["extApimUrl"], "https://external.api.coop.se/")
        self.assertEqual(access["extApimSubscriptionKey"], "secret")

    def test_return_url(self) -> None:
        location = "https://login.coop.se/logga-in?ReturnUrl=%2Fconnect%2Fauthorize%2Fcallback%3Fclient_id%3Dcoopse_prod"
        self.assertEqual(
            return_url_from(location),
            "/connect/authorize/callback?client_id=coopse_prod",
        )


if __name__ == "__main__":
    unittest.main()
