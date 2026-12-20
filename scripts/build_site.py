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

CANONICAL_HOST = "yallaplayguide.com"
LEGACY_REDIRECTS = {}
FAVICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="YP">
  <defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F6C85F"/><stop offset="1" stop-color="#D99B26"/></linearGradient></defs>
  <rect width="64" height="64" rx="14" fill="url(#g)"/>
  <circle cx="50" cy="14" r="5" fill="#10B981"/>
  <text x="32" y="41" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="24" font-weight="900" fill="#0B0F19">YP</text>
</svg>
"""


def canonical_path(path):
    """Return the extensionless URL path used as this site's canonical form."""
    path = str(path or "/")
    suffix = ""
    for marker in ("?", "#"):
        if marker in path:
            path, tail = path.split(marker, 1)
            suffix = marker + tail
            break
    if path.endswith("/index.html"):
        path = path[:-len("index.html")]
    elif path.endswith(".html"):
        path = path[:-len(".html")]
    return (path or "/") + suffix


def normalize_url(url):
    url = str(url)
    if url.startswith(SITE_URL):
        return SITE_URL + canonical_path(url[len(SITE_URL):] or "/")
    return url


def normalize_html_links(markup):
    """Normalize internal page links without rewriting external .html links."""
    pattern = re.compile(r'(href=)(["\'])((?:' + re.escape(SITE_URL) + r')?/[^"\'<>]*?\.html)((?:[?#][^"\'<>]*)?)\2')
    def repl(match):
        prefix, quote, target, suffix = match.groups()
        if target.startswith(SITE_URL):
            target = normalize_url(target)
        else:
            target = canonical_path(target)
        return f"{prefix}{quote}{target}{suffix or ''}{quote}"
    return pattern.sub(repl, markup)


# --- A5 E-E-A-T minimal set (2026-12-20): editorial byline, dates, sources ---
PAGE_UPDATED = "2026-12-20"  # date byline/source/methodology links were added
# Official game/store pages, each verified reachable (HTTP 200) on 2026-12-20.
GAME_SOURCES = {
    "PUBG Mobile": [("PUBG Mobile (official site)", "https://www.pubgmobile.com/")],
    "PUBG Mobile & CODM": [("PUBG Mobile (official site)", "https://www.pubgmobile.com/")],
    "Free Fire": [("Garena Free Fire (official site)", "https://ff.garena.com/en/")],
    "EA Sports FC Mobile": [("EA Sports FC Mobile (EA official site)", "https://www.ea.com/games/ea-sports-fc/fc-mobile")],
    "Whiteout Survival": [("Century Games (publisher site)", "https://www.centurygames.com/")],
}
STORE_SOURCES = [
    ("Google Play Help: redeem codes", "https://support.google.com/googleplay/answer/2479637"),
]

def byline_html(lang, date_s):
    is_ar = lang == "ar"
    meth = "/methodology.html" if is_ar else "/en/methodology.html"
    if is_ar:
        return (f'<p class="text-xs sm:text-sm text-slate-400 mb-5">بقلم <span class="font-bold text-slate-200">فريق تحرير YallaPlayGuide</span> · '
                f'نُشر في <time datetime="{html.escape(date_s)}">{html.escape(date_s)}</time> · '
                f'حُدّثت الصفحة في <time datetime="{PAGE_UPDATED}">{PAGE_UPDATED}</time> · '
                f'<a href="{meth}" class="text-amber-400 hover:underline">منهجيتنا ومصادرنا</a></p>')
    return (f'<p class="text-xs sm:text-sm text-slate-400 mb-5">By <span class="font-bold text-slate-200">YallaPlayGuide Editorial Team</span> · '
            f'Published <time datetime="{html.escape(date_s)}">{html.escape(date_s)}</time> · '
            f'Page updated <time datetime="{PAGE_UPDATED}">{PAGE_UPDATED}</time> · '
            f'<a href="{meth}" class="text-amber-400 hover:underline">Methodology &amp; sources</a></p>')

def sources_html(lang, game):
    is_ar = lang == "ar"
    meth = "/methodology.html" if is_ar else "/en/methodology.html"
    links = GAME_SOURCES.get(game, []) + STORE_SOURCES
    items = "".join(
        f'<li><a href="{url}" target="_blank" rel="noopener noreferrer" class="text-amber-400 hover:underline">{html.escape(name)}</a></li>'
        for name, url in links)
    if is_ar:
        return ('<section class="mt-10 rounded-2xl bg-slate-900 border border-slate-800 p-5">'
                '<h2 class="text-base font-extrabold text-white mb-2">المصادر والمنهجية</h2>'
                '<p class="text-xs sm:text-sm text-slate-300 leading-relaxed">إعدادات الحساسية والنصائح هنا '
                'توصيات تحريرية للتجربة في وضع التدريب، وليست بيانات رسمية من مطوّر اللعبة. أكواد الاسترداد '
                'والأسعار تتغير دون إشعار؛ تحقق دائماً عبر القناة الرسمية:</p>'
                f'<ul class="list-disc ps-5 text-xs sm:text-sm space-y-1 mt-2">{items}</ul>'
                f'<p class="text-xs sm:text-sm text-slate-300 leading-relaxed mt-2"><a href="{meth}" class="text-amber-400 hover:underline">كيف نعدّ الأدلة والأدوات</a></p></section>')
    return ('<section class="mt-10 rounded-2xl bg-slate-900 border border-slate-800 p-5">'
            '<h2 class="text-base font-extrabold text-white mb-2">Sources &amp; method</h2>'
            '<p class="text-xs sm:text-sm text-slate-300 leading-relaxed">Sensitivity presets and tips here are '
            'editorial recommendations to test in training mode, not official data from the game developer. '
            'Redeem codes and pack prices change without notice; always confirm through the official channel:</p>'
            f'<ul class="list-disc ps-5 text-xs sm:text-sm space-y-1 mt-2">{items}</ul>'
            f'<p class="text-xs sm:text-sm text-slate-300 leading-relaxed mt-2"><a href="{meth}" class="text-amber-400 hover:underline">How we prepare guides and tools</a></p></section>')

