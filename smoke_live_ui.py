"""Manually verify the running UI can refresh the live jobs feed."""

from http.cookiejar import CookieJar
import re
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, Request, build_opener


BASE_URL = "http://127.0.0.1:8765/"


def main():
    opener = build_opener(HTTPCookieProcessor(CookieJar()))
    with opener.open(BASE_URL, timeout=10) as response:
        page = response.read().decode("utf-8")
    match = re.search(r'name="csrf_token" value="([^"]+)"', page)
    if not match:
        raise RuntimeError("Refresh form token was not found")
    body = urlencode({"csrf_token": match.group(1)}).encode("ascii")
    with opener.open(Request(BASE_URL + "collect", data=body, method="POST"), timeout=35) as response:
        refreshed = response.read().decode("utf-8")
        if "Feed refreshed:" not in refreshed:
            raise RuntimeError("UI did not confirm a successful refresh")
        print(f"Refresh succeeded: HTTP {response.status}")


if __name__ == "__main__":
    main()
