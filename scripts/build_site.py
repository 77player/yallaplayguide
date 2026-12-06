import datetime
import html
import json
from pathlib import Path

DATA_FILE = Path("data/articles.json")
CODES_FILE = Path("data/codes.json")
DIST = Path("dist")
SITE_URL = "https://yallaplayguide.com"
ADSENSE_CLIENT = ""  # 过审后填入 ca-pub-XXXXXXXXXXXXXXXX

DEFAULT_CODES = [
    {
        "game": "PUBG Mobile",
        "code": "CHECK-OFFICIAL-EVENTS",
        "reward_ar": "مكافآت الفعاليات الموسمية وصناديق UC المجانية عبر مركز الاسترداد الرسمي",
        "reward_en": "Seasonal event crates & free rewards via official PUBG Mobile Redemption Center",
        "status": "official",
        "redeem_url": "https://www.pubgmobile.com/redeem",
        "updated": "2026-12-06",
    },
    {
        "game": "Free Fire",
        "code": "REWARD-FF-MENA",
        "reward_ar": "سكنات وجواهر الفعاليات الأسبوعية عبر بوابة Garena الرسمية للشرق الأوسط",
        "reward_en": "Weekly skins & vouchers via official Garena Rewards Redemption Site",
        "status": "official",
        "redeem_url": "https://reward.ff.garena.com/",
        "updated": "2026-12-06",
    },
    {
        "game": "Whiteout Survival",
        "code": "WOS-GIFT-CENTER",
        "reward_ar": "تسريعات وموارد ومفاتيح أبطال عبر بوابة الهدايا الرسمية للعبة النجاة في الصقيع",
        "reward_en": "Speedups, gems & hero keys via official Whiteout Survival Gift Code Center",
        "status": "official",
        "redeem_url": "https://wos-giftcode.centurygame.com/",
        "updated": "2026-12-06",
    },
]


def load_codes():
    if CODES_FILE.exists():
        try:
            data = json.loads(CODES_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list) and data:
                return data
        except Exception:
            pass
    return DEFAULT_CODES


def head_extras(canonical_path, alt_ar_path, alt_en_path, schema_json=None):
    adsense_tag = (
        f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>'
        if ADSENSE_CLIENT
        else "<!-- AdSense script activates once ADSENSE_CLIENT is set -->"
    )
    schema_tag = (
        f'<script type="application/ld+json">{json.dumps(schema_json, ensure_ascii=False)}</script>'
        if schema_json
        else ""
    )
    return f"""
  <link rel="canonical" href="{SITE_URL}{canonical_path}" />
  <link rel="alternate" hreflang="ar" href="{SITE_URL}{alt_ar_path}" />
  <link rel="alternate" hreflang="en" href="{SITE_URL}{alt_en_path}" />
  <link rel="alternate" hreflang="x-default" href="{SITE_URL}{alt_ar_path}" />
  {adsense_tag}
  {schema_tag}"""


def render_page(title, desc, body_html, lang="ar", canonical_path="/", alt_ar="/", alt_en="/en/", schema_json=None):
    direction = "rtl" if lang == "ar" else "ltr"
    is_ar = lang == "ar"
    nav_home = "/" if is_ar else "/en/"
    nav_codes = "/tools/codes.html" if is_ar else "/en/tools/codes.html"
    nav_sens = "/tools/sensitivity.html" if is_ar else "/en/tools/sensitivity.html"
    nav_calc = "/tools/topup-calc.html" if is_ar else "/en/tools/topup-calc.html"
    switch_href = alt_en if is_ar else alt_ar
    switch_label = "EN" if is_ar else "العربية"

    lbl_guides = "الأدلة" if is_ar else "Guides"
    lbl_codes = "أكواد اليوم" if is_ar else "Redeem Codes"
    lbl_sens = "الحساسية" if is_ar else "Sensitivity"
    lbl_calc = "حاسبة الشحن" if is_ar else "Top-Up"
    sub_brand = "دليل ألعاب الشرق الأوسط" if is_ar else "MENA Mobile Gaming Hub"

    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{direction}" class="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title)} | YallaPlayGuide</title>
  <meta name="description" content="{html.escape(desc)}" />
  <meta property="og:title" content="{html.escape(title)} | YallaPlayGuide" />
  <meta property="og:description" content="{html.escape(desc)}" />
  <meta property="og:type" content="website" />
  {head_extras(canonical_path, alt_ar, alt_en, schema_json)}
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
        <a href="{nav_home}" class="hover:text-amber-400 hidden md:inline">{lbl_guides}</a>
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
        <a href="{nav_codes}" class="hover:text-emerald-400">{lbl_codes}</a>
        <a href="{nav_sens}" class="hover:text-amber-400">{lbl_sens}</a>
        <a href="{nav_calc}" class="hover:text-emerald-400">{lbl_calc}</a>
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