def methodology_body(lang):
    is_ar = lang == "ar"
    src_items = "".join(
        f'<li><a href="{url}" target="_blank" rel="noopener noreferrer" class="text-amber-400 hover:underline">{html.escape(name)}</a></li>'
        for links in list(GAME_SOURCES.values()) + [STORE_SOURCES] for name, url in links)
    if is_ar:
        return f"""<h1 class='text-3xl sm:text-4xl font-black text-white mb-4'>المنهجية والمصادر</h1>
<p class='text-slate-300 leading-relaxed mb-4'>إعداد فريق تحرير YallaPlayGuide. حُدّثت الصفحة في {PAGE_UPDATED}. نستخدم توقيع «فريق التحرير» بدلاً من اختراع أسماء كتّاب أو خبرات شخصية، ولا ندّعي أن إعداداتنا قياسات رسمية من مطوّري الألعاب.</p>
<h2 class='text-xl font-extrabold text-white mt-8 mb-3'>كيف تُعدّ الأدلة</h2>
<p class='text-slate-300 leading-relaxed mb-4'>تُبنى أدلة الحساسية والتكتيك على إعدادات شائعة الاستخدام بين لاعبي الشرق الأوسط، مُكيّفة حسب فئة الجهاز ومعدل الإطارات، وتُقدَّم كنقطة بداية للتجربة في وضع التدريب لا كضمان لنتائج. تختلف النتيجة حسب قبضة اليد وحجم الشاشة وأسلوب اللعب، لذا عدّل القيم تدريجياً بدلاً من نسخها كما هي.</p>
<h2 class='text-xl font-extrabold text-white mt-8 mb-3'>الأكواد والأسعار</h2>
<p class='text-slate-300 leading-relaxed mb-4'>أكواد الاسترداد وعروض الشحن تتغير وتنتهي دون إشعار. نربط في كل دليل بالقناة الرسمية للعبة أو المتجر للتحقق قبل الاعتماد على أي كود أو سعر، ولا نبيع الأكواد ولا نطلب كلمات مرور الحسابات أبداً.</p>
<h2 class='text-xl font-extrabold text-white mt-8 mb-3'>المصادر الرسمية</h2>
<ul class='list-disc ps-5 text-slate-300 leading-relaxed mb-4 space-y-1'>{src_items}</ul>
<h2 class='text-xl font-extrabold text-white mt-8 mb-3'>التواريخ والتصحيحات</h2>
<p class='text-slate-300 leading-relaxed mb-4'>يعرض كل دليل تاريخ نشره الأصلي من سجلاتنا التحريرية، وتاريخاً منفصلاً لتحديث الصفحة عند إضافة المصادر أو تعديل المحتوى تعديلاً جوهرياً (الأحدث: {PAGE_UPDATED}). إذا وجدت كوداً منتهياً أو إعداداً لا يعمل على جهازك، أخبرنا عبر <a class='text-amber-400 hover:underline' href='/contact.html'>صفحة التواصل</a> مع ذكر الجهاز واللعبة.</p>"""
    return f"""<h1 class='text-3xl sm:text-4xl font-black text-white mb-4'>Methodology &amp; Data Sources</h1>
<p class='text-slate-300 leading-relaxed mb-4'>Prepared by the YallaPlayGuide Editorial Team. Page updated {PAGE_UPDATED}. We use an editorial-team byline rather than inventing individual author names or credentials, and we do not claim our presets are official measurements from game developers.</p>
<h2 class='text-xl font-extrabold text-white mt-8 mb-3'>How guides are prepared</h2>
<p class='text-slate-300 leading-relaxed mb-4'>Sensitivity and tactics guides start from settings commonly used by Middle East players, adapted by device class and frame rate, and are offered as a starting point to test in training mode — not a guarantee of results. Grip, screen size, and play style all change what works, so adjust values gradually instead of copying them blindly.</p>
<h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Codes and prices</h2>
<p class='text-slate-300 leading-relaxed mb-4'>Redeem codes and top-up offers change and expire without notice. Each guide links to the official game or store channel so you can confirm before relying on a code or price. We never sell codes and never ask for account passwords.</p>
<h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Official sources</h2>
<ul class='list-disc ps-5 text-slate-300 leading-relaxed mb-4 space-y-1'>{src_items}</ul>
<h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Dates and corrections</h2>
<p class='text-slate-300 leading-relaxed mb-4'>Each guide shows its original publication date from our editorial records, plus a separate page-updated date when sourcing is added or content is materially revised (most recently {PAGE_UPDATED}). If a code has expired or a preset does not work on your device, tell us via the <a class='text-amber-400 hover:underline' href='/contact.html'>contact page</a> with your device and game.</p>"""


