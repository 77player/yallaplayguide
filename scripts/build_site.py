import datetime
import email.utils
import html
import json
import re
import urllib.parse
import subprocess
import sys
import textwrap
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "Pillow"])
    from PIL import Image, ImageDraw, ImageFont

DATA_FILE = Path("data/articles.json")
CODES_FILE = Path("data/codes.json")
DIST = Path("dist")
SITE_URL = "https://yallaplayguide.com"
ADSENSE_CLIENT = ""  # 过审后填入 ca-pub-XXXXXXXXXXXXXXXX


def clean_url(u):
    """Cloudflare serves extensionless URLs; .html variants 301 to them.
    Sitemap/canonical/RSS/internal links must all use the extensionless form."""
    return u[:-5] if u.endswith('.html') else u

def clean_html_links(page):
    page = re.sub(r'href="(/[^"]*?)\.html(?=["?#])', r'href="\1', page)
    page = re.sub(r'href="(https://yallaplayguide\.com/[^"]*?)\.html(?=["?#])', r'href="\1', page)
    return page

DEFAULT_CODES = [
    {
        "game": "PUBG Mobile",
        "code": "CHECK-OFFICIAL-EVENTS",
        "reward_ar": "مكافآت الفعاليات الموسمية وصناديق UC المجانية عبر مركز الاسترداد الرسمي",
        "reward_en": "Seasonal event crates & free rewards via official PUBG Mobile Redemption Center",
        "redeem_url": "https://www.pubgmobile.com/redeem",
        "updated": "2026-12-07",
    },
    {
        "game": "Free Fire",
        "code": "REWARD-FF-MENA",
        "reward_ar": "سكنات وجواهر الفعاليات الأسبوعية عبر بوابة Garena الرسمية للشرق الأوسط",
        "reward_en": "Weekly skins & vouchers via official Garena Rewards Redemption Site",
        "redeem_url": "https://reward.ff.garena.com/",
        "updated": "2026-12-07",
    },
    {
        "game": "Whiteout Survival",
        "code": "WOS-GIFT-CENTER",
        "reward_ar": "تسريعات وموارد ومفاتيح أبطال عبر بوابة الهدايا الرسمية للعبة النجاة في الصقيع",
        "reward_en": "Speedups, gems & hero keys via official Whiteout Survival Gift Code Center",
        "redeem_url": "https://wos-giftcode.centurygame.com/",
        "updated": "2026-12-07",
    },
]

# 25 popular MENA & GCC mobile gaming devices -> 50 bilingual programmatic SEO pages
DEVICES = [
    {"slug": "iphone-17-pro-max", "name": "iPhone 17 Pro Max", "ar": "آيفون 17 برو ماكس", "fps": "120 FPS", "red_ads": 59, "x3_ads": 28, "red_gyro": 340, "x3_gyro": 248},
    {"slug": "iphone-16-pro-max", "name": "iPhone 16 Pro Max", "ar": "آيفون 16 برو ماكس", "fps": "120 FPS", "red_ads": 58, "x3_ads": 28, "red_gyro": 335, "x3_gyro": 245},
    {"slug": "iphone-16-pro", "name": "iPhone 16 Pro", "ar": "آيفون 16 برو", "fps": "120 FPS", "red_ads": 58, "x3_ads": 28, "red_gyro": 332, "x3_gyro": 242},
    {"slug": "iphone-15-pro", "name": "iPhone 15 Pro", "ar": "آيفون 15 برو", "fps": "120 FPS", "red_ads": 57, "x3_ads": 27, "red_gyro": 330, "x3_gyro": 240},
    {"slug": "iphone-14-pro-max", "name": "iPhone 14 Pro Max", "ar": "آيفون 14 برو ماكس", "fps": "120 FPS", "red_ads": 56, "x3_ads": 27, "red_gyro": 325, "x3_gyro": 236},
    {"slug": "ipad-pro-m4", "name": "iPad Pro M4", "ar": "آيباد برو M4", "fps": "120 FPS", "red_ads": 50, "x3_ads": 24, "red_gyro": 280, "x3_gyro": 210},
    {"slug": "ipad-pro-m2", "name": "iPad Pro M2", "ar": "آيباد برو M2", "fps": "120 FPS", "red_ads": 50, "x3_ads": 24, "red_gyro": 282, "x3_gyro": 212},
    {"slug": "ipad-air-m2", "name": "iPad Air M2", "ar": "آيباد إير M2", "fps": "90 FPS", "red_ads": 51, "x3_ads": 24, "red_gyro": 288, "x3_gyro": 215},
    {"slug": "ipad-mini-7", "name": "iPad Mini 7", "ar": "آيباد ميني 7", "fps": "90 FPS", "red_ads": 52, "x3_ads": 25, "red_gyro": 295, "x3_gyro": 220},
    {"slug": "redmagic-10-pro", "name": "RedMagic 10 Pro", "ar": "ريد ماجيك 10 برو", "fps": "120 FPS", "red_ads": 61, "x3_ads": 30, "red_gyro": 350, "x3_gyro": 255},
    {"slug": "redmagic-9-pro", "name": "RedMagic 9 Pro", "ar": "ريد ماجيك 9 برو", "fps": "120 FPS", "red_ads": 60, "x3_ads": 29, "red_gyro": 346, "x3_gyro": 252},
    {"slug": "asus-rog-phone-9", "name": "ASUS ROG Phone 9", "ar": "أسوس ROG Phone 9", "fps": "120 FPS", "red_ads": 61, "x3_ads": 30, "red_gyro": 348, "x3_gyro": 254},
    {"slug": "asus-rog-phone-8", "name": "ASUS ROG Phone 8", "ar": "أسوس ROG Phone 8", "fps": "120 FPS", "red_ads": 60, "x3_ads": 29, "red_gyro": 345, "x3_gyro": 250},
    {"slug": "samsung-s25-ultra", "name": "Samsung S25 Ultra", "ar": "سامسونج S25 ألترا", "fps": "120 FPS", "red_ads": 59, "x3_ads": 29, "red_gyro": 340, "x3_gyro": 248},
    {"slug": "samsung-s24-ultra", "name": "Samsung S24 Ultra", "ar": "سامسونج S24 ألترا", "fps": "120 FPS", "red_ads": 58, "x3_ads": 28, "red_gyro": 332, "x3_gyro": 242},
    {"slug": "samsung-s23-ultra", "name": "Samsung S23 Ultra", "ar": "سامسونج S23 ألترا", "fps": "120 FPS", "red_ads": 57, "x3_ads": 27, "red_gyro": 328, "x3_gyro": 238},
    {"slug": "samsung-a56", "name": "Samsung Galaxy A56", "ar": "سامسونج جالكسي A56", "fps": "60 FPS", "red_ads": 55, "x3_ads": 26, "red_gyro": 310, "x3_gyro": 228},
    {"slug": "samsung-a55", "name": "Samsung Galaxy A55", "ar": "سامسونج جالكسي A55", "fps": "60 FPS", "red_ads": 54, "x3_ads": 26, "red_gyro": 305, "x3_gyro": 225},
    {"slug": "samsung-a35", "name": "Samsung Galaxy A35", "ar": "سامسونج جالكسي A35", "fps": "60 FPS", "red_ads": 53, "x3_ads": 25, "red_gyro": 298, "x3_gyro": 218},
    {"slug": "poco-x7-pro", "name": "POCO X7 Pro", "ar": "بوكو X7 برو", "fps": "120 FPS", "red_ads": 58, "x3_ads": 28, "red_gyro": 336, "x3_gyro": 244},
    {"slug": "poco-x6-pro", "name": "POCO X6 Pro", "ar": "بوكو X6 برو", "fps": "90 FPS", "red_ads": 56, "x3_ads": 27, "red_gyro": 325, "x3_gyro": 238},
    {"slug": "poco-f6-pro", "name": "POCO F6 Pro", "ar": "بوكو F6 برو", "fps": "120 FPS", "red_ads": 59, "x3_ads": 28, "red_gyro": 338, "x3_gyro": 245},
    {"slug": "redmi-note-14-pro", "name": "Redmi Note 14 Pro", "ar": "ريدمي نوت 14 برو", "fps": "90 FPS", "red_ads": 55, "x3_ads": 26, "red_gyro": 312, "x3_gyro": 230},
    {"slug": "redmi-note-13-pro", "name": "Redmi Note 13 Pro", "ar": "ريدمي نوت 13 برو", "fps": "60 FPS", "red_ads": 53, "x3_ads": 25, "red_gyro": 300, "x3_gyro": 220},
    {"slug": "infinix-gt-20-pro", "name": "Infinix GT 20 Pro", "ar": "إنفينيكس GT 20 برو", "fps": "90 FPS", "red_ads": 56, "x3_ads": 27, "red_gyro": 322, "x3_gyro": 235},
]