def codes_hub_html(codes, lang="ar"):
    is_ar = lang == "ar"
    today = datetime.date.today().isoformat()
    title = "أكواد استرداد الألعاب اليومية للشرق الأوسط 2026" if is_ar else "Daily Middle East Mobile Game Redeem Codes (2026)"
    sub = "تحديث تلقائي يومي لأحدث أكواد الهدايا الرسمية لببجي موبايل، فري فاير، والنجاة في الصقيع مع زر نسخ مباشر وروابط الاسترداد الرسمية." if is_ar else "Daily-updated gift & redeem code tracker for PUBG Mobile, Free Fire, and Whiteout Survival with 1-click copy and official redemption portals."
    cards_json = json.dumps(codes, ensure_ascii=False)
    return f"""
    <section class="max-w-4xl mx-auto">
      <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold mb-3">
        <span>{'آخر تحديث:' if is_ar else 'Last Checked:'} {today}</span>
      </div>
      <h1 class="text-2xl sm:text-4xl font-black text-white mb-2">{title}</h1>
      <p class="text-sm text-slate-400 mb-6">{sub}</p>

      <div class="flex flex-wrap gap-2 mb-5" id="code-filters">
        <button type="button" data-g="all" class="cf-btn px-3.5 py-2 rounded-xl bg-amber-400 text-slate-950 font-extrabold text-xs">{'الكل' if is_ar else 'All Games'}</button>
        <button type="button" data-g="PUBG Mobile" class="cf-btn px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-700 text-slate-300 font-bold text-xs">PUBG Mobile</button>
        <button type="button" data-g="Free Fire" class="cf-btn px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-700 text-slate-300 font-bold text-xs">Free Fire</button>
        <button type="button" data-g="Whiteout Survival" class="cf-btn px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-700 text-slate-300 font-bold text-xs">Whiteout Survival</button>
      </div>

      <div id="codes-list" class="space-y-3"></div>
      <div id="c-toast" class="fixed bottom-5 left-1/2 -translate-x-1/2 hidden px-4 py-2 rounded-xl bg-emerald-400 text-slate-950 font-extrabold text-xs shadow-xl">
        {'تم نسخ الكود بنجاح!' if is_ar else 'Code copied!'}
      </div>

      <div class="mt-8 p-5 rounded-2xl bg-slate-900 border border-slate-800 text-xs sm:text-sm text-slate-300 space-y-2">
        <h2 class="font-extrabold text-amber-400 text-base">{'كيف تستخدم الأكواد بأمان؟' if is_ar else 'How to Redeem Safely'}</h2>
        <p>{'1. انسخ الكود ثم افتح بوابة الاسترداد الرسمية فقط (لا تشارك كلمة مرور حسابك أبداً مع أي موقع غير رسمي).' if is_ar else '1. Copy the code and open only the official publisher redemption site (never share your password with third-party sites).'}</p>
        <p>{'2. الأكواد محدودة بوقت أو عدد استردادات في سيرفر الشرق الأوسط؛ احفظ هذه الصفحة في المفضلة للتحقق من التحديث اليومي.' if is_ar else '2. Codes are time-limited and region-sensitive; bookmark this page for daily checks.'}</p>
      </div>
    </section>
    <script>
      const CODES = {cards_json};
      const IS_AR = {'true' if is_ar else 'false'};
      let curGame = 'all';
      function renderCodes() {{
        const list = CODES.filter(c => curGame === 'all' || c.game === curGame);
        document.getElementById('codes-list').innerHTML = list.map(c => `
          <div class="p-4 sm:p-5 rounded-2xl bg-slate-900 border border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <div class="flex items-center gap-2 text-xs mb-1.5">
                <span class="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-400 font-bold">${{c.game}}</span>
                <span class="text-slate-500">${{c.updated || ''}}</span>
              </div>
              <div class="font-mono text-base sm:text-lg font-black text-amber-300 tracking-wider" dir="ltr">${{c.code}}</div>
              <div class="text-xs text-slate-400 mt-1">${{IS_AR ? (c.reward_ar || c.reward_en) : (c.reward_en || c.reward_ar)}}</div>
            </div>
            <div class="flex items-center gap-2 shrink-0">
              <button type="button" data-copy="${{c.code}}" class="px-4 py-2 rounded-xl bg-amber-400 text-slate-950 font-extrabold text-xs">${{IS_AR ? 'نسخ الكود' : 'Copy Code'}}</button>
              ${{c.redeem_url ? `<a href="${{c.redeem_url}}" target="_blank" rel="noopener noreferrer" class="px-3.5 py-2 rounded-xl bg-slate-800 border border-slate-700 text-slate-200 font-bold text-xs">${{IS_AR ? 'بوابة الاسترداد' : 'Redeem Portal'}}</a>` : ''}}
            </div>
          </div>`).join('');
      }}
      document.getElementById('code-filters').addEventListener('click', e => {{
        const b = e.target.closest('.cf-btn');
        if (!b) return;
        curGame = b.getAttribute('data-g');
        document.querySelectorAll('.cf-btn').forEach(x => x.className = 'cf-btn px-3.5 py-2 rounded-xl text-xs ' + (x === b ? 'bg-amber-400 text-slate-950 font-extrabold' : 'bg-slate-900 border border-slate-700 text-slate-300 font-bold'));
        renderCodes();
      }});
      document.getElementById('codes-list').addEventListener('click', e => {{
        const b = e.target.closest('[data-copy]');
        if (!b) return;
        const code = b.getAttribute('data-copy');
        if (navigator.clipboard) navigator.clipboard.writeText(code);
        const t = document.getElementById('c-toast');
        t.classList.remove('hidden');
        setTimeout(() => t.classList.add('hidden'), 1800);
      }});
      renderCodes();
    </script>"""