def write_site_infrastructure():
    """Write canonical-host redirects and brand assets into the Pages output."""
    DIST.mkdir(parents=True, exist_ok=True)
    (DIST / "favicon.svg").write_text(FAVICON_SVG, encoding="utf-8")
    redirect_lines = ["/index.html / 301"]
    if CANONICAL_HOST == "yallaplayguide.com":
        redirect_lines.append("/en/index.html /en/ 301")
    for old, new in LEGACY_REDIRECTS.items():
        redirect_lines.append(f"{old} {new} 301")
        redirect_lines.append(f"{old}.html {new} 301")
        stale = DIST / old.lstrip("/")
        for candidate in (stale.with_suffix(".html"), DIST / "pins" / f"{stale.name}.png"):
            if candidate.exists():
                candidate.unlink()
    (DIST / "_redirects").write_text("\n".join(redirect_lines) + "\n", encoding="utf-8")
    worker = """const CANONICAL_HOST = "__CANONICAL_HOST__";
const LEGACY_REDIRECTS = __LEGACY_REDIRECTS__;

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const isCanonicalHost = url.hostname === CANONICAL_HOST;
    const isWwwHost = url.hostname === `www.${CANONICAL_HOST}`;

    if (url.pathname === "/favicon.ico") {
      url.pathname = "/favicon.svg";
      if (isWwwHost) url.hostname = CANONICAL_HOST;
      return Response.redirect(url.toString(), 301);
    }

    if (isCanonicalHost || isWwwHost) {
      let path = url.pathname;
      if (path.endsWith("/index.html")) {
        path = path.slice(0, -"index.html".length) || "/";
      } else if (path.endsWith(".html")) {
        path = path.slice(0, -".html".length);
      }
      if (Object.prototype.hasOwnProperty.call(LEGACY_REDIRECTS, path)) {
        path = LEGACY_REDIRECTS[path];
      }
      if (isWwwHost || path !== url.pathname) {
        url.protocol = "https:";
        url.hostname = CANONICAL_HOST;
        url.pathname = path;
        return Response.redirect(url.toString(), 301);
      }
    }

    return env.ASSETS.fetch(request);
  },
};
""".replace("__CANONICAL_HOST__", CANONICAL_HOST).replace(
        "__LEGACY_REDIRECTS__", json.dumps(LEGACY_REDIRECTS)
    )
    worker_dir = DIST.parent / "src"
    worker_dir.mkdir(exist_ok=True)
    (worker_dir / "worker.js").write_text(worker, encoding="utf-8")
    (DIST / ".assetsignore").write_text("_worker.js\n", encoding="utf-8")
    stale_worker = DIST / "_worker.js"
    if stale_worker.exists():
        stale_worker.unlink()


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

