import datetime
import json
import os
import re
import time
from pathlib import Path

import feedparser
from google import genai
from google.genai import types

DATA_FILE = Path("data/articles.json")
CODES_FILE = Path("data/codes.json")
SUMMARY_FILE = Path("data/last_zh_summary.txt")

RSS_FEEDS = [
    "https://news.google.com/rss/search?q=PUBG+Mobile+OR+Free+Fire+OR+EA+FC+Mobile+Saudi+Arabia+OR+UAE&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=%D8%A8%D8%A8%D8%AC%D9%8A+%D9%85%D9%88%D8%A8%D8%A7%D9%8A%D9%84+OR+%D9%81%D8%B1%D9%8A+%D9%81%D8%A7%D9%8A%D8%B1&hl=ar&gl=SA&ceid=SA:ar",
    "https://www.pocketgamer.biz/rss/",
]

CODE_FEEDS = [
    "https://news.google.com/rss/search?q=PUBG+Mobile+redeem+codes+OR+Free+Fire+redeem+codes+OR+Whiteout+Survival+gift+codes&hl=en-US&gl=US&ceid=US:en",
]

EVERGREEN_FALLBACKS = [
    {"title": "PUBG Mobile Best 4-Finger Claw HUD & Zero Recoil M416 Guide for Middle East Players", "game": "PUBG Mobile"},
    {"title": "PUBG Mobile 120 FPS Zero-Recoil Gyroscope Sensitivity Codes for Conqueror Push (MENA 2026)", "game": "PUBG Mobile"},
    {"title": "How to Fix High Ping in PUBG Mobile & CODM on STC, Zain, Etisalat & du (20ms Setup)", "game": "PUBG Mobile"},
    {"title": "Best Gaming Phones Under 1,200 SAR / AED for 90-120 FPS PUBG Mobile & Free Fire (2026)", "game": "PUBG Mobile"},
    {"title": "PUBG Mobile Close-Range Meta 2026: DBS vs UMP45 vs AKM Hip-Fire Damage Breakdown", "game": "PUBG Mobile"},
    {"title": "EA Sports FC Mobile Best Cheap Beasts Under 50M Coins & 4-2-4 Meta Tactics", "game": "EA Sports FC Mobile"},
    {"title": "EA Sports FC Mobile Skill Moves Tier List & Head-to-Head Defending Guide for GCC Players", "game": "EA Sports FC Mobile"},
    {"title": "Whiteout Survival F2P Furnace Upgrade Priority & SVS Prep Guide (Saudi Top Grossing)", "game": "Whiteout Survival"},
    {"title": "Whiteout Survival Best Bear Hunt Rally Formations & Hero Tier List for Max Damage", "game": "Whiteout Survival"},
    {"title": "Free Fire Best One-Tap Headshot Sensitivity & DPI Settings for Low-End Phones (2026)", "game": "Free Fire"},
    {"title": "Free Fire Clash Squad Ranked Best Character Skill Combos for Aggressive Rushers", "game": "Free Fire"},
    {"title": "Honor of Kings MENA Server Best Solo-Carry Hero Tier List for Grandmaster Rank", "game": "Honor of Kings"},
    {"title": "Call of Duty Mobile Best Ranked MP Loadouts & Low Ping Settings for GCC Servers", "game": "Call of Duty: Mobile"},
    {"title": "Last War Survival Best Hero Tier List & Free-to-Play Power Growth Guide", "game": "Last War: Survival"},
    {"title": "Mobile Legends MENA Ranked Meta: Best Jungler & Gold Laner Picks to Escape Epic Hell", "game": "Mobile Legends"},
    {"title": "Roblox Best Popular Games & Safe Robux SAR/AED Buying Guide for Saudi Arabia & UAE", "game": "Roblox"},
    {"title": "Brawl Stars Best Ranked Brawlers & Hypercharge Tier List for 2026 Competitive Play", "game": "Brawl Stars"},
    {"title": "Esports World Cup Riyadh 2026 Mobile Games Meta: Pro Loadouts & Settings Breakdown", "game": "PUBG Mobile"},
    {"title": "PUBG Mobile Erangel Hot-Drop Survival & Late-Zone Rotation Guide for MENA Squads", "game": "PUBG Mobile"},
    {"title": "Best Budget Gaming Earbuds & Cooling Fans on Amazon.sa & Amazon.ae for Mobile FPS", "game": "PUBG Mobile"},
    {"title": "PUBG Mobile Sniper vs DMR Meta: AWM, Mini14 & MK12 Scope Settings for Livik & Miramar", "game": "PUBG Mobile"},
    {"title": "EA Sports FC Mobile Best Formation Counter Guide: Beating 4-3-3 Holding & Cross Spammers", "game": "EA Sports FC Mobile"},
    {"title": "Whiteout Survival Crazy Joe Defense & Garrison Reinforcement Guide for F2P Alliances", "game": "Whiteout Survival"},
    {"title": "Call of Duty Mobile Battle Royale Best Class Combos & Gunsmith Builds for Isolated", "game": "Call of Duty: Mobile"},
]