def sensitivity_tool_html(lang="ar"):
    is_ar = lang == "ar"
    title = "مولد إعدادات حساسية ببجي موبايل 2026 (بدون ارتداد)" if is_ar else "PUBG Mobile Zero-Recoil Sensitivity Generator (2026)"
    sub = "اختر نوع جهازك وأسلوب اللعب للحصول على قيم ADS والجيروسكوب المخصصة لك ونسخها بضغطة زر." if is_ar else "Pick your FPS tier, control style, and primary rifle to get tuned ADS & Gyroscope numbers with 1-click copy."
    return f"""
    <section class="max-w-3xl mx-auto">
      <div class="inline-block px-3 py-1 rounded-full bg-amber-400/15 border border-amber-400/30 text-amber-300 text-xs font-bold mb-3">
        {'أداة مجانية للاعبي الشرق الأوسط' if is_ar else 'FREE INTERACTIVE PRO TOOL'}
      </div>
      <h1 class="text-2xl sm:text-4xl font-black text-white mb-2">{title}</h1>
      <p class="text-sm text-slate-400 mb-6">{sub}</p>

      <div class="rounded-2xl bg-slate-900 border border-slate-800 p-5 space-y-4">
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1.5">{'معدل الإطارات (FPS)' if is_ar else 'Device FPS'}</label>
            <select id="s-fps" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white">
              <option value="60">60 FPS (Android / iPhone)</option>
              <option value="90" selected>90 FPS (Flagship)</option>
              <option value="120">120 FPS (Pro / Gaming Phone)</option>
              <option value="ipad">iPad / Tablet (90-120 FPS)</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1.5">{'أسلوب التحكم' if is_ar else 'Playstyle'}</label>
            <select id="s-style" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white">
              <option value="gyro" selected>{'جيروسكوب كامل (Full Gyro)' if is_ar else 'Full Gyroscope'}</option>
              <option value="claw">{'4 أصابع بدون جيروسكوب' if is_ar else '4-Finger Claw (No Gyro)'}</option>
              <option value="thumb">{'إصبعين (للمبتدئين)' if is_ar else '2-Thumb Casual'}</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1.5">{'السلاح الأساسي' if is_ar else 'Primary Weapon'}</label>
            <select id="s-gun" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white">
              <option value="m416" selected>M416 (5.56mm)</option>
              <option value="akm">AKM / Beryl (7.62mm)</option>
              <option value="ump">UMP45 / SMG</option>
            </select>
          </div>
        </div>

        <div class="overflow-x-auto rounded-xl border border-slate-800 bg-slate-950">
          <table class="w-full text-xs sm:text-sm">
            <thead class="bg-slate-900 text-amber-400">
              <tr>
                <th class="p-3 text-start">{'المنظار' if is_ar else 'Scope'}</th>
                <th class="p-3 text-start">Camera</th>
                <th class="p-3 text-start">ADS</th>
                <th class="p-3 text-start">Gyroscope</th>
              </tr>
            </thead>
            <tbody id="s-tbody" class="divide-y divide-slate-800"></tbody>
          </table>
        </div>

        <div class="p-4 rounded-xl bg-slate-950 border border-emerald-500/30 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <code id="s-summary" class="text-xs text-emerald-300 break-all" dir="ltr"></code>
          <button id="s-copy" type="button" class="px-4 py-2 rounded-xl bg-amber-400 text-slate-950 font-extrabold text-xs shrink-0">
            {'نسخ الإعدادات' if is_ar else 'Copy Preset'}
          </button>
        </div>
        <div id="s-msg" class="text-xs text-emerald-400 font-bold hidden">{'تم النسخ بنجاح!' if is_ar else 'Copied to clipboard!'}</div>
      </div>
    </section>
    <script>
      const BASE = {{ red: [55, 58, 320], x2: [36, 38, 280], x3: [26, 28, 235], x4: [18, 20, 185], x6: [13, 15, 120] }};
      function calcSens() {{
        const fps = document.getElementById('s-fps').value;
        const style = document.getElementById('s-style').value;
        const gun = document.getElementById('s-gun').value;
        const fpsMul = fps === '120' ? 1.06 : fps === 'ipad' ? 0.88 : fps === '60' ? 0.94 : 1.0;
        const gunMul = gun === 'akm' ? 1.08 : gun === 'ump' ? 0.95 : 1.0;
        const adsMul = style === 'gyro' ? 0.92 : style === 'claw' ? 1.12 : 1.0;
        const gyroOn = style === 'gyro';
        const rows = [['Red Dot / Holo', BASE.red], ['2x Scope', BASE.x2], ['3x Scope', BASE.x3], ['4x Scope', BASE.x4], ['6x (to 3x)', BASE.x6]];
        document.getElementById('s-tbody').innerHTML = rows.map(([label, [c, a, g]]) => {{
          const cv = Math.round(c * fpsMul);
          const av = Math.round(a * fpsMul * gunMul * adsMul);
          const gv = gyroOn ? Math.round(g * fpsMul * gunMul) + '%' : 'OFF';
          return `<tr><td class="p-3 font-bold text-white">${{label}}</td><td class="p-3 text-slate-300">${{cv}}%</td><td class="p-3 text-amber-300 font-bold">${{av}}%</td><td class="p-3 text-emerald-400 font-bold">${{gv}}</td></tr>`;
        }}).join('');
        document.getElementById('s-summary').textContent =
          `YallaPlayGuide | ${{fps}}FPS | ${{style.toUpperCase()}} | ${{gun.toUpperCase()}} | RedDot ADS:${{Math.round(58*fpsMul*gunMul*adsMul)}}% | 3x ADS:${{Math.round(28*fpsMul*gunMul*adsMul)}}%`;
      }}
      ['s-fps','s-style','s-gun'].forEach(id => document.getElementById(id).addEventListener('change', calcSens));
      document.getElementById('s-copy').addEventListener('click', () => {{
        if (navigator.clipboard) navigator.clipboard.writeText(document.getElementById('s-summary').textContent);
        const m = document.getElementById('s-msg');
        m.classList.remove('hidden');
        setTimeout(() => m.classList.add('hidden'), 2000);
      }});
      calcSens();
    </script>"""


