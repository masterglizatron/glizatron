"""Tell Bing (and other IndexNow search engines) which pages changed, after each publish.

Usage: python indexnow.py [--all]
Reads the live sitemap. Normally submits the pages whose lastmod is today (the odds
pages, which really do change each run). With --all (used when the site itself is
changed) it submits every page. The key is public by design: it must also be served
as <key>.txt at the site root so search engines can check the site is ours.
Never fails the workflow: problems are printed as warnings.
"""
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
KEY = "8b02114bb5a5ef14a2c38f055e2fb84e"
ENDPOINT = "https://api.indexnow.org/indexnow"


def site_url():
    m = re.search(r'siteUrl:\s*"([^"]+)"', (HERE / "config.js").read_text(encoding="utf-8"))
    return m.group(1).rstrip("/") + "/"


def main():
    base = site_url()
    try:
        with urllib.request.urlopen(base + "sitemap.xml", timeout=30) as r:
            xml = r.read().decode("utf-8")
    except Exception as e:
        print(f"::warning::IndexNow skipped, could not read sitemap: {e}")
        return
    today = datetime.now(timezone.utc).date().isoformat()
    urls = []
    for m in re.finditer(r"<url><loc>([^<]+)</loc>(?:<lastmod>([^<]+)</lastmod>)?</url>", xml):
        loc, lastmod = m.group(1).replace("&amp;", "&"), m.group(2)
        if "--all" in sys.argv or lastmod == today:
            urls.append(loc)
    if not urls:
        print("IndexNow: nothing changed today")
        return
    body = json.dumps({"host": urlparse(base).netloc, "key": KEY,
                       "keyLocation": f"{base}{KEY}.txt", "urlList": urls[:10000]}).encode("utf-8")
    req = urllib.request.Request(ENDPOINT, data=body, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"IndexNow: submitted {len(urls)} URLs, status {r.status}")
    except Exception as e:
        print(f"::warning::IndexNow submission failed: {e}")


if __name__ == "__main__":
    main()
