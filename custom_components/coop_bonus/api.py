"""
Log into coop.se and read this month's bonus base.

The site never hands out a simple session. Login is the same OpenID
redirect the browser does: default-login form, email sign-in, then the
form posted back to /signin-oidc. The bearer token from /api/spa/token
is what the loyalty call accepts.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import aiohttp

from .parse import parse_form, return_url_from, service_access

STOCKHOLM = ZoneInfo("Europe/Stockholm")
STOREFRONT = "https://www.coop.se/"
LOGIN_START = (
    "https://www.coop.se/default-login?intent=login&loginType=private"
    "&prompt=login&returnUrl=/ditt-coop/"
)
SIGNIN = "https://login.coop.se/local/signin/application-schema/email-password"
XSRF = "https://login.coop.se/local/xsrf"
SPA_TOKEN = "https://www.coop.se/api/spa/token"  # noqa: S105
REDIRECTS = {301, 302, 303, 307, 308}
TOKEN_SKEW = timedelta(minutes=2)


class CoopApiClientError(Exception):
    """Coop answered, but not with anything we can use."""


class CoopApiClientAuthenticationError(CoopApiClientError):
    """Email login was rejected or the session died."""


class CoopApiClientCommunicationError(CoopApiClientError):
    """Coop could not be reached."""


class MonthlyEarnings:
    """Bonus-qualifying spend for one calendar month."""

    def __init__(self, payload: dict[str, Any]) -> None:
        """Initialise."""
        self.year = int(payload["year"])
        self.month = int(payload["month"])
        self.points = float(payload["coopPointEarningsTotalPoints"])
        raw_bonus = payload.get("coopPointEarningsValueKr")
        self.bonus_kr = 0 if raw_bonus is None else int(raw_bonus)

    @property
    def period(self) -> str:
        """Return the period as YYYY-MM."""
        return f"{self.year:04d}-{self.month:02d}"


def new_session() -> aiohttp.ClientSession:
    """Own cookie jar. The shared Home Assistant session must not carry this login."""
    return aiohttp.ClientSession(
        cookie_jar=aiohttp.CookieJar(),
        timeout=aiohttp.ClientTimeout(total=30),
    )


class CoopApiClient:
    """One Coop account. Holds cookies and the bearer token in memory."""

    def __init__(
        self, email: str, password: str, session: aiohttp.ClientSession
    ) -> None:
        """Initialise."""
        self._email = email
        self._password = password
        self._session = session
        self._api_root: str | None = None
        self._subscription_key: str | None = None
        self._token: str | None = None
        self._token_expires: datetime | None = None

    async def monthly_earnings(self) -> MonthlyEarnings:
        """Return this month's earnings."""
        await self._ensure_config()
        await self._ensure_token()
        return await self._fetch_earnings()

    async def _ensure_config(self) -> None:
        if self._api_root and self._subscription_key:
            return
        status, _, body = await self._request("GET", STOREFRONT)
        if status != 200:
            raise CoopApiClientError(f"storefront returned {status}")
        access = service_access(body)
        root = str(access.get("extApimUrl") or "").rstrip("/")
        key = access.get("extApimSubscriptionKey")
        if not root or not key:
            raise CoopApiClientError("storefront config has no loyalty API")
        self._api_root = root + "/loyalty/account"
        self._subscription_key = str(key)

    async def _ensure_token(self) -> None:
        if (
            self._token
            and self._token_expires
            and datetime.now(UTC) < self._token_expires
        ):
            return
        await self._login()

    async def _login(self) -> None:
        status, _, body = await self._request("GET", LOGIN_START)
        if status != 200:
            raise CoopApiClientAuthenticationError(f"login start returned {status}")
        action, fields = parse_form(body)
        status, headers, _ = await self._request("POST", action, form=fields)
        location = _header(headers, "Location")
        if status not in REDIRECTS or not location:
            raise CoopApiClientAuthenticationError(f"authorize returned {status}")
        return_url = return_url_from(location)

        await self._request("GET", XSRF)
        xsrf = self._cookie("https://login.coop.se/", "XSRF-TOKEN")
        if not xsrf:
            raise CoopApiClientAuthenticationError(
                "login page did not set an XSRF cookie"
            )

        status, _, body = await self._request(
            "POST",
            SIGNIN,
            json_body={
                "email": self._email,
                "password": self._password,
                "accountType": "Private",
                "rememberMe": True,
            },
            headers={"RequestVerificationToken": xsrf},
        )
        if status >= 400:
            raise CoopApiClientAuthenticationError(_auth_message(body))

        status, headers, body = await self._follow(
            "GET", urljoin("https://login.coop.se", return_url)
        )
        action, fields = parse_form(body)
        status, headers, body = await self._request("POST", action, form=fields)
        hop = 0
        while status in REDIRECTS and hop < 4:
            loc = _header(headers, "Location")
            if not loc:
                break
            status, headers, body = await self._request(
                "GET", urljoin("https://www.coop.se", loc)
            )
            hop += 1

        status, _, body = await self._request("GET", SPA_TOKEN)
        if status != 200:
            raise CoopApiClientAuthenticationError(f"spa token returned {status}")
        payload = json.loads(body)
        token = payload.get("token")
        if not token:
            raise CoopApiClientAuthenticationError("spa token payload had no token")
        self._token = str(token)
        self._token_expires = _parse_expires(payload.get("expires")) or (
            datetime.now(UTC) + timedelta(minutes=15)
        )
        self._token_expires -= TOKEN_SKEW

    async def _fetch_earnings(self) -> MonthlyEarnings:
        now = datetime.now(STOCKHOLM)
        url = (
            f"{self._api_root}/points/monthly-earnings/{now.year}/{now.month}"
            "?api-version=v4"
        )
        headers = {
            "Authorization": f"Bearer {self._token}",
            "Ocp-Apim-Subscription-Key": self._subscription_key or "",
            "Accept": "application/json",
        }
        status, _, body = await self._request("GET", url, headers=headers)
        if status == 401:
            self._token = None
            await self._login()
            headers["Authorization"] = f"Bearer {self._token}"
            status, _, body = await self._request("GET", url, headers=headers)
        if status != 200:
            raise CoopApiClientError(f"monthly earnings returned {status}")
        try:
            return MonthlyEarnings(json.loads(body))
        except (KeyError, TypeError, ValueError) as err:
            raise CoopApiClientError(
                "monthly earnings payload was not the shape we expect"
            ) from err

    async def _follow(self, method: str, url: str) -> tuple[int, Any, str]:
        status, headers, body = await self._request(method, url)
        hop = 0
        while status in REDIRECTS and hop < 3:
            loc = _header(headers, "Location")
            if not loc:
                break
            status, headers, body = await self._request("GET", urljoin(url, loc))
            hop += 1
        return status, headers, body

    async def _request(
        self,
        method: str,
        url: str,
        *,
        form: list[tuple[str, str]] | None = None,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, Any, str]:
        data: dict[str, str] | None = None
        if form is not None:
            data = dict(form)
        try:
            async with self._session.request(
                method,
                url,
                data=data,
                json=json_body,
                headers=headers,
                allow_redirects=False,
            ) as response:
                text = await response.text()
                return response.status, response.headers, text
        except (TimeoutError, aiohttp.ClientError) as err:
            raise CoopApiClientCommunicationError("could not reach Coop") from err

    def _cookie(self, url: str, name: str) -> str | None:
        jar = self._session.cookie_jar.filter_cookies(url)
        morsel = jar.get(name)
        if morsel is None:
            return None
        return morsel.value


def _header(headers: Any, name: str) -> str | None:
    value = headers.get(name)
    if value is None:
        return None
    return str(value)


def _auth_message(body: str) -> str:
    try:
        payload = json.loads(body)
    except json.JSONDecodeError:
        return "login failed"
    message = payload.get("friendlyMessage")
    if isinstance(message, str) and message:
        return message
    return "login failed"


def _parse_expires(value: Any) -> datetime | None:
    if isinstance(value, (int, float)):
        stamp = value / 1000 if value > 10_000_000_000 else value
        return datetime.fromtimestamp(stamp, tz=UTC)
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value)
        except ValueError:
            return None
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=UTC)
        return parsed
    return None