def load_font(size, bold=False):
    candidates = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if bold
        else ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _wrap_text_px(draw, text, font, max_w, max_lines):
    words = str(text or "").split()
    if not words:
        return []
    lines = []
    cur = words[0]
    for w in words[1:]:
        test = cur + " " + w
        if draw.textbbox((0, 0), test, font=font)[2] <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    if len(lines) <= max_lines:
        return lines
    kept = lines[:max_lines]
    last = kept[-1]
    while last and draw.textbbox((0, 0), last + "...", font=font)[2] > max_w:
        parts = last.rsplit(" ", 1)
        if len(parts) == 1:
            last = last[:-1]
        else:
            last = parts[0]
    kept[-1] = (last.rstrip(" ,;:-") + "...") if last else "..."
    return kept


def _fit_single_line(draw, text, max_w, start_size, min_size=18, bold=True):
    txt = str(text or "").strip()
    for sz in range(start_size, min_size - 1, -2):
        font = load_font(sz, bold=bold)
        if draw.textbbox((0, 0), txt, font=font)[2] <= max_w:
            return txt, font
    font = load_font(min_size, bold=bold)
    words = txt.split()
    cur = ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textbbox((0, 0), test + "...", font=font)[2] <= max_w:
            cur = test
        else:
            break
    return (cur.rstrip(" ,;:-") + "...") if cur else txt[:24], font