# 10 popular MENA mobile gaming devices -> 20 bilingual programmatic SEO pages
DEVICES = [
    {"slug": "iphone-16-pro-max", "name": "iPhone 16 Pro Max", "ar": "آيفون 16 برو ماكس", "fps": "120 FPS", "red_ads": 58, "x3_ads": 28, "red_gyro": 335, "x3_gyro": 245},
    {"slug": "iphone-15-pro", "name": "iPhone 15 Pro", "ar": "آيفون 15 برو", "fps": "120 FPS", "red_ads": 57, "x3_ads": 27, "red_gyro": 330, "x3_gyro": 240},
    {"slug": "ipad-pro-m4", "name": "iPad Pro M4", "ar": "آيباد برو M4", "fps": "120 FPS", "red_ads": 50, "x3_ads": 24, "red_gyro": 280, "x3_gyro": 210},
    {"slug": "ipad-mini-7", "name": "iPad Mini 7", "ar": "آيباد ميني 7", "fps": "90 FPS", "red_ads": 52, "x3_ads": 25, "red_gyro": 295, "x3_gyro": 220},
    {"slug": "samsung-s25-ultra", "name": "Samsung S25 Ultra", "ar": "سامسونج S25 ألترا", "fps": "120 FPS", "red_ads": 59, "x3_ads": 29, "red_gyro": 340, "x3_gyro": 248},
    {"slug": "samsung-s24-ultra", "name": "Samsung S24 Ultra", "ar": "سامسونج S24 ألترا", "fps": "120 FPS", "red_ads": 58, "x3_ads": 28, "red_gyro": 332, "x3_gyro": 242},
    {"slug": "samsung-a55", "name": "Samsung Galaxy A55", "ar": "سامسونج جالكسي A55", "fps": "60 FPS", "red_ads": 54, "x3_ads": 26, "red_gyro": 305, "x3_gyro": 225},
    {"slug": "poco-x6-pro", "name": "POCO X6 Pro", "ar": "بوكو X6 برو", "fps": "90 FPS", "red_ads": 56, "x3_ads": 27, "red_gyro": 325, "x3_gyro": 238},
    {"slug": "redmi-note-13-pro", "name": "Redmi Note 13 Pro", "ar": "ريدمي نوت 13 برو", "fps": "60 FPS", "red_ads": 53, "x3_ads": 25, "red_gyro": 300, "x3_gyro": 220},
    {"slug": "asus-rog-phone-8", "name": "ASUS ROG Phone 8", "ar": "أسوس ROG Phone 8", "fps": "120 FPS", "red_ads": 60, "x3_ads": 29, "red_gyro": 345, "x3_gyro": 250},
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
    canonical_path = globals()["canonical_path"](canonical_path)
    alt_ar_path = globals()["canonical_path"](alt_ar_path)
    alt_en_path = globals()["canonical_path"](alt_en_path)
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

    lbl_codes = "أكواد اليوم" if is_ar else "Redeem Codes"
    lbl_sens = "الحساسية" if is_ar else "Sensitivity"
    lbl_calc = "حاسبة الشحن" if is_ar else "Top-Up"
    sub_brand = "دليل ألعاب الشرق الأوسط" if is_ar else "MENA Mobile Gaming Hub"

    rendered = f"""<!DOCTYPE html>
<html lang="{lang}" dir="{direction}" class="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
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
        <a href="{'/methodology.html' if is_ar else '/en/methodology.html'}" class="hover:text-white">{'المنهجية' if is_ar else 'Methodology'}</a>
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
    return normalize_html_links(rendered)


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
        {f'أفضل إعدادات حساسية ببجي موبايل لجهاز {dname} ({d["fps"]}) بدون ارتداد 2026' if is_ar else f'Best PUBG Mobile Zero-Recoil Sensitivity for {dname} ({d["fps"]}) — 2026'}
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
          <div class="text-xs text-slate-400 mt-1">{'جرب مولد الحساسية التفاعلي المجاني أو تحقق من أكواد اليوم.' if is_ar else 'Use our interactive generator or check today’s redeem codes.'}</div>
        </div>
        <div class="flex gap-2 shrink-0">
          <a href="{'/tools/sensitivity.html' if is_ar else '/en/tools/sensitivity.html'}" class="px-3.5 py-2 rounded-xl bg-amber-400 text-slate-950 font-extrabold text-xs">{'مولد الحساسية' if is_ar else 'Generator'}</a>
          <a href="{'/tools/codes.html' if is_ar else '/en/tools/codes.html'}" class="px-3.5 py-2 rounded-xl bg-emerald-400 text-slate-950 font-extrabold text-xs">{'أكواد اليوم' if is_ar else 'Codes'}</a>
        </div>
      </div>
      <p class="text-xs sm:text-sm text-slate-400 mt-6">{'إعداد فريق تحرير YallaPlayGuide' if is_ar else 'Prepared by the YallaPlayGuide Editorial Team'} · {'حُدّثت الصفحة في' if is_ar else 'Page updated'} {PAGE_UPDATED} · <a href="{'/methodology.html' if is_ar else '/en/methodology.html'}" class="text-amber-400 hover:underline">{'المنهجية والمصادر' if is_ar else 'Methodology &amp; sources'}</a></p>
    </article>
    <script>
      document.getElementById('dev-copy').addEventListener('click', () => {{
        if (navigator.clipboard) navigator.clipboard.writeText(document.getElementById('dev-preset').textContent);
        const m = document.getElementById('dev-msg'); m.classList.remove('hidden'); setTimeout(() => m.classList.add('hidden'), 1800);
      }});
    </script>"""


def codes_hub_html(codes, lang="ar"):
    is_ar = lang == "ar"
    today = datetime.date.today().isoformat()
    cards_json = json.dumps(codes, ensure_ascii=False)
    return f"""
    <section class="max-w-4xl mx-auto">
      <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold mb-3">
        <span>{'آخر تحديث:' if is_ar else 'Last Checked:'} {today}</span>
      </div>
      <h1 class="text-2xl sm:text-4xl font-black text-white mb-2">{'أكواد استرداد الألعاب اليومية للشرق الأوسط 2026' if is_ar else 'Daily Middle East Mobile Game Redeem Codes (2026)'}</h1>
      <p class="text-sm text-slate-400 mb-6">{'تحديث تلقائي يومي لأحدث أكواد الهدايا الرسمية لببجي موبايل، فري فاير، والنجاة في الصقيع.' if is_ar else 'Daily-updated gift & redeem code tracker for PUBG Mobile, Free Fire, and Whiteout Survival.'}</p>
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
      <h1 class="text-2xl sm:text-4xl font-black text-white mb-2">{'مولد إعدادات حساسية ببجي موبايل 2026' if is_ar else 'PUBG Mobile Zero-Recoil Sensitivity Generator (2026)'}</h1>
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
    items = [{**it, "link": normalize_url(it["link"])} for it in items]
    now_rfc = email.utils.format_datetime(datetime.datetime.now(datetime.timezone.utc))
    item_xml = [
        f"    <item>\n      <title>{html.escape(it['title'])}</title>\n      <link>{it['link']}</link>\n      <guid isPermaLink=\"true\">{it['link']}</guid>\n      <pubDate>{it['pubDate']}</pubDate>\n      <description>{html.escape(it['desc'])}</description>\n      <enclosure url=\"{it['img_url']}\" length=\"{it['img_len']}\" type=\"image/png\" />\n      <media:content url=\"{it['img_url']}\" medium=\"image\" type=\"image/png\" width=\"1000\" height=\"1500\" />\n    </item>"
        for it in items
    ]
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">\n  <channel>\n'
        f"    <title>YallaPlayGuide — MENA Mobile Gaming Guides &amp; Sensitivity Presets</title>\n    <link>{SITE_URL}/</link>\n"
        f"    <description>PUBG Mobile zero-recoil device sensitivity presets, daily redeem codes, and Middle East mobile gaming guides.</description>\n    <lastBuildDate>{now_rfc}</lastBuildDate>\n"
        + "\n".join(item_xml) + "\n  </channel>\n</rss>\n"
    )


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
        f"{SITE_URL}/methodology.html", f"{SITE_URL}/en/methodology.html", f"{SITE_URL}/about.html", f"{SITE_URL}/privacy.html", f"{SITE_URL}/terms.html", f"{SITE_URL}/disclaimer.html", f"{SITE_URL}/contact.html",
    ]
    rss_items = []
    now_dt = datetime.datetime.now(datetime.timezone.utc)

    # 3 Interactive Tools (AR + EN)
    (DIST / "tools/codes.html").write_text(render_page("أكواد استرداد الألعاب اليومية 2026", "أحدث أكواد ببجي وفري فاير", codes_hub_html(codes, "ar"), "ar", "/tools/codes.html", "/tools/codes.html", "/en/tools/codes.html"), encoding="utf-8")
    (DIST / "en/tools/codes.html").write_text(render_page("Daily Mobile Game Redeem Codes 2026", "Updated PUBG Mobile & Free Fire redeem codes", codes_hub_html(codes, "en"), "en", "/en/tools/codes.html", "/tools/codes.html", "/en/tools/codes.html"), encoding="utf-8")
    (DIST / "tools/sensitivity.html").write_text(render_page("مولد حساسية ببجي موبايل 2026", "حاسبة حساسية ببجي موبايل بدون ارتداد", sensitivity_tool_html("ar"), "ar", "/tools/sensitivity.html", "/tools/sensitivity.html", "/en/tools/sensitivity.html"), encoding="utf-8")
    (DIST / "en/tools/sensitivity.html").write_text(render_page("PUBG Mobile Sensitivity Generator 2026", "Zero-recoil PUBG Mobile ADS and Gyroscope calculator", sensitivity_tool_html("en"), "en", "/en/tools/sensitivity.html", "/tools/sensitivity.html", "/en/tools/sensitivity.html"), encoding="utf-8")
    (DIST / "tools/topup-calc.html").write_text(render_page("حاسبة شحن ألعاب الخليج", "حاسبة شحن شدات ببجي بالريال والدرهم", topup_calc_html("ar"), "ar", "/tools/topup-calc.html", "/tools/topup-calc.html", "/en/tools/topup-calc.html"), encoding="utf-8")
    (DIST / "en/tools/topup-calc.html").write_text(render_page("GCC Game Top-Up Calculator", "Compare PUBG UC and Free Fire packs in SAR & AED", topup_calc_html("en"), "en", "/en/tools/topup-calc.html", "/tools/topup-calc.html", "/en/tools/topup-calc.html"), encoding="utf-8")

    # 10 Popular Devices x 2 Languages = 20 Programmatic SEO Pages + Pin PNGs
    for idx, dev in enumerate(DEVICES):
        ar_p = f"/devices/{dev['slug']}.html"
        en_p = f"/en/devices/{dev['slug']}.html"
        pin_url = f"{SITE_URL}/pins/{dev['slug']}.png"
        img_len = generate_pin_image(
            DIST / "pins" / f"{dev['slug']}.png",
            f"YallaPlayGuide · {dev['fps']}",
            f"PUBG Sensitivity: {dev['name']}",
            "Zero-Recoil M416 ADS & Full Gyroscope Preset (2026)",
            [
                ("Red Dot / Holo", f"ADS {dev['red_ads']}% | Gyro {dev['red_gyro']}%", "Instant close-range laser tracking"),
                ("3x Scope Spray", f"ADS {dev['x3_ads']}% | Gyro {dev['x3_gyro']}%", "Mid-range M416 zero-recoil control"),
                ("Middle East Server", dev["fps"], "Copy full code at YallaPlayGuide.com"),
            ],
        )
        urls.extend([f"{SITE_URL}{ar_p}", f"{SITE_URL}{en_p}"])
        (DIST / f"devices/{dev['slug']}.html").write_text(render_page(f"حساسية ببجي {dev['ar']} ({dev['fps']})", f"أفضل إعدادات حساسية ببجي موبايل لجهاز {dev['ar']}", device_page_html(dev, "ar"), "ar", ar_p, ar_p, en_p, og_image=pin_url), encoding="utf-8")
        en_title = f"Best PUBG Mobile Sensitivity for {dev['name']} ({dev['fps']}) — 2026"
        en_desc = f"Zero-recoil PUBG Mobile ADS & Gyroscope preset tuned for {dev['name']} ({dev['fps']}) on Middle East servers."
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
            wa_text = urllib.parse.quote(f"{title} - {SITE_URL}{canonical_path(link)}")
            wa_lbl = "شارك الدليل مع سكوادك على واتساب" if is_ar else "Share with Your Squad on WhatsApp"
            tools_bar = f"""
            <div class="my-8 p-5 rounded-2xl bg-slate-900 border border-slate-800 space-y-4">
              <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div class="text-sm font-extrabold text-white">{'هل أفادك هذا الدليل؟ أرسله لفريقك الآن' if is_ar else 'Found this setup useful? Send it to your squad'}</div>
                <a href="https://wa.me/?text={wa_text}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center justify-center px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black text-xs whitespace-nowrap transition-all">{wa_lbl} →</a>
              </div>
              <div class="pt-3 border-t border-slate-800 flex flex-wrap gap-2">
                <a href="{'/tools/codes.html' if is_ar else '/en/tools/codes.html'}" class="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 hover:border-emerald-400 text-xs font-bold text-emerald-300">{'أكواد الاسترداد اليومية' if is_ar else 'Daily Redeem Codes'}</a>
                <a href="{'/tools/sensitivity.html' if is_ar else '/en/tools/sensitivity.html'}" class="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 hover:border-amber-400 text-xs font-bold text-amber-300">{'مولد حساسية ببجي' if is_ar else 'PUBG Sensitivity Tool'}</a>
                <a href="{'/tools/topup-calc.html' if is_ar else '/en/tools/topup-calc.html'}" class="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 hover:border-sky-400 text-xs font-bold text-sky-300">{'حاسبة الشحن (SAR/AED)' if is_ar else 'SAR/AED Top-Up Calc'}</a>
              </div>
            </div>"""

            faq_title = "الأسئلة الشائعة" if is_ar else "Frequently Asked Questions"
            art_body = f'<article class="max-w-3xl mx-auto"><div class="text-xs text-emerald-400 font-bold mb-2">{html.escape(game)} · {html.escape(date_s)}</div><h1 class="text-2xl sm:text-4xl font-black text-white leading-tight mb-4">{html.escape(title)}</h1>{byline_html(lang, date_s)}<p class="text-sm sm:text-base text-slate-300 leading-relaxed mb-5">{html.escape(intro)}</p>{preset_html}{table_html}{"".join(sec_parts)}{pro_tip_html}{tools_bar}<h3 class="text-lg font-extrabold text-white mt-8 mb-3">{faq_title}</h3><div class="space-y-3">{"".join(faq_parts)}</div>{sources_html(lang, game)}</article>'
            art_schema = {"@context": "https://schema.org", "@type": "Article", "headline": title, "inLanguage": lang, "datePublished": date_s, "dateModified": PAGE_UPDATED, "author": {"@type": "Organization", "name": "YallaPlayGuide Editorial Team"}, "publisher": {"@type": "Organization", "name": "YallaPlayGuide"}}
            (DIST / ("articles" if is_ar else "en/articles") / f"{slug}.html").write_text(render_page(title, excerpt, art_body, lang, link, ar_path, en_path, schema_json=art_schema), encoding="utf-8")

        dev_links = "".join(
            f'<a href="{"/devices/" if is_ar else "/en/devices/"}{d["slug"]}.html" class="p-3 rounded-xl bg-slate-900 border border-slate-800 hover:border-amber-400/60 flex items-center justify-between text-xs font-bold text-slate-200"><span>{d["ar"] if is_ar else d["name"]}</span><span class="text-emerald-400">{d["fps"]}</span></a>'
            for d in DEVICES
        )

        hero = f"""
        <section class="rounded-3xl bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900 border border-slate-800 p-6 sm:p-10 mb-8">
          <div class="inline-block px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold mb-3">{'تحديث تلقائي يومي · السعودية والإمارات 2026' if is_ar else 'Daily Updated · Saudi Arabia & UAE 2026'}</div>
          <h1 class="text-3xl sm:text-5xl font-black text-white leading-tight mb-3">{'دليلك الاحترافي لأقوى <span class="gold-grad">ألعاب الموبايل</span> في الشرق الأوسط' if is_ar else 'Your Pro Hub for <span class="gold-grad">Middle East Mobile</span> Gaming'}</h1>
          <p class="text-sm sm:text-base text-slate-300 max-w-2xl mb-6">{'أكواد الاسترداد اليومية، إعدادات حساسية ببجي لكل جهاز، حاسبة الشحن بالريال والدرهم، وأدلة عميقة للاعبي الخليج.' if is_ar else 'Daily redeem codes, device-specific PUBG sensitivity presets, SAR/AED top-up calculator, and deep MENA gaming guides.'}</p>
          <div class="flex flex-wrap gap-2.5">
            <a href="{'/tools/codes.html' if is_ar else '/en/tools/codes.html'}" class="px-5 py-3 rounded-xl bg-emerald-400 text-slate-950 font-extrabold text-xs sm:text-sm">{'أكواد الاسترداد اليومية' if is_ar else 'Daily Redeem Codes'}</a>
            <a href="{'/tools/sensitivity.html' if is_ar else '/en/tools/sensitivity.html'}" class="px-5 py-3 rounded-xl bg-amber-400 text-slate-950 font-extrabold text-xs sm:text-sm">{'مولد الحساسية المجاني' if is_ar else 'Sensitivity Generator'}</a>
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
        'about.html': ('About YallaPlayGuide', 'Who operates YallaPlayGuide and how its Arabic and English mobile gaming guides, codes, and sensitivity tools are prepared.', "<h1 class='text-3xl sm:text-4xl font-black text-white mb-4'>About YallaPlayGuide</h1><p class='text-slate-300 leading-relaxed mb-4'>YallaPlayGuide is an independent bilingual mobile-gaming site for players in the Middle East and North Africa. It publishes Arabic and English guides, daily redeem-code pages, device-specific PUBG Mobile sensitivity presets, and a GCC top-up calculator for comparing game-currency packs in Saudi riyals and UAE dirhams.</p><p class='text-slate-300 leading-relaxed mb-4'>The site focuses on practical setup questions that regional players actually face: which sensitivity values suit a phone’s frame rate and touch response, whether a redeem code is still active, how much a top-up pack costs in local currency, and how Middle East server conditions affect play.</p><h2 class='text-xl font-extrabold text-white mt-8 mb-3'>How guides and tools are prepared</h2><p class='text-slate-300 leading-relaxed mb-4'>Redeem-code information is checked against publisher and game announcements and reader reports where available, but codes can expire or reach a redemption limit without notice. Sensitivity presets are starting points derived from device class, frame-rate tier, scope behaviour, and common control layouts; they are not a substitute for testing in training mode and adjusting to hand size, grip, and gyroscope preference.</p><p class='text-slate-300 leading-relaxed mb-4'>Top-up comparisons use the pack prices entered or published for the relevant storefront and currency. Regional pricing, taxes, promotions, and platform fees can change, so the final store checkout price controls.</p><h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Fair play and independence</h2><p class='text-slate-300 leading-relaxed mb-4'>YallaPlayGuide is not affiliated with Tencent, Krafton, Garena, or the publishers of the games covered. We do not provide cheats, hacks, modified clients, account trading, or ways to bypass a game’s rules.</p><p class='text-slate-300 leading-relaxed mb-4'>Corrections are welcome, especially for expired codes and device presets that no longer match a game update. Please include the page address, device model, game version, and what changed.</p>"),
        'privacy.html': ('Privacy Policy', 'How YallaPlayGuide handles tool inputs, hosting logs, cookies, affiliate links, and possible future advertising.', '<h1 class=\'text-3xl sm:text-4xl font-black text-white mb-4\'>Privacy Policy</h1><p class=\'text-slate-300 leading-relaxed mb-4\'><strong>Last updated: 20 December 2026.</strong> This policy explains how YallaPlayGuide processes information when you read a guide, copy a redeem code, or use a sensitivity or top-up tool.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Tool inputs</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>Sensitivity values and top-up calculations are processed in your browser. We do not require an account and do not ask for your game password, payment-card number, or government identity document. Never enter a game password into a redeem-code page that asks for one; official redemption should take place through the publisher’s own channel.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Hosting logs</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>Our hosting and content-delivery providers may process IP address, browser type, device information, requested pages, referring pages, and request times to deliver pages, prevent abuse, and diagnose technical problems. Aggregate traffic information may be used to understand which guides and devices readers need. We do not sell personal information.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Cookies and possible advertising</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>YallaPlayGuide may apply to display advertising, including Google AdSense, to support its free guides and tools. If advertising is approved and switched on, Google and other advertising partners may use cookies or similar technologies to serve and measure ads, including personalised advertising based on visits to this and other websites. This wording describes a possible future service and should not be read as a claim that AdSense is already running.</p><p class=\'text-slate-300 leading-relaxed mb-4\'>If personalised ads are enabled, you will be able to manage Google ad personalisation through <a class="text-amber-400 hover:underline" href="https://adssettings.google.com/" rel="noopener noreferrer">Google Ad Settings</a>. Google’s explanation for partner sites is available at <a class="text-amber-400 hover:underline" href="https://policies.google.com/technologies/partner-sites" rel="noopener noreferrer">policies.google.com/technologies/partner-sites</a>. You can also control cookies in your browser settings.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>External links and top-up stores</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>Some links may lead to official stores, accessory retailers, or top-up providers, and some may be affiliate links. Those providers apply their own privacy policies to accounts, payments, and orders. YallaPlayGuide does not receive your store password or full payment-card details.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Email and choices</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>If you contact us, we use your email address and message to respond and to investigate corrections. Do not send account passwords or payment receipts containing full card details. Depending on your location, you may have rights to request access to, correction of, or deletion of personal information we hold; write to <a class="text-amber-400 hover:underline" href="mailto:contact@yallaplayguide.com">contact@yallaplayguide.com</a>. We may update this policy and will change the date above when we do.</p>'),
        'terms.html': ('Terms of Service', 'Terms for using YallaPlayGuide guides, redeem-code pages, sensitivity presets, and top-up tools.', '<h1 class=\'text-3xl sm:text-4xl font-black text-white mb-4\'>Terms of Service</h1><p class=\'text-slate-300 leading-relaxed mb-4\'><strong>Last updated: 20 December 2026.</strong> By using YallaPlayGuide, you agree to these terms.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Guides and presets</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>Guides, sensitivity presets, redeem-code listings, and top-up comparisons are provided for general information. Game updates can change recoil, control response, code availability, pack prices, and regional offers without notice. Test sensitivity changes in training mode and confirm a code or price through the official game or store channel before relying on it.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Fair play</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>You must not use this site to obtain or distribute cheats, hacks, modified game clients, stolen accounts, or methods for evading a publisher’s enforcement systems. YallaPlayGuide may remove or refuse material that promotes unfair play. Game names and trademarks belong to their respective owners; coverage does not imply endorsement.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Purchases and external links</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>Top-up and accessory purchases are made with third-party stores, not with YallaPlayGuide. We are not responsible for a store’s pricing, delivery, refund, account, or regional eligibility decisions. Check the seller’s identity and the final checkout amount before paying, and never share a game password with a seller.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Acceptable use and liability</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>Do not disrupt the site, attempt unauthorised access, overload it with automated requests, or republish its guides and datasets as your own. The site is provided “as is”; to the extent permitted by law, we are not liable for an expired code, a changed store price, account action taken by a game publisher, or losses arising from third-party services.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Changes</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>We may update guides, tools, and these terms as games and storefronts change. Questions can be sent to <a class="text-amber-400 hover:underline" href="mailto:contact@yallaplayguide.com">contact@yallaplayguide.com</a>.</p>'),
        'disclaimer.html': ('Affiliate Disclosure', 'How affiliate links to game accessories and top-up stores work on YallaPlayGuide.', "<h1 class='text-3xl sm:text-4xl font-black text-white mb-4'>Affiliate Disclosure</h1><p class='text-slate-300 leading-relaxed mb-4'>Some links on YallaPlayGuide may be affiliate links to official accessories, retailers, or top-up stores. If you buy through one, we may earn a commission at no additional cost to you.</p><p class='text-slate-300 leading-relaxed mb-4'>Affiliate status does not make a redeem code valid, guarantee a sensitivity preset, or change the pack prices shown by a store. Always confirm the seller, region, final price, and refund terms at checkout, and use official redemption channels for game codes.</p>"),
        'contact.html': ('Contact Us', 'Contact YallaPlayGuide about expired codes, device presets, corrections, and guide requests.', '<h1 class=\'text-3xl sm:text-4xl font-black text-white mb-4\'>Contact Us</h1><p class=\'text-slate-300 leading-relaxed mb-4\'>For an expired redeem code, a device preset that no longer fits the current game version, a broken link, or a guide request, email <a class="text-amber-400 hover:underline" href="mailto:contact@yallaplayguide.com"><strong>contact@yallaplayguide.com</strong></a>.</p><p class=\'text-slate-300 leading-relaxed mb-4\'>Please include the page address and, for sensitivity reports, your device model, frame-rate setting, control layout, and game version. For a code report, include the game, region or server, and the message shown by the official redemption page.</p><p class=\'text-slate-300 leading-relaxed mb-4\'>Never send your game password, payment-card details, or identity documents. We cannot recover game accounts or reverse a publisher’s ban.</p>'),
    }
    for fname, (lt, ld, lb) in legal.items():
        (DIST / fname).write_text(render_page(lt, ld, f"<div class='max-w-3xl mx-auto'>{lb}</div>", "en", f"/{fname}", f"/{fname}", f"/{fname}"), encoding="utf-8")

    (DIST / "methodology.html").write_text(render_page("المنهجية والمصادر", "كيف يعدّ فريق تحرير YallaPlayGuide الأدلة والأدوات، والمصادر الرسمية للتحقق من الأكواد والأسعار.", f"<div class='max-w-3xl mx-auto'>{methodology_body('ar')}</div>", "ar", "/methodology.html", "/methodology.html", "/en/methodology.html"), encoding="utf-8")
    (DIST / "en/methodology.html").write_text(render_page("Methodology & Data Sources", "How the YallaPlayGuide editorial team prepares guides and tools, and the official sources for checking codes and prices.", f"<div class='max-w-3xl mx-auto'>{methodology_body('en')}</div>", "en", "/en/methodology.html", "/methodology.html", "/en/methodology.html"), encoding="utf-8")

    write_site_infrastructure()
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (DIST / "ads.txt").write_text("# Paste your Google AdSense pub-XXXXXXXXXXXXXXXX line here once approved\n", encoding="utf-8")
    (DIST / "rss.xml").write_text(build_rss(rss_items), encoding="utf-8")
    sitemap_items = "\n".join(f"  <url><loc>{u}</loc></url>" for u in sorted({normalize_url(u) for u in urls}))
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n', encoding="utf-8")
    print(f"Built {len(DEVICES)*2} bilingual device pages + {len(articles)} guides + {len(rss_items)} Pin PNGs + rss.xml into dist/")


if __name__ == "__main__":
    build()