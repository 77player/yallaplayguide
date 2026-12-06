import datetime
import json
import os
import re
from pathlib import Path

import feedparser
from google import genai
from google.genai import types

DATA_FILE = Path("data/articles.json")
SUMMARY_FILE = Path("data/last_zh_summary.txt")

# 真实中东/全球手游与电竞 RSS 资讯源（无需付费 API）
RSS_FEEDS = [
    "https://news.google.com/rss/search?q=PUBG+Mobile+OR+Free+Fire+OR+EA+FC+Mobile+Saudi+Arabia+OR+UAE&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=%D8%A8%D8%A8%D8%AC%D9%8A+%D9%85%D9%88%D8%A8%D8%A7%D9%8A%D9%84+OR+%D9%81%D8%B1%D9%8A+%D9%81%D8%A7%D9%8A%D8%B1&hl=ar&gl=SA&ceid=SA:ar",
    "https://www.pocketgamer.biz/rss/",
]


def load_articles():
    if DATA_FILE.exists():
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return []


def fetch_latest_topics(existing_titles):
    candidates = []
    for url in RSS_FEEDS:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:6]:
                title = entry.get("title", "").strip()
                link = entry.get("link", "").strip()
                summary = re.sub(r"<[^>]+>", "", entry.get("summary", "")).strip()[:400]
                if not title:
                    continue
                if any(title.lower()[:30] in t.lower() for t in existing_titles):
                    continue
                candidates.append({"title": title, "link": link, "summary": summary})
        except Exception as exc:
            print(f"Feed warning ({url}): {exc}")
    return candidates[:8]


def generate_bilingual_article(topics):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY in GitHub Secrets.")

    client = genai.Client(api_key=api_key)
    today = datetime.date.today().isoformat()

    prompt = f"""
You are the Senior Editor of YallaPlayGuide (yallaplayguide.com), a boutique bilingual (Modern Standard Arabic + English) mobile gaming guide site for gamers in Saudi Arabia, UAE, and MENA.

Today's date: {today}
Recent MENA/Mobile Gaming News Candidates:
{json.dumps(topics, ensure_ascii=False, indent=2)}

Pick the SINGLE highest-value, evergreen-friendly gaming topic for Middle East mobile gamers (prefer PUBG Mobile, EA Sports FC Mobile, Free Fire, Whiteout Survival, Last War, Roblox, Call of Duty Mobile, or major Riyadh/Dubai esports updates).

Return STRICT JSON matching this schema (no markdown fences):
{{
  "id": "url-friendly-slug-{today}",
  "category": "shooter | sports | strategy",
  "game": "Exact Game Name",
  "date": "{today}",
  "source_url": "URL of the news candidate used",
  "title": {{"ar": "SEO-optimized Arabic title", "en": "SEO-optimized English title"}},
  "excerpt": {{"ar": "2-sentence Arabic meta description", "en": "2-sentence English meta description"}},
  "intro": {{"ar": "Rich 120+ word Arabic introduction", "en": "Rich 120+ word English introduction"}},
  "sections": [
    {{"heading_ar": "Section 1 Arabic", "body_ar": "Detailed practical tips in Arabic", "heading_en": "Section 1 English", "body_en": "Detailed practical tips in English"}},
    {{"heading_ar": "Section 2 Arabic", "body_ar": "Detailed tactical breakdown in Arabic", "heading_en": "Section 2 English", "body_en": "Detailed tactical breakdown in English"}}
  ],
  "faqs": [
    {{"q_ar": "Arabic FAQ 1", "a_ar": "Arabic Answer 1", "q_en": "English FAQ 1", "a_en": "English Answer 1"}},
    {{"q_ar": "Arabic FAQ 2", "a_ar": "Arabic Answer 2", "q_en": "English FAQ 2", "a_en": "English Answer 2"}}
  ],
  "zh_summary": "给不懂阿拉伯语的站长看的中文审核摘要（150字内，说明选题依据、文章亮点、是否适合过审 AdSense）"
}}

Rules:
- Original, practical advice only — never copy news verbatim.
- Natural Modern Standard Arabic tailored to Gulf gamers.
- No cheats, hacks, or AdSense policy violations.
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    return json.loads(response.text)


def main():
    articles = load_articles()
    existing_titles = [a["title"]["en"] for a in articles] + [a["title"]["ar"] for a in articles]
    topics = fetch_latest_topics(existing_titles)
    if not topics:
        print("No new topics found today.")
        return

    new_article = generate_bilingual_article(topics)
    if any(a["id"] == new_article["id"] for a in articles):
        print("Duplicate article ID skipped.")
        return

    articles.insert(0, new_article)
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(articles, ensure_ascii=False, indent=2), encoding="utf-8")

    pr_body = (
        f"### 今日自动生成攻略：{new_article['game']}\n\n"
        f"- **英文标题**：{new_article['title']['en']}\n"
        f"- **阿语标题**：{new_article['title']['ar']}\n"
        f"- **参考资讯**：{new_article.get('source_url', 'N/A')}\n\n"
        f"#### 站长中文审校摘要\n{new_article['zh_summary']}\n\n"
        f"> 在手机 GitHub App 点击 **Merge pull request** 后，Cloudflare Pages 将在 30 秒内自动上线。"
    )
    SUMMARY_FILE.write_text(pr_body, encoding="utf-8")
    print(f"Generated article: {new_article['id']}")


if __name__ == "__main__":
    main()