STOPWORDS = {
    "the", "and", "for", "with", "from", "into", "your", "that", "this", "what",
    "why", "how", "best", "top", "real", "full", "guide", "breakdown", "explained",
    "2025", "2026", "2027", "vs", "update", "new", "free", "complete", "ultimate",
    "in", "on", "to", "of", "a", "an", "is", "are", "do", "does", "you", "by", "or",
}


def normalize_tokens(text):
    cleaned = re.sub(r"[^a-z0-9\s]", " ", str(text).lower())
    return {w for w in cleaned.split() if len(w) > 1 and w not in STOPWORDS}


def is_duplicate_topic(candidate_title, existing_titles, threshold=0.5):
    cand_tokens = normalize_tokens(candidate_title)
    if not cand_tokens:
        return False
    for existing in existing_titles:
        ex_tokens = normalize_tokens(existing)
        if not ex_tokens:
            continue
        overlap = len(cand_tokens & ex_tokens)
        ratio = overlap / min(len(cand_tokens), len(ex_tokens))
        if ratio >= threshold:
            return True
    return False


def is_older_version_duplicate(candidate_title, existing_titles):
    """Prevent publishing older patch versions (e.g. PUBG 4.6 after PUBG 4.7 already exists)."""
    m = re.search(r"(pubg\s+mobile|free\s+fire|fc\s+mobile|cod\s+mobile)[^0-9]*(\d+\.\d+)", candidate_title.lower())
    if not m:
        return False
    game_key, cand_ver = m.group(1), float(m.group(2))
    for ex in existing_titles:
        m2 = re.search(r"(pubg\s+mobile|free\s+fire|fc\s+mobile|cod\s+mobile)[^0-9]*(\d+\.\d+)", ex.lower())
        if m2 and m2.group(1) == game_key and float(m2.group(2)) >= cand_ver:
            return True
    return False


def load_json(path, default):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default
    return default


def fetch_rss_items(urls, limit=8):
    items = []
    for url in urls:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:6]:
                title = entry.get("title", "").strip()
                link = entry.get("link", "").strip()
                summary = re.sub(r"<[^>]+>", "", entry.get("summary", "")).strip()[:380]
                if title:
                    items.append({"title": title, "link": link, "summary": summary})
        except Exception as exc:
            print(f"Feed warning ({url}): {exc}")
    return items[:limit]


def fetch_latest_topics(existing_en_titles):
    raw = fetch_rss_items(RSS_FEEDS, limit=10)
    candidates = [
        item for item in raw
        if not is_duplicate_topic(item["title"], existing_en_titles, threshold=0.45)
        and not is_older_version_duplicate(item["title"], existing_en_titles)
    ]
    for fb in EVERGREEN_FALLBACKS:
        if not is_duplicate_topic(fb["title"], existing_en_titles, threshold=0.45):
            candidates.append(
                {
                    "title": fb["title"],
                    "link": "https://yallaplayguide.com",
                    "summary": f"High-intent evergreen MENA player guide for {fb['game']}.",
                }
            )
    return candidates[:10]


