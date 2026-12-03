"""Parse the bits of coop.se this integration depends on."""

from __future__ import annotations

import json
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlparse


class FormParser(HTMLParser):
    """Pull the first form action and its hidden inputs out of a page."""

    def __init__(self) -> None:
        """Initialise."""
        super().__init__()
        self.action: str | None = None
        self.fields: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Handle starttag."""
        data = dict(attrs)
        if tag == "form" and self.action is None and data.get("action"):
            self.action = data["action"]
        if tag == "input" and data.get("name") is not None and self.action is not None:
            self.fields.append((str(data["name"]), data.get("value") or ""))


def parse_form(html: str) -> tuple[str, list[tuple[str, str]]]:
    """Parse form."""
    parser = FormParser()
    parser.feed(html)
    if not parser.action:
        raise ValueError("page had no form")
    return parser.action, parser.fields


def service_access(html: str) -> dict[str, str]:
    """Return the serviceAccess object embedded in the coop.se homepage."""
    marker = '"serviceAccess"'
    start_key = html.find(marker)
    if start_key < 0:
        raise ValueError("storefront config has no serviceAccess")
    start = html.find("{", start_key)
    depth = 0
    for index, char in enumerate(html[start:], start):
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                parsed = json.loads(html[start : index + 1])
                if not isinstance(parsed, dict):
                    break
                return parsed
    raise ValueError("serviceAccess json did not close")


def return_url_from(location: str) -> str:
    """Return url from."""
    query = parse_qs(urlparse(location).query)
    values = query.get("ReturnUrl") or query.get("returnUrl")
    if not values:
        raise ValueError("login redirect had no ReturnUrl")
    return values[0]
