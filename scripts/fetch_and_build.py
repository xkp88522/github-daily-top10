# -*- coding: utf-8 -*-
"""每日抓取 GitHub Trending Top 10 → Gemini 繁中摘要（選配）→ 輸出 GitHub Pages 資料 → 發送 1 則 LINE 通知（選配）。"""
import datetime as dt
import json
import os
import re
from pathlib import Path
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
ARCHIVE_DIR = DOCS_DIR / "archive"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}


def taipei_today() -> str:
    tz = dt.timezone(dt.timedelta(hours=8))
    return dt.datetime.now(tz).strftime("%Y-%m-%d")


def fetch_trending_top10(since: str = "daily", language: str = "") -> list[dict]:
    url = f"https://github.com/trending/{language}?since={since}" if language else f"https://github.com/trending?since={since}"
    resp = requests.get(url, headers=HEADERS, timeout=25)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    articles = soup.select("article.Box-row")[:10]
    repos = []
    for idx, art in enumerate(articles, 1):
        h2 = art.select_one("h2 a")
        if not h2:
            continue
        full_name = re.sub(r"\s+", "", h2.get_text(strip=True))
        repo_url = "https://github.com/" + full_name
        desc_el = art.select_one("p")
        desc = desc_el.get_text(" ", strip=True) if desc_el else ""
        lang_el = art.select_one('[itemprop="programmingLanguage"]')
        lang = lang_el.get_text(strip=True) if lang_el else "Unknown"

        star_links = art.select("a.Link--muted")
        total_stars = star_links[0].get_text(strip=True) if star_links else "0"
        today_el = art.select_one("span.d-inline-block.float-sm-right")
        stars_today = today_el.get_text(" ", strip=True) if today_el else ""

        repos.append({
            "rank": idx,
            "name": full_name,
            "url": repo_url,
            "language": lang,
            "total_stars": total_stars,
            "stars_today": stars_today,
            "description": desc,
        })
    return repos


def fetch_readme_excerpt(full_name: str, max_chars: int = 1200) -> str:
    for branch in ("main", "master"):
        for fname in ("README.md", "readme.md"):
            raw_url = f"https://raw.githubusercontent.com/{full_name}/{branch}/{fname}"
            try:
                r = requests.get(raw_url, headers=HEADERS, timeout=10)
                if r.status_code == 200 and r.text.strip():
                    text = re.sub(r"\s+", " ", r.text).strip()
                    return text[:max_chars]
            except Exception:
                continue
    return ""


def summarize_with_gemini(repos: list[dict], api_key: str) -> dict[str, dict]:
    compact = [
        {
            "rank": r["rank"],
            "name": r["name"],
            "language": r["language"],
            "stars_today": r["stars_today"],
            "description": r["description"],
            "readme": r.get("readme_excerpt", "")[:800],
        }
        for r in repos
    ]
    prompt = (
        "你是一位資深軟體工程師與技術編輯。請根據以下 GitHub 今日熱門 Top 10 專案資料，"
        "為每個專案產出詳細的繁體中文（台灣用語）介紹與應用分析。請只輸出 JSON 陣列，格式如下：\n"
        '[{"name": "owner/repo", '
        '"summary": "一句話核心定位(35字內)", '
        '"detail": "詳細介紹專案在做什麼、核心技術與特色功能(80~120字)", '
        '"why_hot": "為什麼今日爆紅／解決什麼痛點(45字內)", '
        '"applications": "具體應用方面（列舉 2~3 個實際可落地的使用場景，約 60~90字）"}]\n\n'
        f"資料：\n{json.dumps(compact, ensure_ascii=False)}"
    )
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
    }
    r = requests.post(endpoint, json=payload, timeout=60)
    r.raise_for_status()
    txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    m = re.search(r"\[[\s\S]*\]", txt)
    items = json.loads(m.group(0) if m else txt)
    return {it["name"]: it for it in items if "name" in it}


def send_line_push(date_str: str, repos: list[dict], pages_url: str, token: str, user_id: str) -> None:
    top3_lines = []
    for r in repos[:3]:
        s = r.get("summary_zh") or r.get("description") or ""
        s = (s[:38] + "…") if len(s) > 38 else s
        top3_lines.append(f"{r['rank']}. {r['name']} ({r['stars_today']})\n   {s}")

    text = (
        f"🔥 GitHub 每日熱門 Top 10（{date_str}）\n\n"
        + "\n".join(top3_lines)
        + f"\n\n📱 完整 10 名繁中報告：\n{pages_url or '(尚未設定 PAGES_URL)'}"
    )
    resp = requests.post(
        "https://api.line.me/v2/bot/message/push",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"to": user_id, "messages": [{"type": "text", "text": text[:4900]}]},
        timeout=20,
    )
    resp.raise_for_status()
    print("LINE Push 通知已發送成功！")


def main():
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    date_str = taipei_today()
    repos = fetch_trending_top10(since=os.getenv("TRENDING_SINCE", "daily"), language=os.getenv("TRENDING_LANG", ""))
    print(f"成功抓取 {len(repos)} 個 GitHub Trending 專案（{date_str}）")

    for r in repos:
        r["readme_excerpt"] = fetch_readme_excerpt(r["name"])

    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini_key:
        try:
            zh_map = summarize_with_gemini(repos, gemini_key)
            for r in repos:
                zh = zh_map.get(r["name"], {})
                r["summary_zh"] = zh.get("summary", "")
                r["detail_zh"] = zh.get("detail", "")
                r["why_hot_zh"] = zh.get("why_hot", "")
                r["applications_zh"] = zh.get("applications", "") or zh.get("use_case", "")
            print("已完成 Gemini 繁體中文摘要")
        except Exception as e:
            print(f"[警告] Gemini 摘要失敗，改以原文顯示：{e}")

    for r in repos:
        r.pop("readme_excerpt", None)

    out_obj = {
        "date": date_str,
        "generated_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat(timespec="seconds"),
        "count": len(repos),
        "repos": repos,
    }
    (ARCHIVE_DIR / f"{date_str}.json").write_text(json.dumps(out_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    (DOCS_DIR / "latest.json").write_text(json.dumps(out_obj, ensure_ascii=False, indent=2), encoding="utf-8")

    dates = sorted([p.stem for p in ARCHIVE_DIR.glob("*.json")], reverse=True)
    (DOCS_DIR / "history.json").write_text(json.dumps({"dates": dates}, ensure_ascii=False, indent=2), encoding="utf-8")

    line_token = os.getenv("LINE_CHANNEL_ACCESS_TOKEN", "").strip()
    line_uid = os.getenv("LINE_USER_ID", "").strip()
    pages_url = os.getenv("PAGES_URL", "").strip()
    if line_token and line_uid:
        send_line_push(date_str, repos, pages_url, line_token, line_uid)
    else:
        print("未設定 LINE_CHANNEL_ACCESS_TOKEN / LINE_USER_ID，略過 LINE 推播。")


if __name__ == "__main__":
    main()