def generate_bilingual_article(client, topics, existing_en_titles, today):
    recent_block = "\n".join(f"- {t}" for t in existing_en_titles[:35]) or "- (none yet)"
    prompt = f"""
You are the Editor-in-Chief of YallaPlayGuide (yallaplayguide.com), a high-value bilingual (Modern Standard Arabic + English) mobile gaming guide portal for players in Saudi Arabia, the UAE, and MENA.

Today's date: {today}
Already Published Articles (STRICTLY DO NOT repeat, rephrase, or publish an older version of any of these topics):
{recent_block}

Candidate Topics:
{json.dumps(topics, ensure_ascii=False, indent=2)}

Pick ONE genuinely NEW topic that does NOT overlap with the Already Published Articles list above and delivers the HIGHEST practical search value for Middle East mobile gamers (prefer actionable guides: sensitivity settings, weapon loadouts, tier lists, F2P progression, tactics, or ping optimization).

Return STRICT JSON matching this exact schema:
{{
  "id": "seo-slug-{today}",
  "category": "shooter | sports | strategy",
  "game": "Exact Game Name",
  "date": "{today}",
  "source_url": "Source URL from candidate",
  "title": {{"ar": "High-CTR Arabic SEO title", "en": "High-CTR English SEO title"}},
  "excerpt": {{"ar": "Compelling 2-sentence Arabic meta description", "en": "Compelling 2-sentence English meta description"}},
  "intro": {{"ar": "Engaging 120+ word Arabic intro tailored to Gulf gamers", "en": "Engaging 120+ word English intro tailored to Gulf gamers"}},
  "table_headers": {{"ar": ["العنصر", "الإعداد الموصى به", "السبب"], "en": ["Item", "Recommended Setup", "Why It Works"]}},
  "table_rows": {{
    "ar": [["...", "...", "..."], ["...", "...", "..."], ["...", "...", "..."]],
    "en": [["...", "...", "..."], ["...", "...", "..."], ["...", "...", "..."]]
  }},
  "copy_preset": "One-line copyable config / sensitivity code / weapon loadout summary in English",
  "pro_tip": {{"ar": "One punchy, high-value secret pro tip tailored to Saudi/UAE Middle East server players", "en": "One punchy, high-value secret pro tip tailored to Middle East server players"}},
  "sections": [
    {{"heading_ar": "H2 Arabic 1", "body_ar": "Detailed 120+ word practical Arabic advice", "heading_en": "H2 English 1", "body_en": "Detailed 120+ word practical English advice"}},
    {{"heading_ar": "H2 Arabic 2", "body_ar": "Detailed 120+ word tactical breakdown in Arabic", "heading_en": "H2 English 2", "body_en": "Detailed 120+ word tactical breakdown in English"}},
    {{"heading_ar": "H2 Arabic 3", "body_ar": "Common mistakes & pro MENA server tips in Arabic", "heading_en": "H2 English 3", "body_en": "Common mistakes & pro MENA server tips in English"}}
  ],
  "faqs": [
    {{"q_ar": "Arabic FAQ 1", "a_ar": "Clear Arabic answer 1", "q_en": "English FAQ 1", "a_en": "Clear English answer 1"}},
    {{"q_ar": "Arabic FAQ 2", "a_ar": "Clear Arabic answer 2", "q_en": "English FAQ 2", "a_en": "Clear English answer 2"}},
    {{"q_ar": "Arabic FAQ 3", "a_ar": "Clear Arabic answer 3", "q_en": "English FAQ 3", "a_en": "Clear English answer 3"}}
  ],
  "zh_summary": "150字内中文审核摘要（说明选题搜索价值、是否含实战表格与FAQ）"
}}

Rules: Write like a charismatic top Gulf esports squad captain—hook readers in the first sentence, use concrete numbers (exact sensitivity %, FPS, ms ping, weapon attachments, SAR/AED values), natural energetic Arabic that Saudi/UAE/Egyptian gamers love (no robotic textbook tone), zero cheats or AdSense policy violations.
"""
    response = None
    for attempt in range(1, 4):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            break
        except Exception as e:
            err_msg = str(e)
            if "503" in err_msg or "UNAVAILABLE" in err_msg or "429" in err_msg:
                wait_s = attempt * 6
                print(f"[Attempt {attempt}/3] Gemini API busy ({err_msg[:120]}). Retrying in {wait_s}s...")
                time.sleep(wait_s)
            else:
                raise
    if response is None:
        print("Gemini API temporarily unavailable after 3 attempts. Skipping today's new article so build_site.py can still deploy cleanly.")
        return None
    return json.loads(response.text)


