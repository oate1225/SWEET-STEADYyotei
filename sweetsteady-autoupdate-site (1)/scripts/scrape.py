"""
SWEET STEADY 公式サイトのSCHEDULEページ（と公演ツアーの特設ページ）を取得し、
data.json を書き換えるスクリプト。

GitHub Actions から定期実行される想定。
公式サイトのHTML構造が変わった場合はセレクタ／正規表現の調整が必要です。
"""

import json
import re
import sys
from datetime import datetime, timezone, timedelta

import requests
from bs4 import BeautifulSoup

BASE = "https://sweetsteady.asobisystem.com"
SCHEDULE_URL = BASE + "/live_information/schedule/list/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; SweetSteadyScheduleBot/1.0; +https://github.com/)"
}

# 何ヶ月先まで巡回するか
MONTHS_AHEAD = 6

# 追加で監視したい特設ページ（ツアーなど、日付表記が独自フォーマットのもの）
FEATURE_PAGES = [
    BASE + "/feature/sweetsteady_japanhalltour2026",
]

CATEGORY_WORDS = "LIVE|EVENT|TV|RADIO|MAGAZINE|WEB|OTHER"
LIST_ITEM_RE = re.compile(
    rf"^(\d{{2}})\s*(\d{{2}})\s*\[(\w+)\]\s*({CATEGORY_WORDS})\s*(.+)$"
)
FEATURE_DATE_RE = re.compile(r"^(\d{4})年(\d{1,2})月(\d{1,2})日（.）")


def fetch(url):
    resp = requests.get(url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    return resp.text


def month_iter(n_ahead):
    now = datetime.now(timezone(timedelta(hours=9)))  # JST基準
    y, m = now.year, now.month
    for _ in range(n_ahead):
        yield y, m
        m += 1
        if m == 13:
            m = 1
            y += 1


def scrape_schedule_list():
    events = []
    for year, month in month_iter(MONTHS_AHEAD):
        url = f"{SCHEDULE_URL}?viewMode=default&year={year}&month={month:02d}"
        try:
            html = fetch(url)
        except requests.RequestException as e:
            print(f"[warn] failed to fetch {url}: {e}", file=sys.stderr)
            continue

        soup = BeautifulSoup(html, "lxml")
        for a in soup.select("a[href*='/live_information/detail/']"):
            text = " ".join(a.get_text(" ", strip=True).split())
            m = LIST_ITEM_RE.match(text)
            if not m:
                continue
            mm, dd, _dow, cat, title = m.groups()
            date = f"{year}-{mm}-{dd}"
            href = a.get("href", "")
            if href.startswith("/"):
                href = BASE + href
            events.append(
                {"date": date, "cat": cat, "title": title.strip(), "loc": "", "url": href}
            )
    return events


def scrape_feature_pages():
    events = []
    for url in FEATURE_PAGES:
        try:
            html = fetch(url)
        except requests.RequestException as e:
            print(f"[warn] failed to fetch {url}: {e}", file=sys.stderr)
            continue

        soup = BeautifulSoup(html, "lxml")
        # タイトルらしき見出しを拾う（h2/h3のうち最初のものを代表タイトルにする）
        heading = soup.find(["h2", "h3"])
        title = heading.get_text(strip=True) if heading else "SWEET STEADY SPECIAL"

        lines = [l.strip() for l in soup.get_text("\n").split("\n") if l.strip()]
        i = 0
        while i < len(lines):
            m = FEATURE_DATE_RE.match(lines[i])
            if m:
                y, mo, d = m.groups()
                date = f"{y}-{int(mo):02d}-{int(d):02d}"
                loc_parts = []
                j = i + 1
                while j < len(lines) and len(loc_parts) < 2 and not FEATURE_DATE_RE.match(lines[j]):
                    if "TICKET" in lines[j] or "詳細は後日" in lines[j]:
                        break
                    loc_parts.append(lines[j])
                    j += 1
                events.append(
                    {
                        "date": date,
                        "cat": "TOUR",
                        "title": title,
                        "loc": "・".join(loc_parts),
                        "url": url,
                    }
                )
                i = j
            else:
                i += 1
    return events


def dedupe(events):
    seen = set()
    out = []
    for e in events:
        key = (e["date"], e["title"], e["loc"])
        if key in seen:
            continue
        seen.add(key)
        out.append(e)
    out.sort(key=lambda e: e["date"])
    return out


def main():
    events = scrape_schedule_list() + scrape_feature_pages()
    events = dedupe(events)

    if not events:
        print("[error] no events scraped, keeping existing data.json untouched", file=sys.stderr)
        sys.exit(1)

    payload = {
        "updated_at": datetime.now(timezone(timedelta(hours=9))).isoformat(),
        "events": events,
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"[ok] wrote {len(events)} events to data.json")


if __name__ == "__main__":
    main()
