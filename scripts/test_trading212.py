"""Manual Trading 212 tester for Bagwatch held-position quotes."""

from __future__ import annotations

import argparse
import base64
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from _env import get_env, require_env


def _auth_header(api_key: str, api_secret: str) -> str:
    token = base64.b64encode(f"{api_key}:{api_secret}".encode("utf-8")).decode("ascii")
    return f"Basic {token}"


def _get_json(url: str, api_key: str, api_secret: str):
    request = Request(url, headers={"Authorization": _auth_header(api_key, api_secret)})
    try:
        with urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as err:
        body = err.read().decode("utf-8", errors="replace")
        raise SystemExit(f"{err.code} {url}\n{body}") from err
    except URLError as err:
        raise SystemExit(f"Request failed: {err}") from err


def main() -> None:
    """Run the CLI."""
    parser = argparse.ArgumentParser(
        description="Fetch Trading 212 open positions used by the Bagwatch fork"
    )
    parser.add_argument(
        "--env",
        default=get_env("T212_ENVIRONMENT", "live"),
        choices=("live", "demo"),
        help="Trading 212 environment",
    )
    args = parser.parse_args()
    api_key = require_env("T212_API_KEY")
    api_secret = require_env("T212_API_SECRET")
    host = "demo.trading212.com" if args.env == "demo" else "live.trading212.com"
    payload = _get_json(
        f"https://{host}/api/v0/equity/portfolio",
        api_key,
        api_secret,
    )
    if isinstance(payload, list):
        summary = [
            {
                "ticker": item.get("ticker")
                or (item.get("instrument") or {}).get("ticker"),
                "currentPrice": item.get("currentPrice")
                or item.get("current_price"),
                "quantity": item.get("quantity"),
            }
            for item in payload
            if isinstance(item, dict)
        ]
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return
    print(json.dumps(payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