def refresh_daily_codes(client, today):
    code_news = fetch_rss_items(CODE_FEEDS, limit=8)
    prompt = f"""
Today is {today}. Based ONLY on the following recent redeem-code news snippets, extract up to 5 real redeem codes if explicitly present in the snippets. If no literal code strings appear in the snippets, return 3 official portal reminder entries (one each for PUBG Mobile, Free Fire, Whiteout Survival) without inventing fake codes.

Snippets:
{json.dumps(code_news, ensure_ascii=False, indent=2)}

Return a STRICT JSON array of objects:
[
  {{
    "game": "PUBG Mobile | Free Fire | Whiteout Survival",
    "code": "LITERAL_CODE_OR_OFFICIAL_EVENT_REMINDER",
    "reward_ar": "Arabic reward description",
    "reward_en": "English reward description",
    "redeem_url": "https://www.pubgmobile.com/redeem OR https://reward.ff.garena.com/ OR https://wos-giftcode.centurygame.com/",
    "updated": "{today}"
  }}
]
"""
    try:
        resp = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        codes = json.loads(resp.text)
        if isinstance(codes, list) and codes:
            CODES_FILE.parent.mkdir(parents=True, exist_ok=True)
            CODES_FILE.write_text(json.dumps(codes, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"Updated {len(codes)} entries in data/codes.json")
    except Exception as exc:
        print(f"Codes refresh warning (non-fatal): {exc}")


def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY in GitHub Secrets.")

    client = genai.Client(api_key=api_key)
    today = datetime.date.today().isoformat()

    # 1. Refresh daily redeem codes hub
    refresh_daily_codes(client, today)

    # 2. Generate daily high-value bilingual guide
    articles = load_json(DATA_FILE, [])
    existing_en_titles = [
        str(a.get("title", {}).get("en", "") if isinstance(a.get("title"), dict) else a.get("title", ""))
        for a in articles if isinstance(a, dict)
    ]
    topics = fetch_latest_topics(existing_en_titles)
    if not topics:
        print("No new non-duplicate topics found today.")
        return

    new_article = generate_bilingual_article(client, topics, existing_en_titles, today)
    if new_article is None:
        return
    new_en_title = new_article.get("title", {}).get("en", "") if isinstance(new_article.get("title"), dict) else str(new_article.get("title", ""))
    if any(a.get("id") == new_article.get("id") for a in articles if isinstance(a, dict)):
        print("Duplicate article ID skipped.")
        return
    if is_duplicate_topic(new_en_title, existing_en_titles, threshold=0.55) or is_older_version_duplicate(new_en_title, existing_en_titles):
        print(f"Duplicate or outdated-version topic blocked: {new_en_title}")
        return

    articles.insert(0, new_article)
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(articles, ensure_ascii=False, indent=2), encoding="utf-8")

    pr_body = (
        f"### 今日自动生成高价值攻略：{new_article['game']}\n\n"
        f"- **英文标题**：{new_article['title']['en']}\n"
        f"- **阿语标题**：{new_article['title']['ar']}\n"
        f"- **中文摘要**：{new_article['zh_summary']}\n"
    )
    SUMMARY_FILE.write_text(pr_body, encoding="utf-8")
    print(f"Generated high-value guide: {new_article['id']}")


if __name__ == "__main__":
    main()