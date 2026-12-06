import datetime
import html
import json
from pathlib import Path

DATA_FILE = Path("data/articles.json")
DIST = Path("dist")
SITE_URL = "https://yallaplayguide.com"


def render_page(title, desc, body_html, lang="ar"):
    direction = "rtl" if lang == "ar" else "ltr"
    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{direction}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title)} | YallaPlayGuide</title>
  <meta name="description" content="{html.escape(desc)}" />
  <script src="https://cdn.tailwindcss.com/3.4.17"></script>
  <!-- 审核通过后，把 Google AdSense 自动广告脚本粘贴到下面 -->
</head>
<body class="bg-slate-950 text-slate-100 font-sans antialiased min-h-screen flex flex-col">
  <header class="border-b border-slate-800 bg-slate-950/90 sticky top-0 z-20">
    <div class="max-w-5xl mx-auto px-4 h-16 flex items-center justify-between">
      <a href="/" class="font-black text-lg text-amber-400">YallaPlayGuide · يلا بلاي جايد</a>
      <nav class="flex items-center gap-4 text-xs font-bold text-slate-300">
        <a href="/index.html" class="hover:text-amber-400">العربية</a>
        <a href="/en/index.html" class="hover:text-amber-400">English</a>
        <a href="/privacy.html" class="hover:text-amber-400">Privacy</a>
      </nav>
    </div>
  </header>
  <main class="max-w-5xl mx-auto px-4 py-8 flex-1 w-full">
    {body_html}
  </main>
  <footer class="border-t border-slate-800 py-6 text-center text-xs text-slate-500">
    © {datetime.date.today().year} YallaPlayGuide.com ·
    <a href="/about.html" class="underline">About</a> ·
    <a href="/privacy.html" class="underline">Privacy Policy</a> ·
    <a href="/contact.html" class="underline">Contact</a>
  </footer>
</body>
</html>"""


def build():
    articles = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    DIST.mkdir(parents=True, exist_ok=True)
    (DIST / "articles").mkdir(exist_ok=True)
    (DIST / "en").mkdir(exist_ok=True)
    (DIST / "en" / "articles").mkdir(exist_ok=True)

    urls = [f"{SITE_URL}/", f"{SITE_URL}/en/", f"{SITE_URL}/about.html", f"{SITE_URL}/privacy.html", f"{SITE_URL}/contact.html"]

    for lang in ("ar", "en"):
        cards = []
        for a in articles:
            slug = a["id"]
            link = f"/articles/{slug}.html" if lang == "ar" else f"/en/articles/{slug}.html"
            urls.append(f"{SITE_URL}{link}")
            cards.append(f"""
            <article class="rounded-2xl bg-slate-900 border border-slate-800 p-5 flex flex-col justify-between">
              <div>
                <div class="text-xs font-bold text-emerald-400 mb-1">{html.escape(a['game'])} · {a['date']}</div>
                <h2 class="text-lg font-extrabold text-white mb-2">
                  <a href="{link}" class="hover:text-amber-400">{html.escape(a['title'][lang])}</a>
                </h2>
                <p class="text-sm text-slate-400 leading-relaxed">{html.escape(a['excerpt'][lang])}</p>
              </div>
              <a href="{link}" class="mt-4 inline-block text-xs font-bold text-amber-400">
                {'اقرأ الدليل الكامل ←' if lang == 'ar' else 'Read Full Guide →'}
              </a>
            </article>""")

            sections_html = ""
            for s in a.get("sections", []):
                h = s[f"heading_{lang}"]
                b = s[f"body_{lang}"]
                sections_html += f'<h2 class="text-xl font-bold text-amber-400 mt-6 mb-2">{html.escape(h)}</h2><p class="text-slate-300 leading-relaxed">{html.escape(b)}</p>'

            faqs_html = ""
            for f in a.get("faqs", []):
                q = f[f"q_{lang}"]
                ans = f[f"a_{lang}"]
                faqs_html += f'<div class="p-4 rounded-xl bg-slate-900 border border-slate-800"><div class="font-bold text-white text-sm mb-1">{html.escape(q)}</div><div class="text-xs text-slate-300">{html.escape(ans)}</div></div>'

            art_body = f"""
            <div class="text-xs text-emerald-400 font-bold mb-2">{html.escape(a['game'])} · {a['date']}</div>
            <h1 class="text-2xl sm:text-3xl font-black text-white mb-4">{html.escape(a['title'][lang])}</h1>
            <p class="text-slate-300 leading-relaxed mb-6">{html.escape(a['intro'][lang])}</p>
            {sections_html}
            <h3 class="text-lg font-bold text-white mt-8 mb-3">FAQ</h3>
            <div class="space-y-3">{faqs_html}</div>
            """
            out_path = DIST / ("articles" if lang == "ar" else "en/articles") / f"{slug}.html"
            out_path.write_text(render_page(a["title"][lang], a["excerpt"][lang], art_body, lang), encoding="utf-8")

        heading = "دليل ألعاب الشرق الأوسط (تحديث تلقائي)" if lang == "ar" else "Middle East Mobile Gaming Guides"
        grid_html = f'<h1 class="text-3xl font-black text-white mb-6">{heading}</h1><div class="grid grid-cols-1 md:grid-cols-2 gap-5">{"".join(cards)}</div>'
        idx_path = DIST / ("index.html" if lang == "ar" else "en/index.html")
        idx_path.write_text(render_page(heading, heading, grid_html, lang), encoding="utf-8")

    # AdSense 合规静态页
    (DIST / "about.html").write_text(render_page("About Us", "About YallaPlayGuide", "<h1 class='text-2xl font-bold mb-4'>About YallaPlayGuide</h1><p class='text-slate-300'>Independent bilingual Arabic & English mobile gaming guide portal for MENA players.</p>", "en"), encoding="utf-8")
    (DIST / "privacy.html").write_text(render_page("Privacy Policy", "Privacy Policy", "<h1 class='text-2xl font-bold mb-4'>Privacy Policy</h1><p class='text-slate-300'>YallaPlayGuide uses cookies and Google AdSense to serve ads. Users may manage ad personalization via Google Ad Settings.</p>", "en"), encoding="utf-8")
    (DIST / "contact.html").write_text(render_page("Contact", "Contact YallaPlayGuide", "<h1 class='text-2xl font-bold mb-4'>Contact Us</h1><p class='text-slate-300'>Email: contact@yallaplayguide.com</p>", "en"), encoding="utf-8")

    # SEO & AdSense 基础文件
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (DIST / "ads.txt").write_text("# 将 Google AdSense 提供的 pub-XXXXXXXXXXXXXXXX 行粘贴到此处\n", encoding="utf-8")

    sitemap_items = "\n".join(f"  <url><loc>{u}</loc></url>" for u in sorted(set(urls)))
    (DIST / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n',
        encoding="utf-8",
    )
    print(f"Built {len(articles)} bilingual guides into dist/")


if __name__ == "__main__":
    build()