def generate_pin_image(out_path, badge, headline, subline, cards):
    W, H = 1000, 1500
    BG = (11, 17, 32)
    CARD_BG = (22, 31, 48)
    CARD_BORDER = (51, 65, 85)
    PRIMARY = (245, 158, 11)
    PILL_BG = (42, 32, 12)
    PILL_TXT = (251, 191, 36)
    H1_COLOR = (255, 255, 255)
    SUB_COLOR = (148, 163, 184)
    VAL_COLOR = (255, 255, 255)
    NOTE_COLOR = (148, 163, 184)
    CTA_TXT_COLOR = (11, 17, 32)
    PALETTE = [(245, 158, 11), (16, 185, 129), (56, 189, 248)]
    CTA_TEXT = 'Free Pro Guides -> YallaPlayGuide.com'

    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Top accent bar
    draw.rectangle([(0, 0), (W, 20)], fill=PRIMARY)

    # Dynamic auto-sizing brand pill (never overflows border)
    badge_txt, f_pill = _fit_single_line(draw, str(badge).upper(), W - 220, start_size=26, min_size=18, bold=True)
    pb = draw.textbbox((0, 0), badge_txt, font=f_pill)
    pw, ph = pb[2] - pb[0], pb[3] - pb[1]
    pill_w = min(pw + 64, W - 160)
    pill_h = max(ph + 30, 58)
    draw.rounded_rectangle([(80, 68), (80 + pill_w, 68 + pill_h)], radius=pill_h // 2, fill=PILL_BG, outline=PRIMARY, width=3)
    draw.text((80 + (pill_w - pw) // 2, 68 + (pill_h - ph) // 2 - pb[1]), badge_txt, fill=PILL_TXT, font=f_pill)

    # Dynamic word-wrapped headline (auto-scales so full title fits cleanly)
    max_text_w = W - 160
    h1_lines, f_h1, line_h = [], load_font(56, bold=True), 68
    for sz in (62, 56, 50, 44):
        f_try = load_font(sz, bold=True)
        raw_words = _wrap_text_px(draw, headline, f_try, max_text_w, max_lines=10)
        if len(raw_words) <= 3:
            h1_lines, f_h1, line_h = raw_words, f_try, int(sz * 1.24)
            break
    else:
        f_h1 = load_font(44, bold=True)
        h1_lines = _wrap_text_px(draw, headline, f_h1, max_text_w, max_lines=4)
        line_h = 56

    y = 68 + pill_h + 38
    for line in h1_lines:
        draw.text((80, y), line, fill=H1_COLOR, font=f_h1)
        y += line_h

    # Clean word-wrapped subline (max 2 lines)
    f_sub = load_font(30, bold=False)
    y += 14
    for line in _wrap_text_px(draw, subline, f_sub, max_text_w, max_lines=2):
        draw.text((80, y), line, fill=SUB_COLOR, font=f_sub)
        y += 42

    # 3 Clean Data Cards with left accent strip
    cy = max(y + 40, 550)
    card_h = 212
    card_inner_w = W - 240
    for idx, (label, val, note) in enumerate(cards[:3]):
        accent = PALETTE[idx % len(PALETTE)]
        draw.rounded_rectangle([(80, cy), (W - 80, cy + card_h)], radius=26, fill=CARD_BG, outline=CARD_BORDER, width=2)
        draw.rounded_rectangle([(80, cy), (98, cy + card_h)], radius=8, fill=accent)
        lbl_txt, f_lbl = _fit_single_line(draw, label, card_inner_w, start_size=28, min_size=20, bold=True)
        val_txt, f_val = _fit_single_line(draw, val, card_inner_w, start_size=48, min_size=28, bold=True)
        note_txt, f_note = _fit_single_line(draw, note, card_inner_w, start_size=25, min_size=18, bold=False)
        draw.text((126, cy + 26), lbl_txt, fill=accent, font=f_lbl)
        draw.text((126, cy + 74), val_txt, fill=VAL_COLOR, font=f_val)
        draw.text((126, cy + 152), note_txt, fill=NOTE_COLOR, font=f_note)
        cy += card_h + 28

    # Bottom CTA pill (centered)
    draw.rounded_rectangle([(80, H - 170), (W - 80, H - 72)], radius=24, fill=PRIMARY)
    cta_fit, f_cta = _fit_single_line(draw, CTA_TEXT, W - 220, start_size=30, min_size=22, bold=True)
    bbox = draw.textbbox((0, 0), cta_fit, font=f_cta)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((W - tw) // 2, H - 121 - th // 2 - bbox[1]), cta_fit, fill=CTA_TXT_COLOR, font=f_cta)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)
    return out_path.stat().st_size



def load_codes():
    if CODES_FILE.exists():
        try:
            data = json.loads(CODES_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list) and data:
                return data
        except Exception:
            pass
    return DEFAULT_CODES


def head_extras(canonical_path, alt_ar_path, alt_en_path, schema_json=None, og_image=None):
    adsense_tag = (
        f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>'
        if ADSENSE_CLIENT
        else "<!-- AdSense script activates once ADSENSE_CLIENT is set -->"
    )
    og_img_tag = f'<meta property="og:image" content="{og_image}" />' if og_image else ""
    schema_tag = f'<script type="application/ld+json">{json.dumps(schema_json, ensure_ascii=False)}</script>' if schema_json else ""
    return f"""
  <link rel="canonical" href="{SITE_URL}{canonical_path}" />
  <link rel="alternate" hreflang="ar" href="{SITE_URL}{alt_ar_path}" />
  <link rel="alternate" hreflang="en" href="{SITE_URL}{alt_en_path}" />
  <link rel="alternate" hreflang="x-default" href="{SITE_URL}{alt_ar_path}" />
  <link rel="alternate" type="application/rss+xml" title="YallaPlayGuide RSS" href="{SITE_URL}/rss.xml" />
  {og_img_tag}
  {adsense_tag}
  {schema_tag}"""


def render_page(title, desc, body_html, lang="ar", canonical_path="/", alt_ar="/", alt_en="/en/", schema_json=None, og_image=None):
    direction = "rtl" if lang == "ar" else "ltr"
    is_ar = lang == "ar"
    nav_home = "/" if is_ar else "/en/"
    nav_codes = "/tools/codes.html" if is_ar else "/en/tools/codes.html"
    nav_sens = "/tools/sensitivity.html" if is_ar else "/en/tools/sensitivity.html"
    nav_calc = "/tools/topup-calc.html" if is_ar else "/en/tools/topup-calc.html"
    switch_href = alt_en if is_ar else alt_ar
    switch_label = "EN" if is_ar else "العربية"

    lbl_codes = "أكواد الاسترداد" if is_ar else "Redeem Codes"
    lbl_sens = "الحساسية" if is_ar else "Sensitivity"
    lbl_calc = "حاسبة الشحن" if is_ar else "Top-Up"
    sub_brand = "دليل ألعاب الشرق الأوسط" if is_ar else "MENA Mobile Gaming Hub"

    page = f"""<!DOCTYPE html>
<html lang="{lang}" dir="{direction}" class="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title)} | YallaPlayGuide</title>
  <meta name="description" content="{html.escape(desc)}" />
  <meta property="og:title" content="{html.escape(title)} | YallaPlayGuide" />
  <meta property="og:description" content="{html.escape(desc)}" />
  <meta property="og:type" content="website" />
  {head_extras(canonical_path, alt_ar, alt_en, schema_json, og_image)}
  <script src="https://cdn.tailwindcss.com/3.4.17"></script>
  <style>
    html, body {{ background-color: #090C12; color: #F1F5F9; overflow-x: hidden; }}
    .gold-grad {{ background: linear-gradient(135deg,#F6C85F,#D99B26 55%,#10B981); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
    .glass {{ background: rgba(9,12,18,0.9); backdrop-filter: blur(12px); }}
  </style>
</head>
<body class="font-sans antialiased min-h-screen flex flex-col">
  <header class="sticky top-0 z-30 glass border-b border-slate-800/80">
    <div class="max-w-5xl mx-auto px-4 h-16 flex items-center justify-between gap-2">
      <a href="{nav_home}" class="flex items-center gap-2">
        <span class="w-8 h-8 rounded-lg bg-gradient-to-br from-amber-400 to-emerald-500 flex items-center justify-center text-slate-950 font-black text-sm">YP</span>
        <span class="leading-tight">
          <span class="block font-black text-white text-sm sm:text-base">YallaPlayGuide</span>
          <span class="block text-[10px] text-amber-400 font-semibold">{sub_brand}</span>
        </span>
      </a>
      <nav class="flex items-center gap-1.5 sm:gap-3 text-xs font-bold text-slate-300">
        <a href="{nav_codes}" class="px-2.5 py-1.5 rounded-lg bg-emerald-500/15 border border-emerald-500/40 text-emerald-300">{lbl_codes}</a>
        <a href="{nav_sens}" class="px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-700 hover:border-amber-400 text-amber-300 hidden sm:inline">{lbl_sens}</a>
        <a href="{nav_calc}" class="px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-700 hover:border-emerald-400 text-slate-200 hidden md:inline">{lbl_calc}</a>
        <a href="{switch_href}" class="px-3 py-1.5 rounded-lg bg-amber-400 text-slate-950 font-extrabold">{switch_label}</a>
      </nav>
    </div>
  </header>

  <main class="max-w-5xl mx-auto px-4 py-7 flex-1 w-full">
    {body_html}
  </main>

  <footer class="border-t border-slate-800/80 bg-slate-950/80 mt-12">
    <div class="max-w-5xl mx-auto px-4 py-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-400">
      <div>© {datetime.date.today().year} YallaPlayGuide.com · MENA Gaming &amp; Tools</div>
      <div class="flex flex-wrap items-center gap-4 font-semibold">
        <a href="/rss.xml" class="hover:text-amber-400">RSS</a>
        <a href="{nav_codes}" class="hover:text-emerald-400">{lbl_codes}</a>
        <a href="{nav_sens}" class="hover:text-amber-400">{lbl_sens}</a>
        <a href="/about.html" class="hover:text-white">About</a>
        <a href="/privacy.html" class="hover:text-white">Privacy</a>
        <a href="/terms.html" class="hover:text-white">Terms</a>
        <a href="/disclaimer.html" class="hover:text-white">Disclosure</a>
        <a href="/contact.html" class="hover:text-white">Contact</a>
      </div>
    </div>
  </footer>
</body>
</html>"""
    return clean_html_links(page)


def device_page_html(d, lang="ar"):
    is_ar = lang == "ar"
    dname = d["ar"] if is_ar else d["name"]
    preset = f"PUBG Mobile | {d['name']} ({d['fps']}) | RedDot ADS:{d['red_ads']}% Gyro:{d['red_gyro']}% | 3x ADS:{d['x3_ads']}% Gyro:{d['x3_gyro']}% | Server: Middle East"
    return f"""
    <article class="max-w-3xl mx-auto">
      <div class="inline-block px-3 py-1 rounded-full bg-amber-400/15 border border-amber-400/30 text-amber-300 text-xs font-bold mb-3">
        {'إعدادات مخصصة لجهازك · 2026' if is_ar else 'DEVICE-SPECIFIC PRO PRESET · 2026'}
      </div>
      <h1 class="text-2xl sm:text-4xl font-black text-white leading-tight mb-3">
        {f'أفضل إعدادات حساسية ببجي موبايل لجهاز {dname} ({d["fps"]}) لتحكم أفضل بالارتداد 2026' if is_ar else f'Best PUBG Mobile Recoil-Control Sensitivity for {dname} ({d["fps"]}) — 2026'}
      </h1>
      <p class="text-sm sm:text-base text-slate-300 leading-relaxed mb-6">
        {f'تم ضبط هذه القيم خصيصاً لشاشة ومعدل إطارات {dname} ({d["fps"]}) لتقليل ارتداد سلاح M416 والسكوبات المتوسطة على سيرفر الشرق الأوسط.' if is_ar else f'Tuned specifically for {dname} ({d["fps"]}) touch sampling and recoil response on low-latency Middle East servers.'}
      </p>

      <div class="overflow-x-auto rounded-xl border border-slate-800 bg-slate-950 mb-6">
        <table class="w-full text-xs sm:text-sm">
          <thead class="bg-slate-900 text-amber-400">
            <tr>
              <th class="p-3 text-start">{'المنظار' if is_ar else 'Scope'}</th>
              <th class="p-3 text-start">Camera</th>
              <th class="p-3 text-start">ADS</th>
              <th class="p-3 text-start">Gyroscope</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-800">
            <tr><td class="p-3 font-bold text-white">Red Dot / Holo</td><td class="p-3 text-slate-300">{d['red_ads']-3}%</td><td class="p-3 text-amber-300 font-bold">{d['red_ads']}%</td><td class="p-3 text-emerald-400 font-bold">{d['red_gyro']}%</td></tr>
            <tr><td class="p-3 font-bold text-white">2x Scope</td><td class="p-3 text-slate-300">{d['red_ads']-18}%</td><td class="p-3 text-amber-300 font-bold">{d['red_ads']-16}%</td><td class="p-3 text-emerald-400 font-bold">{d['red_gyro']-45}%</td></tr>
            <tr><td class="p-3 font-bold text-white">3x Scope</td><td class="p-3 text-slate-300">{d['x3_ads']-2}%</td><td class="p-3 text-amber-300 font-bold">{d['x3_ads']}%</td><td class="p-3 text-emerald-400 font-bold">{d['x3_gyro']}%</td></tr>
            <tr><td class="p-3 font-bold text-white">4x Scope</td><td class="p-3 text-slate-300">{d['x3_ads']-8}%</td><td class="p-3 text-amber-300 font-bold">{d['x3_ads']-7}%</td><td class="p-3 text-emerald-400 font-bold">{d['x3_gyro']-50}%</td></tr>
            <tr><td class="p-3 font-bold text-white">6x (to 3x)</td><td class="p-3 text-slate-300">13%</td><td class="p-3 text-amber-300 font-bold">15%</td><td class="p-3 text-emerald-400 font-bold">120%</td></tr>
          </tbody>
        </table>
      </div>

      <div class="p-4 rounded-xl bg-slate-900 border border-emerald-500/30 flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-6">
        <code id="dev-preset" class="text-xs text-emerald-300 break-all" dir="ltr">{preset}</code>
        <button id="dev-copy" type="button" class="px-4 py-2 rounded-xl bg-amber-400 text-slate-950 font-extrabold text-xs shrink-0">{'نسخ الإعدادات' if is_ar else 'Copy Preset'}</button>
      </div>
      <div id="dev-msg" class="text-xs text-emerald-400 font-bold hidden mb-4">{'تم النسخ!' if is_ar else 'Copied!'}</div>

      <div class="p-5 rounded-2xl bg-slate-900 border border-slate-800 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
        <div>
          <div class="text-sm font-extrabold text-white">{'تريد تخصيص الحساسية لسلاح AKM أو 4 أصابع؟' if is_ar else 'Want custom AKM or 4-Finger Claw numbers?'}</div>
          <div class="text-xs text-slate-400 mt-1">{'جرب مولد الحساسية التفاعلي المجاني أو تحقق من أكواد الاسترداد.' if is_ar else 'Use our interactive generator or check the redeem codes.'}</div>
        </div>
        <div class="flex gap-2 shrink-0">
          <a href="{'/tools/sensitivity.html' if is_ar else '/en/tools/sensitivity.html'}" class="px-3.5 py-2 rounded-xl bg-amber-400 text-slate-950 font-extrabold text-xs">{'مولد الحساسية' if is_ar else 'Generator'}</a>
          <a href="{'/tools/codes.html' if is_ar else '/en/tools/codes.html'}" class="px-3.5 py-2 rounded-xl bg-emerald-400 text-slate-950 font-extrabold text-xs">{'أكواد الاسترداد' if is_ar else 'Codes'}</a>
        </div>
      </div>
    </article>
    <script>
      document.getElementById('dev-copy').addEventListener('click', () => {{
        if (navigator.clipboard) navigator.clipboard.writeText(document.getElementById('dev-preset').textContent);
        const m = document.getElementById('dev-msg'); m.classList.remove('hidden'); setTimeout(() => m.classList.add('hidden'), 1800);
      }});
    </script>"""


def codes_hub_html(codes, lang="ar"):
    is_ar = lang == "ar"
    # Badge shows when the codes list itself was last refreshed (data/codes.json),
    # not the build date: a rebuild must not claim codes were checked today.
    updated = max((str(c.get('updated','')) for c in codes), default='')
    cards_json = json.dumps(codes, ensure_ascii=False)
    return f"""
    <section class="max-w-4xl mx-auto">
      <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold mb-3">
        <span>{'آخر تحديث للقائمة:' if is_ar else 'Codes list updated:'} {updated}</span>
      </div>
      <h1 class="text-2xl sm:text-4xl font-black text-white mb-2">{'أكواد استرداد ألعاب الجوال للشرق الأوسط 2026' if is_ar else 'Middle East Mobile Game Redeem Codes (2026)'}</h1>
      <p class="text-sm text-slate-400 mb-6">{'بوابات الاسترداد الرسمية لببجي موبايل وفري فاير والنجاة في الصقيع، إضافة إلى أي أكواد يمكن التحقق منها من إعلانات الناشر. قد تنتهي الأكواد دون إشعار — تأكد عبر البوابة الرسمية قبل الاعتماد على أي كود.' if is_ar else 'Official redemption portals for PUBG Mobile, Free Fire, and Whiteout Survival, plus any codes we can verify from publisher announcements. Codes can expire without notice — confirm on the official portal before relying on one.'}</p>
      <div id="codes-list" class="space-y-3"></div>
      <div id="c-toast" class="fixed bottom-5 left-1/2 -translate-x-1/2 hidden px-4 py-2 rounded-xl bg-emerald-400 text-slate-950 font-extrabold text-xs shadow-xl">{'تم نسخ الكود!' if is_ar else 'Copied!'}</div>
    </section>
    <script>
      const CODES = {cards_json}, IS_AR = {'true' if is_ar else 'false'};
      document.getElementById('codes-list').innerHTML = CODES.map(c => `
        <div class="p-4 sm:p-5 rounded-2xl bg-slate-900 border border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div class="text-xs mb-1"><span class="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-400 font-bold">${{c.game}}</span></div>
            <div class="font-mono text-base sm:text-lg font-black text-amber-300" dir="ltr">${{c.code}}</div>
            <div class="text-xs text-slate-400 mt-1">${{IS_AR ? (c.reward_ar || c.reward_en) : (c.reward_en || c.reward_ar)}}</div>
          </div>
          <div class="flex items-center gap-2 shrink-0">
            <button type="button" data-copy="${{c.code}}" class="px-4 py-2 rounded-xl bg-amber-400 text-slate-950 font-extrabold text-xs">${{IS_AR ? 'نسخ الكود' : 'Copy Code'}}</button>
            ${{c.redeem_url ? `<a href="${{c.redeem_url}}" target="_blank" rel="noopener noreferrer" class="px-3.5 py-2 rounded-xl bg-slate-800 border border-slate-700 text-slate-200 font-bold text-xs">${{IS_AR ? 'بوابة الاسترداد' : 'Redeem'}}</a>` : ''}}
          </div>
        </div>`).join('');
      document.getElementById('codes-list').addEventListener('click', e => {{
        const b = e.target.closest('[data-copy]'); if (!b) return;
        if (navigator.clipboard) navigator.clipboard.writeText(b.getAttribute('data-copy'));
        const t = document.getElementById('c-toast'); t.classList.remove('hidden'); setTimeout(() => t.classList.add('hidden'), 1800);
      }});
    </script>"""


def sensitivity_tool_html(lang="ar"):
    is_ar = lang == "ar"
    return f"""
    <section class="max-w-3xl mx-auto">
      <h1 class="text-2xl sm:text-4xl font-black text-white mb-2">{'مولد إعدادات حساسية ببجي موبايل 2026' if is_ar else 'PUBG Mobile Recoil-Control Sensitivity Generator (2026)'}</h1>
      <p class="text-sm text-slate-400 mb-6">{'اختر معدل الإطارات وأسلوب اللعب للحصول على قيم ADS والجيروسكوب المخصصة لك.' if is_ar else 'Pick your FPS tier, control style, and weapon to generate tuned ADS & Gyroscope presets.'}</p>
      <div class="rounded-2xl bg-slate-900 border border-slate-800 p-5 space-y-4">
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <select id="s-fps" class="rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white"><option value="60">60 FPS</option><option value="90" selected>90 FPS</option><option value="120">120 FPS</option><option value="ipad">iPad</option></select>
          <select id="s-style" class="rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white"><option value="gyro" selected>Full Gyro</option><option value="claw">4-Finger Claw</option><option value="thumb">2-Thumb</option></select>
          <select id="s-gun" class="rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white"><option value="m416" selected>M416</option><option value="akm">AKM / Beryl</option><option value="ump">UMP45</option></select>
        </div>
        <div class="overflow-x-auto rounded-xl border border-slate-800 bg-slate-950">
          <table class="w-full text-xs sm:text-sm"><thead class="bg-slate-900 text-amber-400"><tr><th class="p-3 text-start">Scope</th><th class="p-3 text-start">Camera</th><th class="p-3 text-start">ADS</th><th class="p-3 text-start">Gyro</th></tr></thead><tbody id="s-tbody" class="divide-y divide-slate-800"></tbody></table>
        </div>
      </div>
    </section>
    <script>
      const BASE = {{ red:[55,58,320], x2:[36,38,280], x3:[26,28,235], x4:[18,20,185], x6:[13,15,120] }};
      function calcS() {{
        const fps = document.getElementById('s-fps').value, st = document.getElementById('s-style').value, g = document.getElementById('s-gun').value;
        const fm = fps==='120'?1.06:fps==='ipad'?0.88:fps==='60'?0.94:1, gm = g==='akm'?1.08:g==='ump'?0.95:1, am = st==='gyro'?0.92:st==='claw'?1.12:1;
        document.getElementById('s-tbody').innerHTML = [['Red Dot',BASE.red],['2x',BASE.x2],['3x',BASE.x3],['4x',BASE.x4],['6x',BASE.x6]].map(([l,[c,a,gy]]) =>
          `<tr><td class="p-3 font-bold text-white">${{l}}</td><td class="p-3">${{Math.round(c*fm)}}%</td><td class="p-3 text-amber-300 font-bold">${{Math.round(a*fm*gm*am)}}%</td><td class="p-3 text-emerald-400 font-bold">${{st==='gyro'?Math.round(gy*fm*gm)+'%':'OFF'}}</td></tr>`).join('');
      }}
      ['s-fps','s-style','s-gun'].forEach(id => document.getElementById(id).addEventListener('change', calcS)); calcS();
    </script>"""


def topup_calc_html(lang="ar"):
    is_ar = lang == "ar"
    return f"""
    <section class="max-w-3xl mx-auto">
      <h1 class="text-2xl sm:text-4xl font-black text-white mb-2">{'حاسبة شحن الألعاب للخليج (SAR / AED)' if is_ar else 'GCC Mobile Game Top-Up Calculator (SAR / AED)'}</h1>
      <p class="text-slate-400 text-xs sm:text-sm mt-2">{'الأسعار المعروضة تقديرية فقط، محسوبة من أسعار الدولار بأسعار صرف تقريبية، ولا تشمل الضرائب الإقليمية أو رسوم المتجر أو فروق قنوات الشراء؛ السعر النهائي يظهر عند الدفع في المتجر الرسمي.' if is_ar else 'Prices shown are estimates only, converted from USD pack prices at approximate exchange rates. They exclude regional taxes, store fees and channel price differences; the final price is shown at checkout in the official store.'}</p>
      <div class="rounded-2xl bg-slate-900 border border-slate-800 p-5 space-y-4 mt-4">
        <div class="grid grid-cols-2 gap-3">
          <select id="t-game" class="rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white"><option value="pubg">PUBG Mobile (UC)</option><option value="ff">Free Fire</option><option value="roblox">Roblox</option></select>
          <select id="t-cur" class="rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white"><option value="SAR">SAR</option><option value="AED">AED</option><option value="QAR">QAR</option><option value="USD">USD</option></select>
        </div>
        <div class="overflow-x-auto rounded-xl border border-slate-800 bg-slate-950"><table class="w-full text-xs sm:text-sm"><thead class="bg-slate-900 text-emerald-400"><tr><th class="p-3 text-start">Pack</th><th class="p-3 text-start">Local</th><th class="p-3 text-start">USD</th><th class="p-3 text-start">Units/$1</th></tr></thead><tbody id="t-tbody" class="divide-y divide-slate-800"></tbody></table></div>
      </div>
    </section>
    <script>
      const R={{SAR:3.75,AED:3.67,QAR:3.64,USD:1}}, P={{pubg:[[60,.99],[325,4.99],[660,9.99],[1800,24.99],[3850,49.99]],ff:[[100,.99],[310,2.99],[520,4.99],[1060,9.99]],roblox:[[80,.99],[400,4.99],[800,9.99],[1700,19.99]]}};
      function rT(){{const g=document.getElementById('t-game').value,c=document.getElementById('t-cur').value;document.getElementById('t-tbody').innerHTML=P[g].map(([q,u])=>`<tr><td class="p-3 font-bold text-white">${{q}}</td><td class="p-3 text-amber-300 font-bold">${{(u*R[c]).toFixed(2)}} ${{c}}</td><td class="p-3">$${{u}}</td><td class="p-3 text-emerald-400 font-bold">${{Math.round(q/u)}}</td></tr>`).join('');}}
      ['t-game','t-cur'].forEach(id=>document.getElementById(id).addEventListener('change',rT)); rT();
    </script>"""


def build_rss(items):
    now_rfc = email.utils.format_datetime(datetime.datetime.now(datetime.timezone.utc))
    item_xml = [
        f"    <item>\n      <title>{html.escape(it['title'])}</title>\n      <link>{clean_url(it['link'])}</link>\n      <guid isPermaLink=\"true\">{clean_url(it['link'])}</guid>\n      <pubDate>{it['pubDate']}</pubDate>\n      <description>{html.escape(it['desc'])}</description>\n      <enclosure url=\"{it['img_url']}\" length=\"{it['img_len']}\" type=\"image/png\" />\n      <media:content url=\"{it['img_url']}\" medium=\"image\" type=\"image/png\" width=\"1000\" height=\"1500\" />\n    </item>"
        for it in items
    ]
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">\n  <channel>\n'
        f"    <title>YallaPlayGuide — MENA Mobile Gaming Guides &amp; Sensitivity Presets</title>\n    <link>{SITE_URL}/</link>\n"
        f"    <description>PUBG Mobile recoil-control device sensitivity presets, redeem codes, and Middle East mobile gaming guides.</description>\n    <lastBuildDate>{now_rfc}</lastBuildDate>\n"
        + "\n".join(item_xml) + "\n  </channel>\n</rss>\n"
    )


def free_fire_dpi_html(lang="ar"):
    is_ar = lang == "ar"
    title = "مولد أفضل DPI وحساسية فري فاير هيدشوت 2026" if is_ar else "Free Fire Best DPI & One-Tap Headshot Sensitivity Generator (2026)"
    sub = "اختر نوع هاتفك والرام للحصول على إعدادات DPI وحجم زر ضرب مقترحة لتحسين الهيدشوت وتقليل اللاج حسب اتصالك." if is_ar else "Pick your phone brand and RAM to generate tuned DPI, headshot sensitivity, and fire-button size for 2026 Clash Squad & Ranked."
    lbl_brand = "الشركة المصنعة" if is_ar else "Phone Brand"
    lbl_ram = "حجم الرام (RAM)" if is_ar else "Device RAM"
    lbl_style = "أسلوب اللعب" if is_ar else "Playstyle"
    btn_copy = "نسخ إعدادات فري فاير" if is_ar else "Copy Free Fire Setup"
    btn_copied = "تم النسخ ✓" if is_ar else "Copied ✓"
    return f"""
    <section class="max-w-4xl mx-auto">
      <div class="mb-6">
        <span class="inline-block px-3 py-1 rounded-full bg-rose-500/15 text-rose-400 text-xs font-extrabold mb-3">{"أداة مجانية · Free Fire 2026" if is_ar else "FREE TOOL · FREE FIRE 2026"}</span>
        <h1 class="text-2xl sm:text-4xl font-extrabold text-white mb-3">{title}</h1>
        <p class="text-slate-300 text-sm sm:text-base">{sub}</p>
      </div>
      <div class="rounded-2xl bg-slate-900 border border-slate-800 p-5 sm:p-6 mb-6">
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
          <div>
            <label class="block text-xs font-bold text-slate-400 mb-1.5">{lbl_brand}</label>
            <select id="ffBrand" class="w-full rounded-xl bg-slate-950 border border-slate-700 text-white px-3 py-2.5 text-sm">
              <option value="samsung">Samsung Galaxy</option>
              <option value="xiaomi">Xiaomi / Redmi / POCO</option>
              <option value="iphone">iPhone / iPad (iOS)</option>
              <option value="infinix">Infinix / Tecno</option>
              <option value="oppo">OPPO / Realme / Vivo</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-bold text-slate-400 mb-1.5">{lbl_ram}</label>
            <select id="ffRam" class="w-full rounded-xl bg-slate-950 border border-slate-700 text-white px-3 py-2.5 text-sm">
              <option value="4">3GB – 4GB RAM</option>
              <option value="6" selected>6GB – 8GB RAM</option>
              <option value="12">12GB+ Flagship</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-bold text-slate-400 mb-1.5">{lbl_style}</label>
            <select id="ffStyle" class="w-full rounded-xl bg-slate-950 border border-slate-700 text-white px-3 py-2.5 text-sm">
              <option value="onetap">{"ون تاب هيدشوت (Desert Eagle / M1887)" if is_ar else "One-Tap Headshot (Desert Eagle / M1887)"}</option>
              <option value="smg">{"رش قريب (MP40 / UMP)" if is_ar else "Close-Range SMG Rush (MP40 / UMP)"}</option>
              <option value="balanced">{"متوازن (رانكد)" if is_ar else "Balanced Ranked Push"}</option>
            </select>
          </div>
        </div>
        <div id="ffOut" class="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-5"></div>
        <div class="flex flex-wrap gap-3">
          <button id="ffCopyBtn" type="button" class="px-5 py-2.5 rounded-xl bg-amber-400 hover:bg-amber-300 text-slate-950 font-extrabold text-sm">{btn_copy}</button>
          <a href="{"/tools/sensitivity.html" if is_ar else "/en/tools/sensitivity.html"}" class="px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-white font-bold text-sm">{"مولد حساسية ببجي ←" if is_ar else "PUBG Sensitivity Generator →"}</a>
        </div>
      </div>
      <div class="rounded-2xl bg-slate-900/70 border border-slate-800 p-5 text-sm text-slate-300 space-y-2">
        <h2 class="text-lg font-extrabold text-white">{"نصيحة أمان DPI لهواتف الأندرويد" if is_ar else "Safe Android DPI Tip"}</h2>
        <p>{"لا ترفع قيمة Minimum Width (DPI) في خيارات المطور فوق 620 على الهواتف المتوسطة حتى لا يتجمد النظام؛ ابدأ بالقيمة المقترحة أعلاه ثم اختبرها في ساحة التدريب 5 دقائق." if is_ar else "Avoid pushing Android Developer Options Minimum Width (DPI) above 620 on mid-range phones to prevent UI scaling glitches. Start with the tuned value above and test for 5 minutes in Training Grounds."}</p>
      </div>
    </section>
    <script>
    (function(){{
      const isAr = {str(is_ar).lower()};
      const brandB = {{ samsung: 510, xiaomi: 540, iphone: 0, infinix: 480, oppo: 500 }};
      const ramAdj = {{ "4": 40, "6": 20, "12": 0 }};
      let lastText = "";
      function calc(){{
        const b = document.getElementById("ffBrand").value;
        const r = document.getElementById("ffRam").value;
        const s = document.getElementById("ffStyle").value;
        const dpi = b === "iphone" ? (isAr ? "Cursor 120 (iOS)" : "Gliding Cursor 120") : (brandB[b] + ramAdj[r] + (s === "onetap" ? 30 : s === "smg" ? 15 : 0));
        const gen = s === "onetap" ? 196 : (s === "smg" ? 188 : 182);
        const red = s === "onetap" ? 184 : 176;
        const x2 = s === "balanced" ? 168 : 174;
        const x4 = s === "balanced" ? 155 : 162;
        const awm = 118;
        const fire = s === "onetap" ? "46%" : (s === "smg" ? "52%" : "50%");
        const items = [
          [isAr ? "أفضل DPI" : "Recommended DPI", dpi],
          [isAr ? "العام (General)" : "General", gen],
          [isAr ? "نقطة حمراء (Red Dot)" : "Red Dot", red],
          [isAr ? "سكوب 2x" : "2x Scope", x2],
          [isAr ? "سكوب 4x" : "4x Scope", x4],
          [isAr ? "قناصة (Sniper)" : "Sniper Scope", awm],
          [isAr ? "حجم زر الضرب" : "Fire Button Size", fire],
          [isAr ? "معدل الإطارات" : "Graphics / FPS", "High FPS"],
        ];
        document.getElementById("ffOut").innerHTML = items.map(([k,v]) =>
          `<div class="rounded-xl bg-slate-950 border border-slate-800 p-3.5"><div class="text-[11px] font-bold text-slate-400 mb-1">${{k}}</div><div class="text-xl font-extrabold text-amber-400">${{v}}</div></div>`
        ).join("");
        lastText = `Free Fire 2026 Setup (${{b.toUpperCase()}} ${{r}}GB ${{s}}): DPI=${{dpi}} | General=${{gen}} | RedDot=${{red}} | 2x=${{x2}} | 4x=${{x4}} | Sniper=${{awm}} | FireBtn=${{fire}} — YallaPlayGuide.com`;
      }}
      ["ffBrand","ffRam","ffStyle"].forEach(id => document.getElementById(id).addEventListener("change", calc));
      document.getElementById("ffCopyBtn").addEventListener("click", () => {{
        navigator.clipboard.writeText(lastText);
        const btn = document.getElementById("ffCopyBtn");
        btn.textContent = "{btn_copied}";
        setTimeout(() => btn.textContent = "{btn_copy}", 1800);
      }});
      calc();
    }})();
    </script>
    """


def build():
    articles = json.loads(DATA_FILE.read_text(encoding="utf-8")) if DATA_FILE.exists() else []
    codes = load_codes()
    for d in [DIST, DIST / "articles", DIST / "tools", DIST / "devices", DIST / "pins", DIST / "en", DIST / "en/articles", DIST / "en/tools", DIST / "en/devices"]:
        d.mkdir(parents=True, exist_ok=True)

    urls = [
        f"{SITE_URL}/", f"{SITE_URL}/en/",
        f"{SITE_URL}/tools/codes.html", f"{SITE_URL}/en/tools/codes.html",
        f"{SITE_URL}/tools/sensitivity.html", f"{SITE_URL}/en/tools/sensitivity.html",
        f"{SITE_URL}/tools/topup-calc.html", f"{SITE_URL}/en/tools/topup-calc.html",
        f"{SITE_URL}/tools/free-fire-dpi.html", f"{SITE_URL}/en/tools/free-fire-dpi.html",
        f"{SITE_URL}/about.html", f"{SITE_URL}/privacy.html", f"{SITE_URL}/terms.html", f"{SITE_URL}/disclaimer.html", f"{SITE_URL}/contact.html",
    ]
    rss_items = []
    now_dt = datetime.datetime.now(datetime.timezone.utc)

    # 3 Interactive Tools (AR + EN)
    (DIST / "tools/codes.html").write_text(render_page("أكواد استرداد ألعاب الجوال 2026", "بوابات الاسترداد الرسمية لببجي وفري فاير", codes_hub_html(codes, "ar"), "ar", "/tools/codes.html", "/tools/codes.html", "/en/tools/codes.html"), encoding="utf-8")
    (DIST / "en/tools/codes.html").write_text(render_page("Mobile Game Redeem Codes 2026", "Official PUBG Mobile & Free Fire redemption portals", codes_hub_html(codes, "en"), "en", "/en/tools/codes.html", "/tools/codes.html", "/en/tools/codes.html"), encoding="utf-8")
    (DIST / "tools/sensitivity.html").write_text(render_page("مولد حساسية ببجي موبايل 2026 بدون ارتداد — Sensitivity Generator", "أفضل كود وحاسبة حساسية ببجي موبايل 2026 بدون ارتداد لجهازك (جيروسكوب + ADS) لسيرفر الشرق الأوسط والسعودية", sensitivity_tool_html("ar"), "ar", "/tools/sensitivity.html", "/tools/sensitivity.html", "/en/tools/sensitivity.html"), encoding="utf-8")
    (DIST / "en/tools/sensitivity.html").write_text(render_page("PUBG Mobile Sensitivity Generator 2026", "PUBG Mobile ADS and Gyroscope recoil-control calculator", sensitivity_tool_html("en"), "en", "/en/tools/sensitivity.html", "/tools/sensitivity.html", "/en/tools/sensitivity.html"), encoding="utf-8")
    (DIST / "tools/topup-calc.html").write_text(render_page("حاسبة شحن ألعاب الخليج", "حاسبة شحن شدات ببجي بالريال والدرهم", topup_calc_html("ar"), "ar", "/tools/topup-calc.html", "/tools/topup-calc.html", "/en/tools/topup-calc.html"), encoding="utf-8")
    (DIST / "en/tools/topup-calc.html").write_text(render_page("GCC Game Top-Up Calculator", "Compare PUBG UC and Free Fire packs in SAR & AED", topup_calc_html("en"), "en", "/en/tools/topup-calc.html", "/tools/topup-calc.html", "/en/tools/topup-calc.html"), encoding="utf-8")
    ff_pin_url = f"{SITE_URL}/pins/free-fire-dpi.png"
    ff_img_len = generate_pin_image(
        DIST / "pins/free-fire-dpi.png",
        "YallaPlayGuide · Free Fire",
        "Best Free Fire One-Tap Headshot DPI & Sensitivity Generator (2026)",
        "Tuned DPI, Red Dot, General & Fire Button Size for Samsung, Xiaomi, POCO & iPhone",
        [
            ("One-Tap Headshot", "DPI 520 – 600", "Safe Android & iOS Gliding Cursor presets"),
            ("Sensitivity Tuning", "General 196 | Red Dot 184", "Drag-headshot setup for Clash Squad"),
            ("Free Tool", "YallaPlayGuide.com", "Arabic & English — 1-tap copy"),
        ],
    )
    (DIST / "tools/free-fire-dpi.html").write_text(render_page("أفضل DPI وحساسية فري فاير هيدشوت 2026", "مولد أفضل DPI لسرعة فري فاير وحساسية ون تاب هيدشوت لجميع الهواتف 2026", free_fire_dpi_html("ar"), "ar", "/tools/free-fire-dpi.html", "/tools/free-fire-dpi.html", "/en/tools/free-fire-dpi.html", og_image=ff_pin_url), encoding="utf-8")
    (DIST / "en/tools/free-fire-dpi.html").write_text(render_page("Best Free Fire DPI & Headshot Sensitivity Generator (2026)", "Calculate the safest Free Fire DPI, General/Red Dot sensitivity and fire button size for one-tap headshots.", free_fire_dpi_html("en"), "en", "/en/tools/free-fire-dpi.html", "/tools/free-fire-dpi.html", "/en/tools/free-fire-dpi.html", og_image=ff_pin_url), encoding="utf-8")
    rss_items.append({"title": "Best Free Fire DPI & One-Tap Headshot Sensitivity Generator (2026)", "link": f"{SITE_URL}/en/tools/free-fire-dpi.html", "pubDate": email.utils.format_datetime(now_dt), "desc": "Tuned Free Fire DPI & headshot sensitivity generator for Android and iOS players.", "img_url": ff_pin_url, "img_len": ff_img_len})

    # 10 Popular Devices x 2 Languages = 20 Programmatic SEO Pages + Pin PNGs
    for idx, dev in enumerate(DEVICES):
        ar_p = f"/devices/{dev['slug']}.html"
        en_p = f"/en/devices/{dev['slug']}.html"
        pin_url = f"{SITE_URL}/pins/{dev['slug']}.png"
        img_len = generate_pin_image(
            DIST / "pins" / f"{dev['slug']}.png",
            f"YallaPlayGuide · {dev['fps']}",
            f"PUBG Sensitivity: {dev['name']}",
            "M416 ADS & Full Gyroscope Recoil-Control Preset (2026)",
            [
                ("Red Dot / Holo", f"ADS {dev['red_ads']}% | Gyro {dev['red_gyro']}%", "Close-range tracking support"),
                ("3x Scope Spray", f"ADS {dev['x3_ads']}% | Gyro {dev['x3_gyro']}%", "Mid-range M416 recoil control"),
                ("Middle East Server", dev["fps"], "Copy full code at YallaPlayGuide.com"),
            ],
        )
        urls.extend([f"{SITE_URL}{ar_p}", f"{SITE_URL}{en_p}"])
        (DIST / f"devices/{dev['slug']}.html").write_text(render_page(f"حساسية ببجي {dev['ar']} ({dev['fps']})", f"أفضل إعدادات حساسية ببجي موبايل لجهاز {dev['ar']}", device_page_html(dev, "ar"), "ar", ar_p, ar_p, en_p, og_image=pin_url), encoding="utf-8")
        en_title = f"Best PUBG Mobile Sensitivity for {dev['name']} ({dev['fps']}) — 2026"
        en_desc = f"PUBG Mobile ADS & Gyroscope recoil-control preset tuned for {dev['name']} ({dev['fps']}) on Middle East servers."
        (DIST / f"en/devices/{dev['slug']}.html").write_text(render_page(en_title, en_desc, device_page_html(dev, "en"), "en", en_p, ar_p, en_p, og_image=pin_url), encoding="utf-8")
        rss_items.append({"title": en_title, "link": f"{SITE_URL}{en_p}", "pubDate": email.utils.format_datetime(now_dt - datetime.timedelta(hours=idx)), "desc": en_desc, "img_url": pin_url, "img_len": img_len})

    # Articles (Defensive parsing)
    for lang in ("ar", "en"):
        is_ar = lang == "ar"
        cards = []
        for a in articles:
            if not isinstance(a, dict):
                continue
            slug = str(a.get("id", "guide"))
            game = str(a.get("game", "Mobile Gaming"))
            date_s = str(a.get("date", datetime.date.today().isoformat()))
            title_obj = a.get("title", {})
            exc_obj = a.get("excerpt", {})
            intro_obj = a.get("intro", {})
            title = str(title_obj.get(lang, title_obj.get("en", "Guide")) if isinstance(title_obj, dict) else title_obj)
            excerpt = str(exc_obj.get(lang, exc_obj.get("en", "")) if isinstance(exc_obj, dict) else exc_obj)
            intro = str(intro_obj.get(lang, intro_obj.get("en", "")) if isinstance(intro_obj, dict) else intro_obj)

            ar_path, en_path = f"/articles/{slug}.html", f"/en/articles/{slug}.html"
            link = ar_path if is_ar else en_path
            urls.append(f"{SITE_URL}{link}")

            if lang == "en":
                pin_url = f"{SITE_URL}/pins/{slug}.png"
                img_len = generate_pin_image(DIST / "pins" / f"{slug}.png", f"YallaPlayGuide · {game}", title, excerpt, [("MENA Pro Guide", game, f"Updated {date_s}"), ("Free Tools Included", "Codes & Sensitivity", "Arabic & English bilingual hub"), ("Zero Login", "YallaPlayGuide.com", "Save for your next match")])
                rss_items.insert(0, {"title": title, "link": f"{SITE_URL}{en_path}", "pubDate": email.utils.format_datetime(now_dt), "desc": excerpt, "img_url": pin_url, "img_len": img_len})

            cards.append(f'<article class="rounded-2xl bg-slate-900 border border-slate-800 hover:border-amber-400/50 p-5 flex flex-col justify-between"><div><div class="flex justify-between text-[11px] mb-2"><span class="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-400 font-bold">{html.escape(game)}</span><span class="text-slate-500">{html.escape(date_s)}</span></div><h2 class="text-base sm:text-lg font-extrabold text-white mb-2"><a href="{link}" class="hover:text-amber-400">{html.escape(title)}</a></h2><p class="text-xs sm:text-sm text-slate-400">{html.escape(excerpt)}</p></div><a href="{link}" class="mt-4 text-xs font-extrabold text-amber-400">{"اقرأ الدليل الكامل ←" if is_ar else "Read Full Guide →"}</a></article>')

            sec_parts = []
            for s in a.get("sections", []):
                if isinstance(s, dict):
                    h, b = str(s.get(f"heading_{lang}") or s.get("heading") or ""), str(s.get(f"body_{lang}") or s.get("body") or "")
                elif isinstance(s, (list, tuple)) and len(s) >= 2:
                    h, b = str(s[0]), str(s[1])
                else:
                    h, b = "", str(s)
                if h:
                    sec_parts.append(f'<h2 class="text-lg sm:text-xl font-extrabold text-amber-400 mt-6 mb-2">{html.escape(h)}</h2>')
                if b:
                    sec_parts.append(f'<p class="text-sm sm:text-base text-slate-300 leading-relaxed">{html.escape(b)}</p>')

            faq_parts = []
            for f in a.get("faqs", []):
                if isinstance(f, dict):
                    q, ans = str(f.get(f"q_{lang}") or f.get("q") or ""), str(f.get(f"a_{lang}") or f.get("a") or "")
                else:
                    continue
                if q and ans:
                    faq_parts.append(f'<div class="p-4 rounded-xl bg-slate-900 border border-slate-800"><div class="font-bold text-white text-sm mb-1">{html.escape(q)}</div><div class="text-xs sm:text-sm text-slate-300">{html.escape(ans)}</div></div>')

            # Tactical comparison table (renders existing & new articles' table_headers / table_rows!)
            table_html = ""
            th_obj = a.get("table_headers", {})
            tr_obj = a.get("table_rows", {})
            t_headers = th_obj.get(lang, th_obj.get("en", [])) if isinstance(th_obj, dict) else (th_obj if isinstance(th_obj, list) else [])
            t_rows = tr_obj.get(lang, tr_obj.get("en", [])) if isinstance(tr_obj, dict) else (tr_obj if isinstance(tr_obj, list) else [])
            if t_headers and t_rows:
                th_cells = "".join(f'<th class="py-3 px-4 font-extrabold text-amber-300">{html.escape(str(h))}</th>' for h in t_headers)
                tr_lines = []
                for row in t_rows:
                    if isinstance(row, (list, tuple)):
                        tds = "".join(f'<td class="py-3 px-4 text-slate-200">{html.escape(str(cell))}</td>' for cell in row)
                        tr_lines.append(f'<tr class="border-t border-slate-800 hover:bg-slate-900/60">{tds}</tr>')
                if tr_lines:
                    table_html = f'<div class="my-6 overflow-x-auto rounded-2xl border border-amber-400/30 bg-slate-900/90 shadow-lg"><table class="w-full text-xs sm:text-sm text-start"><thead class="bg-slate-950/90"><tr>{th_cells}</tr></thead><tbody>{"".join(tr_lines)}</tbody></table></div>'

            # 1-Tap Copy Preset / Loadout Box
            preset_html = ""
            copy_preset = str(a.get("copy_preset", "") or "").strip()
            if copy_preset:
                copy_lbl = "نسخ الإعداد فوراً" if is_ar else "Copy Loadout"
                copied_lbl = "تم النسخ ✓" if is_ar else "Copied ✓"
                preset_title = "كود / إعداد سريع جاهز للنسخ" if is_ar else "Pro Preset / Quick Setup (1-Tap Copy)"
                safe_js_preset = json.dumps(copy_preset)
                preset_html = f"""
                <div class="my-6 rounded-2xl bg-gradient-to-r from-amber-500/15 via-slate-900 to-emerald-500/15 border border-amber-400/40 p-4 sm:p-5">
                  <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div>
                      <div class="text-[11px] font-extrabold text-amber-400 uppercase tracking-wider mb-1">{preset_title}</div>
                      <code class="text-xs sm:text-sm font-bold text-white break-all">{html.escape(copy_preset)}</code>
                    </div>
                    <button type="button" onclick='navigator.clipboard.writeText({safe_js_preset});this.textContent="{copied_lbl}";' class="px-4 py-2.5 rounded-xl bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs whitespace-nowrap shrink-0 transition-all">{copy_lbl}</button>
                  </div>
                </div>"""

            # Pro Tip Callout
            pro_tip_html = ""
            pt_obj = a.get("pro_tip", {})
            pt_txt = str(pt_obj.get(lang, pt_obj.get("en", "")) if isinstance(pt_obj, dict) else (pt_obj or "")).strip()
            if pt_txt:
                pt_hdr = "نصيحة المحترفين لسيرفر الشرق الأوسط" if is_ar else "MENA Pro Squad Tip"
                pro_tip_html = f'<div class="my-6 rounded-2xl bg-emerald-950/60 border border-emerald-400/40 p-4 sm:p-5"><div class="text-xs font-black text-emerald-300 uppercase mb-1">{pt_hdr}</div><p class="text-xs sm:text-sm text-slate-200 leading-relaxed">{html.escape(pt_txt)}</p></div>'

            # WhatsApp Viral Share + Quick Tools Bar
            wa_text = urllib.parse.quote(f"{title} - {SITE_URL}{link}")
            wa_lbl = "شارك الدليل مع سكوادك على واتساب" if is_ar else "Share with Your Squad on WhatsApp"
            tools_bar = f"""
            <div class="my-8 p-5 rounded-2xl bg-slate-900 border border-slate-800 space-y-4">
              <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div class="text-sm font-extrabold text-white">{'هل أفادك هذا الدليل؟ أرسله لفريقك الآن' if is_ar else 'Found this setup useful? Send it to your squad'}</div>
                <a href="https://wa.me/?text={wa_text}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center justify-center px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black text-xs whitespace-nowrap transition-all">{wa_lbl} →</a>
              </div>
              <div class="pt-3 border-t border-slate-800 flex flex-wrap gap-2">
                <a href="{'/tools/codes.html' if is_ar else '/en/tools/codes.html'}" class="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 hover:border-emerald-400 text-xs font-bold text-emerald-300">{'أكواد الاسترداد' if is_ar else 'Redeem Codes'}</a>
                <a href="{'/tools/sensitivity.html' if is_ar else '/en/tools/sensitivity.html'}" class="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 hover:border-amber-400 text-xs font-bold text-amber-300">{'مولد حساسية ببجي' if is_ar else 'PUBG Sensitivity Tool'}</a>
                <a href="{'/tools/topup-calc.html' if is_ar else '/en/tools/topup-calc.html'}" class="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 hover:border-sky-400 text-xs font-bold text-sky-300">{'حاسبة الشحن (SAR/AED)' if is_ar else 'SAR/AED Top-Up Calc'}</a>
              </div>
            </div>"""

            faq_title = "الأسئلة الشائعة" if is_ar else "Frequently Asked Questions"
            art_body = f'<article class="max-w-3xl mx-auto"><div class="text-xs text-emerald-400 font-bold mb-2">{html.escape(game)} · {html.escape(date_s)}</div><h1 class="text-2xl sm:text-4xl font-black text-white leading-tight mb-4">{html.escape(title)}</h1><p class="text-sm sm:text-base text-slate-300 leading-relaxed mb-5">{html.escape(intro)}</p>{preset_html}{table_html}{"".join(sec_parts)}{pro_tip_html}{tools_bar}<h3 class="text-lg font-extrabold text-white mt-8 mb-3">{faq_title}</h3><div class="space-y-3">{"".join(faq_parts)}</div></article>'
            (DIST / ("articles" if is_ar else "en/articles") / f"{slug}.html").write_text(render_page(title, excerpt, art_body, lang, link, ar_path, en_path), encoding="utf-8")

        dev_links = "".join(
            f'<a href="{"/devices/" if is_ar else "/en/devices/"}{d["slug"]}.html" class="p-3 rounded-xl bg-slate-900 border border-slate-800 hover:border-amber-400/60 flex items-center justify-between text-xs font-bold text-slate-200"><span>{d["ar"] if is_ar else d["name"]}</span><span class="text-emerald-400">{d["fps"]}</span></a>'
            for d in DEVICES
        )

        hero = f"""
        <section class="rounded-3xl bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900 border border-slate-800 p-6 sm:p-10 mb-8">
          <div class="inline-block px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold mb-3">{'تحديث تلقائي يومي · السعودية والإمارات 2026' if is_ar else 'Daily Updated · Saudi Arabia & UAE 2026'}</div>
          <h1 class="text-3xl sm:text-5xl font-black text-white leading-tight mb-3">{'دليلك الاحترافي لأقوى <span class="gold-grad">ألعاب الموبايل</span> في الشرق الأوسط' if is_ar else 'Your Pro Hub for <span class="gold-grad">Middle East Mobile</span> Gaming'}</h1>
          <p class="text-sm sm:text-base text-slate-300 max-w-2xl mb-6">{'أكواد الاسترداد، إعدادات حساسية ببجي لكل جهاز، حاسبة الشحن بالريال والدرهم، وأدلة عميقة للاعبي الخليج.' if is_ar else 'Redeem codes, device-specific PUBG sensitivity presets, SAR/AED top-up calculator, and deep MENA gaming guides.'}</p>
          <div class="flex flex-wrap gap-2.5">
            <a href="{'/tools/codes.html' if is_ar else '/en/tools/codes.html'}" class="px-5 py-3 rounded-xl bg-emerald-400 text-slate-950 font-extrabold text-xs sm:text-sm">{'أكواد الاسترداد' if is_ar else 'Redeem Codes'}</a>
            <a href="{'/tools/sensitivity.html' if is_ar else '/en/tools/sensitivity.html'}" class="px-5 py-3 rounded-xl bg-amber-400 text-slate-950 font-extrabold text-xs sm:text-sm">{'مولد الحساسية المجاني' if is_ar else 'Sensitivity Generator'}</a>
            <a href="{'/tools/free-fire-dpi.html' if is_ar else '/en/tools/free-fire-dpi.html'}" class="px-5 py-3 rounded-xl bg-rose-500 hover:bg-rose-400 text-white font-extrabold text-sm">{"🎯 مولد DPI فري فاير" if is_ar else "🎯 Free Fire DPI Tool"}</a>
            <a href="{'/tools/topup-calc.html' if is_ar else '/en/tools/topup-calc.html'}" class="px-5 py-3 rounded-xl bg-slate-800 border border-slate-700 text-slate-200 font-extrabold text-xs sm:text-sm">{'حاسبة الشحن (SAR/AED)' if is_ar else 'GCC Top-Up Calc'}</a>
          </div>
        </section>
        <section class="mb-9">
          <h2 class="text-lg sm:text-xl font-black text-white mb-4">{'أفضل حساسية ببجي موبايل حسب جهازك (2026)' if is_ar else 'Best PUBG Mobile Sensitivity by Device (2026)'}</h2>
          <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">{dev_links}</div>
        </section>
        <section>
          <h2 class="text-xl sm:text-2xl font-black text-white mb-5">{'أحدث الأدلة المتخصصة' if is_ar else 'Latest Deep-Dive Guides'}</h2>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-5">{"".join(cards)}</div>
        </section>"""

        (DIST / ("index.html" if is_ar else "en/index.html")).write_text(render_page("دليل ألعاب الشرق الأوسط وأكواد وأدوات اللاعبين" if is_ar else "Middle East Mobile Gaming Guides, Codes & Tools", "MENA mobile gaming guides and tools", hero, lang, "/" if is_ar else "/en/", "/", "/en/"), encoding="utf-8")

    legal = {
        "about.html": ("About YallaPlayGuide", "<h1 class='text-2xl font-black mb-4'>About YallaPlayGuide</h1><p class='text-slate-300'>Independent bilingual (Arabic &amp; English) mobile gaming portal for MENA gamers.</p>"),
        "privacy.html": ("Privacy Policy", """<h1 class='text-2xl font-black mb-4'>Privacy Policy</h1>
<p class='text-slate-400 text-sm mb-4'>Last updated: 30 December 2026</p>
<div class='text-slate-300 space-y-4 text-sm leading-relaxed'>
<p>YallaPlayGuide is an independent bilingual gaming-guide site. We do not require an account, and our tools (sensitivity, DPI and top-up calculators) run in your browser; the values you enter are not sent to us. Never enter a game password on this site — official redemption and top-ups happen only through the publisher's or store's own channels.</p>
<h2 class='text-lg font-bold text-white'>Information processed when you visit</h2>
<p>Our hosting and content-delivery providers may process your IP address, browser and device type, requested pages, referring pages and request times to deliver pages, prevent abuse and diagnose technical problems. If you email us, we use your address and message only to reply and to investigate corrections. We do not sell personal information.</p>
<h2 class='text-lg font-bold text-white'>Cookies and advertising</h2>
<p>Advertising is not currently enabled on this site. If and when advertising is switched on — for example if the site is approved for Google AdSense — Google and other third-party advertising vendors and ad networks may collect information about your visits to this and other websites (such as IP address, cookie and device identifiers, pages viewed and ad interactions) in order to serve, personalize and measure ads, and may place and read cookies, web beacons or similar identifiers on your browser or device as a result of ad serving on this site. See how Google uses information from sites that use its services at policies.google.com/technologies/partner-sites.</p>
<h2 class='text-lg font-bold text-white'>Your choices</h2>
<p>You can opt out of personalized advertising via Google Ad Settings (adssettings.google.com) and aboutads.info, and you can block or delete cookies in your browser settings; some features may then work less well. Where consent is required (for example in the EEA/UK), ads and related cookies will only be used with your consent.</p>
<h2 class='text-lg font-bold text-white'>External links</h2>
<p>Some links lead to official stores, accessory retailers or top-up providers, and some may be affiliate links. Those providers apply their own privacy policies to accounts, payments and orders; we never receive your store password or full payment-card details.</p>
<h2 class='text-lg font-bold text-white'>Your rights and contact</h2>
<p>Depending on your location, you may request access to, correction of, or deletion of personal information we hold. Contact: <strong>contact@yallaplayguide.com</strong>. We may update this policy and will change the date above when we do.</p>
</div>"""),
        "terms.html": ("Terms of Service", "<h1 class='text-2xl font-black mb-4'>Terms of Service</h1><p class='text-slate-300'>All guides and tools are for informational purposes. We strictly prohibit cheats or hacks.</p>"),
        "disclaimer.html": ("Affiliate Disclosure", "<h1 class='text-2xl font-black mb-4'>Affiliate Disclosure</h1><p class='text-slate-300'>Some links to official accessories or top-up stores may be affiliate links supporting our free tools.</p>"),
        "contact.html": ("Contact Us", "<h1 class='text-2xl font-black mb-4'>Contact Us</h1><p class='text-slate-300'>Contact: <strong>contact@yallaplayguide.com</strong>.</p>"),
    }
    for fname, (lt, lb) in legal.items():
        (DIST / fname).write_text(render_page(lt, lt, f"<div class='max-w-3xl mx-auto'>{lb}</div>", "en", f"/{fname}", f"/{fname}", f"/{fname}"), encoding="utf-8")

    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (DIST / "ads.txt").write_text("# Paste your Google AdSense pub-XXXXXXXXXXXXXXXX line here once approved\n", encoding="utf-8")
    (DIST / "rss.xml").write_text(build_rss(rss_items), encoding="utf-8")
    sitemap_items = "\n".join(f"  <url><loc>{clean_url(u)}</loc></url>" for u in sorted(set(urls)))
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n', encoding="utf-8")
    print(f"Built {len(DEVICES)*2} bilingual device pages + {len(articles)} guides + {len(rss_items)} Pin PNGs + rss.xml into dist/")


if __name__ == "__main__":
    build()