def topup_calc_html(lang="ar"):
    is_ar = lang == "ar"
    title = "حاسبة شحن الألعاب والعملات للخليج (SAR / AED / USD)" if is_ar else "GCC Mobile Game Top-Up & Value Calculator (SAR / AED / USD)"
    sub = "احسب التكلفة الفعلية لباقات شدات ببجي وجواهر فري فاير وروبلوكس بعملتك المحلية واكتشف أفضل باقة من حيث القيمة." if is_ar else "Compare PUBG UC, Free Fire Diamonds, and Roblox Robux packs in SAR, AED, QAR, or USD to find the best value."
    return f"""
    <section class="max-w-3xl mx-auto">
      <div class="inline-block px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold mb-3">
        {'أداة حساب الشحن الذكي' if is_ar else 'SMART TOP-UP CALCULATOR'}
      </div>
      <h1 class="text-2xl sm:text-4xl font-black text-white mb-2">{title}</h1>
      <p class="text-sm text-slate-400 mb-6">{sub}</p>

      <div class="rounded-2xl bg-slate-900 border border-slate-800 p-5 space-y-4">
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1.5">{'اللعبة' if is_ar else 'Game'}</label>
            <select id="t-game" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white">
              <option value="pubg" selected>PUBG Mobile (UC)</option>
              <option value="ff">Free Fire (Diamonds)</option>
              <option value="roblox">Roblox (Robux)</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1.5">{'العملة المحلية' if is_ar else 'Currency'}</label>
            <select id="t-cur" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white">
              <option value="SAR" selected>SAR — ريال سعودي</option>
              <option value="AED">AED — درهم إماراتي</option>
              <option value="QAR">QAR — ريال قطري</option>
              <option value="USD">USD — US Dollar</option>
            </select>
          </div>
        </div>

        <div class="overflow-x-auto rounded-xl border border-slate-800 bg-slate-950">
          <table class="w-full text-xs sm:text-sm">
            <thead class="bg-slate-900 text-emerald-400">
              <tr>
                <th class="p-3 text-start">{'الباقة' if is_ar else 'Pack'}</th>
                <th class="p-3 text-start">{'السعر التقديري' if is_ar else 'Est. Local Price'}</th>
                <th class="p-3 text-start">{'السعر بالدولار' if is_ar else 'USD'}</th>
                <th class="p-3 text-start">{'الكمية لكل $1' if is_ar else 'Units / $1'}</th>
              </tr>
            </thead>
            <tbody id="t-tbody" class="divide-y divide-slate-800"></tbody>
          </table>
        </div>

        <p class="text-[11px] text-slate-500">
          {'ملاحظة: الأسعار تقديرية وقد تختلف حسب المتجر الرسمي والضرائب المحلية.' if is_ar else 'Note: Indicative reference rates; final checkout prices vary by official store and regional VAT.'}
        </p>
      </div>
    </section>
    <script>
      const RATES = {{ SAR: 3.75, AED: 3.67, QAR: 3.64, USD: 1.0 }};
      const PACKS = {{
        pubg: [[60, 0.99], [325, 4.99], [660, 9.99], [1800, 24.99], [3850, 49.99], [8100, 99.99]],
        ff: [[100, 0.99], [310, 2.99], [520, 4.99], [1060, 9.99], [2180, 19.99], [5600, 49.99]],
        roblox: [[80, 0.99], [400, 4.99], [800, 9.99], [1700, 19.99], [4500, 49.99]]
      }};
      function renderTopup() {{
        const g = document.getElementById('t-game').value;
        const c = document.getElementById('t-cur').value;
        const r = RATES[c];
        document.getElementById('t-tbody').innerHTML = PACKS[g].map(([qty, usd]) => {{
          const loc = (usd * r).toFixed(2);
          const perUsd = Math.round(qty / usd);
          return `<tr><td class="p-3 font-bold text-white">${{qty.toLocaleString()}}</td><td class="p-3 text-amber-300 font-bold">${{loc}} ${{c}}</td><td class="p-3 text-slate-300">$${{usd.toFixed(2)}}</td><td class="p-3 text-emerald-400 font-bold">${{perUsd}}</td></tr>`;
        }}).join('');
      }}
      ['t-game','t-cur'].forEach(id => document.getElementById(id).addEventListener('change', renderTopup));
      renderTopup();
    </script>"""


def build():
    articles = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    codes = load_codes()
    for d in [DIST, DIST / "articles", DIST / "tools", DIST / "en", DIST / "en/articles", DIST / "en/tools"]:
        d.mkdir(parents=True, exist_ok=True)

    urls = [
        f"{SITE_URL}/",
        f"{SITE_URL}/en/",
        f"{SITE_URL}/tools/codes.html",
        f"{SITE_URL}/en/tools/codes.html",
        f"{SITE_URL}/tools/sensitivity.html",
        f"{SITE_URL}/en/tools/sensitivity.html",
        f"{SITE_URL}/tools/topup-calc.html",
        f"{SITE_URL}/en/tools/topup-calc.html",
        f"{SITE_URL}/about.html",
        f"{SITE_URL}/privacy.html",
        f"{SITE_URL}/terms.html",
        f"{SITE_URL}/disclaimer.html",
        f"{SITE_URL}/contact.html",
    ]

    # Build 3 Interactive Bilingual Tools
    (DIST / "tools/codes.html").write_text(
        render_page("أكواد استرداد الألعاب اليومية 2026", "أحدث أكواد ببجي موبايل وفري فاير والنجاة في الصقيع اليوم", codes_hub_html(codes, "ar"), "ar", "/tools/codes.html", "/tools/codes.html", "/en/tools/codes.html"),
        encoding="utf-8",
    )
    (DIST / "en/tools/codes.html").write_text(
        render_page("Daily Mobile Game Redeem Codes 2026", "Updated PUBG Mobile, Free Fire & Whiteout Survival redeem codes", codes_hub_html(codes, "en"), "en", "/en/tools/codes.html", "/tools/codes.html", "/en/tools/codes.html"),
        encoding="utf-8",
    )
    (DIST / "tools/sensitivity.html").write_text(
        render_page("مولد حساسية ببجي موبايل 2026", "حاسبة حساسية ببجي موبايل بدون ارتداد", sensitivity_tool_html("ar"), "ar", "/tools/sensitivity.html", "/tools/sensitivity.html", "/en/tools/sensitivity.html"),
        encoding="utf-8",
    )
    (DIST / "en/tools/sensitivity.html").write_text(
        render_page("PUBG Mobile Sensitivity Generator 2026", "Zero-recoil PUBG Mobile ADS and Gyroscope calculator", sensitivity_tool_html("en"), "en", "/en/tools/sensitivity.html", "/tools/sensitivity.html", "/en/tools/sensitivity.html"),
        encoding="utf-8",
    )
    (DIST / "tools/topup-calc.html").write_text(
        render_page("حاسبة شحن ألعاب الخليج", "حاسبة شحن شدات ببجي وجواهر فري فاير بالريال والدرهم", topup_calc_html("ar"), "ar", "/tools/topup-calc.html", "/tools/topup-calc.html", "/en/tools/topup-calc.html"),
        encoding="utf-8",
    )
    (DIST / "en/tools/topup-calc.html").write_text(
        render_page("GCC Game Top-Up Calculator", "Compare PUBG UC and Free Fire Diamonds in SAR & AED", topup_calc_html("en"), "en", "/en/tools/topup-calc.html", "/tools/topup-calc.html", "/en/tools/topup-calc.html"),
        encoding="utf-8",
    )

    for lang in ("ar", "en"):
        is_ar = lang == "ar"
        cards = []
        for a in articles:
            slug = a["id"]
            ar_path = f"/articles/{slug}.html"
            en_path = f"/en/articles/{slug}.html"
            link = ar_path if is_ar else en_path
            urls.append(f"{SITE_URL}{link}")

            cards.append(f"""
            <article class="rounded-2xl bg-slate-900 border border-slate-800 hover:border-amber-400/50 p-5 flex flex-col justify-between transition-all">
              <div>
                <div class="flex items-center justify-between text-[11px] mb-2">
                  <span class="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-400 font-bold">{html.escape(a['game'])}</span>
                  <span class="text-slate-500">{html.escape(a['date'])}</span>
                </div>
                <h2 class="text-base sm:text-lg font-extrabold text-white leading-snug mb-2">
                  <a href="{link}" class="hover:text-amber-400">{html.escape(a['title'][lang])}</a>
                </h2>
                <p class="text-xs sm:text-sm text-slate-400 leading-relaxed">{html.escape(a['excerpt'][lang])}</p>
              </div>
              <a href="{link}" class="mt-4 inline-flex items-center gap-1 text-xs font-extrabold text-amber-400 hover:underline">
                {'اقرأ الدليل الكامل ←' if is_ar else 'Read Full Guide →'}
              </a>
            </article>""")

            table_html = ""
            if a.get("table_headers") and a.get("table_rows"):
                ths = "".join(f'<th class="p-3 text-start text-amber-400">{html.escape(h)}</th>' for h in a["table_headers"].get(lang, []))
                trs = "".join(
                    "<tr class='border-t border-slate-800'>"
                    + "".join(f'<td class="p-3 text-slate-300">{html.escape(str(c))}</td>' for c in row)
                    + "</tr>"
                    for row in a["table_rows"].get(lang, [])
                )
                if ths and trs:
                    table_html = f'<div class="my-6 overflow-x-auto rounded-xl border border-slate-800 bg-slate-950"><table class="w-full text-xs sm:text-sm"><thead class="bg-slate-900"><tr>{ths}</tr></thead><tbody>{trs}</tbody></table></div>'

            preset_html = ""
            if a.get("copy_preset"):
                preset_html = f"""
                <div class="my-5 p-4 rounded-xl bg-slate-900 border border-amber-400/30">
                  <div class="text-xs font-bold text-amber-400 mb-2">{'إعداد سريع جاهز للنسخ' if is_ar else 'Quick Pro Preset'}</div>
                  <code class="block text-xs text-emerald-300 bg-slate-950 p-3 rounded-lg overflow-x-auto" dir="ltr">{html.escape(a['copy_preset'])}</code>
                </div>"""

            sections_html = "".join(
                f'<h2 class="text-lg sm:text-xl font-extrabold text-amber-400 mt-6 mb-2">{html.escape(s[f"heading_{lang}"])}</h2>'
                f'<p class="text-sm sm:text-base text-slate-300 leading-relaxed">{html.escape(s[f"body_{lang}"])}</p>'
                for s in a.get("sections", [])
            )

            faqs = a.get("faqs", [])
            faqs_html = "".join(
                f'<div class="p-4 rounded-xl bg-slate-900 border border-slate-800">'
                f'<div class="font-bold text-white text-sm mb-1">{html.escape(f[f"q_{lang}"])}</div>'
                f'<div class="text-xs sm:text-sm text-slate-300 leading-relaxed">{html.escape(f[f"a_{lang}"])}</div></div>'
                for f in faqs
            )

            tool_cta = f"""
            <div class="my-7 p-5 rounded-2xl bg-slate-900 border border-emerald-500/30 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
              <div>
                <div class="text-sm font-extrabold text-white">{'أدوات مجانية محدثة يومياً' if is_ar else 'Free Daily-Updated Pro Tools'}</div>
                <div class="text-xs text-slate-400 mt-1">{'تحقق من أكواد اليوم، اضبط حساسية السكوب، أو قارن أسعار الشحن بالريال والدرهم.' if is_ar else 'Grab today’s redeem codes, tune zero-recoil sensitivity, or compare SAR/AED packs.'}</div>
              </div>
              <div class="flex flex-wrap gap-2 shrink-0">
                <a href="{'/tools/codes.html' if is_ar else '/en/tools/codes.html'}" class="px-3.5 py-2 rounded-xl bg-emerald-400 text-slate-950 font-extrabold text-xs">{'أكواد اليوم' if is_ar else 'Redeem Codes'}</a>
                <a href="{'/tools/sensitivity.html' if is_ar else '/en/tools/sensitivity.html'}" class="px-3.5 py-2 rounded-xl bg-amber-400 text-slate-950 font-extrabold text-xs">{'الحساسية' if is_ar else 'Sensitivity'}</a>
                <a href="{'/tools/topup-calc.html' if is_ar else '/en/tools/topup-calc.html'}" class="px-3.5 py-2 rounded-xl bg-slate-800 border border-slate-700 text-slate-200 font-extrabold text-xs">{'حاسبة الشحن' if is_ar else 'Top-Up'}</a>
              </div>
            </div>"""

            schema = {
                "@context": "https://schema.org",
                "@type": "Article",
                "headline": a["title"][lang],
                "datePublished": a["date"],
                "author": {"@type": "Organization", "name": "YallaPlayGuide"},
                "inLanguage": lang,
            }

            art_body = f"""
            <article class="max-w-3xl mx-auto">
              <div class="flex items-center gap-2 text-xs mb-3">
                <span class="px-2.5 py-1 rounded bg-emerald-500/15 text-emerald-400 font-bold">{html.escape(a['game'])}</span>
                <span class="text-slate-400">{html.escape(a['date'])}</span>
              </div>
              <h1 class="text-2xl sm:text-4xl font-black text-white leading-tight mb-4">{html.escape(a['title'][lang])}</h1>
              <p class="text-sm sm:text-base text-slate-300 leading-relaxed mb-5">{html.escape(a['intro'][lang])}</p>
              {table_html}
              {sections_html}
              {preset_html}
              {tool_cta}
              <section class="mt-8">
                <h3 class="text-lg font-extrabold text-white mb-3">{'الأسئلة الشائعة' if is_ar else 'Frequently Asked Questions'}</h3>
                <div class="space-y-3">{faqs_html}</div>
              </section>
            </article>"""

            out_path = DIST / ("articles" if is_ar else "en/articles") / f"{slug}.html"
            out_path.write_text(
                render_page(a["title"][lang], a["excerpt"][lang], art_body, lang, link, ar_path, en_path, schema),
                encoding="utf-8",
            )

        hero = f"""
        <section class="rounded-3xl bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900 border border-slate-800 p-6 sm:p-10 mb-8">
          <div class="inline-block px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold mb-3">
            {'تحديث تلقائي يومي · السعودية والإمارات 2026' if is_ar else 'Daily Updated · Saudi Arabia & UAE 2026'}
          </div>
          <h1 class="text-3xl sm:text-5xl font-black text-white leading-tight mb-3">
            {'دليلك الاحترافي لأقوى <span class="gold-grad">ألعاب الموبايل</span> في الشرق الأوسط' if is_ar else 'Your Pro Hub for <span class="gold-grad">Middle East Mobile</span> Gaming'}
          </h1>
          <p class="text-sm sm:text-base text-slate-300 max-w-2xl mb-6">
            {'أكواد الاسترداد اليومية، مولد حساسية ببجي موبايل، حاسبة الشحن بالريال والدرهم، وأدلة عميقة مصممة للاعبي الخليج.' if is_ar else 'Daily redeem codes, zero-recoil PUBG sensitivity generator, SAR/AED top-up calculator, and deep guides built for Gulf gamers.'}
          </p>
          <div class="flex flex-wrap gap-2.5">
            <a href="{'/tools/codes.html' if is_ar else '/en/tools/codes.html'}" class="px-5 py-3 rounded-xl bg-emerald-400 text-slate-950 font-extrabold text-xs sm:text-sm">
              {'أكواد الاسترداد اليومية' if is_ar else 'Daily Redeem Codes'}
            </a>
            <a href="{'/tools/sensitivity.html' if is_ar else '/en/tools/sensitivity.html'}" class="px-5 py-3 rounded-xl bg-amber-400 text-slate-950 font-extrabold text-xs sm:text-sm">
              {'مولد الحساسية المجاني' if is_ar else 'Sensitivity Generator'}
            </a>
            <a href="{'/tools/topup-calc.html' if is_ar else '/en/tools/topup-calc.html'}" class="px-5 py-3 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 font-extrabold text-xs sm:text-sm">
              {'حاسبة الشحن (SAR/AED)' if is_ar else 'GCC Top-Up Calc'}
            </a>
          </div>
        </section>
        <section>
          <h2 class="text-xl sm:text-2xl font-black text-white mb-5">{'أحدث الأدلة المتخصصة' if is_ar else 'Latest Deep-Dive Guides'}</h2>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-5">{"".join(cards)}</div>
        </section>"""

        idx_path = DIST / ("index.html" if is_ar else "en/index.html")
        idx_title = "دليل ألعاب الشرق الأوسط وأكواد وأدوات اللاعبين" if is_ar else "Middle East Mobile Gaming Guides, Codes & Tools"
        idx_path.write_text(
            render_page(idx_title, idx_title, hero, lang, "/" if is_ar else "/en/", "/", "/en/"),
            encoding="utf-8",
        )

    legal_docs = {
        "about.html": ("About YallaPlayGuide", "<h1 class='text-2xl font-black mb-4'>About YallaPlayGuide</h1><p class='text-slate-300 leading-relaxed'>YallaPlayGuide is an independent bilingual (Arabic &amp; English) mobile gaming publication and utility portal built for gamers across Saudi Arabia, the UAE, and the MENA region. We publish original strategy guides, daily redeem code updates, sensitivity calculators, and top-up comparison tools.</p>"),
        "privacy.html": ("Privacy Policy", "<h1 class='text-2xl font-black mb-4'>Privacy Policy</h1><p class='text-slate-300 leading-relaxed mb-3'>YallaPlayGuide respects visitor privacy. We use cookies and analytics to improve site performance and serve ads via Google AdSense.</p><p class='text-slate-300 leading-relaxed'>Third-party vendors, including Google, use cookies to serve ads based on prior visits to this website or other websites. Users may opt out of personalized advertising via Google Ad Settings.</p>"),
        "terms.html": ("Terms of Service", "<h1 class='text-2xl font-black mb-4'>Terms of Service</h1><p class='text-slate-300 leading-relaxed'>All guides, redeem code trackers, and calculators on YallaPlayGuide are provided for informational purposes. All game trademarks belong to their respective publishers. We strictly prohibit cheats or unauthorized game modifications.</p>"),
        "disclaimer.html": ("Affiliate & Editorial Disclosure", "<h1 class='text-2xl font-black mb-4'>Affiliate Disclosure</h1><p class='text-slate-300 leading-relaxed'>Some links on YallaPlayGuide may be affiliate links to official gaming accessories or authorized top-up partners. We may earn a small commission at no extra cost to you, supporting our free tools and guides.</p>"),
        "contact.html": ("Contact Us", "<h1 class='text-2xl font-black mb-4'>Contact Us</h1><p class='text-slate-300 leading-relaxed'>For editorial feedback, guide requests, or advertising inquiries, contact us at: <strong>contact@yallaplayguide.com</strong>.</p>"),
    }
    for fname, (ltitle, lbody) in legal_docs.items():
        (DIST / fname).write_text(
            render_page(ltitle, ltitle, f"<div class='max-w-3xl mx-auto'>{lbody}</div>", "en", f"/{fname}", f"/{fname}", f"/{fname}"),
            encoding="utf-8",
        )

    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (DIST / "ads.txt").write_text("# Paste your Google AdSense pub-XXXXXXXXXXXXXXXX line here once approved\n", encoding="utf-8")

    sitemap_items = "\n".join(f"  <url><loc>{u}</loc></url>" for u in sorted(set(urls)))
    (DIST / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n',
        encoding="utf-8",
    )
    print(f"Built {len(articles)} guides + 3 interactive bilingual tools (including Redeem Codes Hub) + 5 legal pages into dist/")


if __name__ == "__main__":
    build()