#!/usr/bin/env python3
"""Caihe Tech content builder (no third-party dependencies).

Write a Markdown file in content/posts/, then run:  python3 build.py
Generates: guides/<slug>.html, guides/index.html, sitemap.xml, robots.txt,
llms.txt, feed.xml, and refreshes the "latest guides" block on index.html.
"""
import html, json, re, sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))
try:
    from thumbs import derive as _derive
except Exception:  # Pillow missing or script moved: fall back to originals
    _derive = lambda rel: None

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
POSTS = CONTENT / "posts"
OUT = ROOT / "guides"
SITE = json.loads((CONTENT / "site.json").read_text(encoding="utf-8"))
BASE = SITE["url"].rstrip("/")
REQUIRED = ["title", "slug", "description", "category", "date", "summary"]

# ---------------------------------------------------------------- markdown
def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", r'<img src="\2" alt="\1" loading="lazy">', t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*([^*]+)\*(?!\w)", r"<em>\1</em>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return t

def slugify(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")

def md_to_html(md):
    lines, out, i, toc = md.split("\n"), [], 0, []
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip():
            i += 1; continue
        m = re.match(r"^(#{2,4})\s+(.*)$", ln)
        if m:
            lvl, txt = len(m.group(1)), m.group(2).strip()
            hid = slugify(txt)
            if lvl == 2: toc.append((hid, txt))
            out.append(f'<h{lvl} id="{hid}">{inline(txt)}</h{lvl}>'); i += 1; continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            rows = [r for r in rows if not all(re.match(r"^:?-{2,}:?$", c) for c in r)]
            h = "".join(f"<th>{inline(c)}</th>" for c in rows[0])
            b = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
            out.append(f'<div class="tbl"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'); continue
        if re.match(r"^\s*([-*]|\d+\.)\s+", ln):
            tag = "ol" if re.match(r"^\s*\d+\.", ln) else "ul"; items = []
            while i < len(lines) and re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]):
                items.append(re.sub(r"^\s*([-*]|\d+\.)\s+", "", lines[i])); i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>"); continue
        if ln.startswith(":::cards"):
            cls = "vgrid v2" if ln.strip() == ":::cards2" else "vgrid"
            i += 1; cards = []
            while i < len(lines) and not lines[i].strip().startswith(":::"):
                row = [c.strip() for c in lines[i].split("|")]
                if len(row) >= 3 and row[0]:
                    src, ttl, cap = row[0], row[1], " | ".join(row[2:])
                    cards.append(
                        f'<figure class="vcard"><img src="{e(src)}" alt="{e(ttl)}" class="zoomable" loading="lazy">'
                        f'<figcaption><strong>{inline(ttl)}</strong><span>{inline(cap)}</span></figcaption></figure>'
                    )
                i += 1
            if i < len(lines): i += 1
            if cards: out.append(f'<div class="{cls}">' + "".join(cards) + "</div>")
            continue
        if ln.startswith(">"):
            q = []
            while i < len(lines) and lines[i].startswith(">"):
                q.append(lines[i][1:].strip()); i += 1
            out.append(f'<aside class="tip">{inline(" ".join(q))}</aside>'); continue
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{2,4}\s|\||>|\s*([-*]|\d+\.)\s)", lines[i]):
            para.append(lines[i].strip()); i += 1
        out.append(f"<p>{inline(' '.join(para))}</p>")
    return "\n".join(out), toc

def parse_post(path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    if not m: sys.exit(f"[error] {path.name}: missing front matter (--- ... ---)")
    meta = {}
    for ln in m.group(1).split("\n"):
        if ":" in ln:
            k, v = ln.split(":", 1); meta[k.strip()] = v.strip().strip('"')
    miss = [k for k in REQUIRED if not meta.get(k)]
    if miss: sys.exit(f"[error] {path.name}: missing fields {miss}")
    if meta["category"] not in SITE["categories"]:
        sys.exit(f"[error] {path.name}: category must be one of {list(SITE['categories'])}")
    if meta.get("draft", "").lower() == "true": return None
    body = m.group(2)
    faq = []
    fm = re.search(r"^## FAQ\s*$(.*?)(?=^## |\Z)", body, re.S | re.M)
    if fm:
        for q, a in re.findall(r"^### (.+?)\n(.*?)(?=^### |\Z)", fm.group(1), re.S | re.M):
            faq.append((q.strip(), " ".join(a.split())))
    meta["html"], meta["toc"] = md_to_html(body)
    meta["faq"] = faq
    meta["updated"] = meta.get("updated") or meta["date"]
    meta["url"] = f"/guides/{meta['slug']}.html"
    meta["words"] = len(re.findall(r"\w+", body))
    return meta

# ---------------------------------------------------------------- layout
CSS = """:root{--g:#00b894;--gd:#00916f;--ink:#1f2a2e;--mut:#5f6b70;--bg:#f5f7f8;--line:#e3e7e9}
*{box-sizing:border-box}body{margin:0;font-family:Inter,sans-serif;color:var(--ink);line-height:1.7;background:#fff}
h1,h2,h3,h4{font-family:Oswald,sans-serif;line-height:1.2}a{color:inherit;text-decoration:none}img{max-width:100%;display:block}
.wrap{max-width:1180px;margin:0 auto;padding:0 20px}
.top{background:var(--ink);color:#cfd8dc;font-size:13px}.top .wrap{display:flex;gap:20px;justify-content:flex-end;padding:7px 20px}
header{position:sticky;top:0;z-index:50;background:#fff;border-bottom:1px solid var(--line)}header .wrap{display:flex;align-items:center;justify-content:space-between;height:68px}
.logo{font-family:Oswald;font-size:24px;font-weight:700}.logo span{color:var(--g)}nav a{margin-left:24px;font-weight:500;font-size:15px}nav a:hover{color:var(--g)}
.btn{display:inline-block;background:var(--g);color:#fff!important;padding:11px 22px;border-radius:6px;font-weight:600}.btn:hover{background:var(--gd)}
.crumb{font-size:13px;color:var(--mut);padding:18px 0 0}.crumb a{color:var(--gd)}
.post{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:48px;padding:10px 0 60px}
.post h1{font-size:42px;margin:.3em 0}.meta{color:var(--mut);font-size:14px;display:flex;gap:16px;flex-wrap:wrap;border-bottom:1px solid var(--line);padding-bottom:16px}
.meta b{color:var(--g);text-transform:uppercase;font-size:12px;letter-spacing:1px}
.answer{background:#f0faf7;border-left:4px solid var(--g);border-radius:8px;padding:18px 22px;margin:24px 0;font-size:17px}.answer b{display:block;font-family:Oswald;color:var(--gd);margin-bottom:4px}
.body h2{font-size:28px;margin-top:42px}.body h3{font-size:20px;margin-top:28px}.body p,.body li{color:#3a4448;font-size:16.5px}.body a{color:var(--gd);text-decoration:underline}
.body img{border-radius:10px;margin:24px 0}.tbl{overflow-x:auto;margin:22px 0}table{width:100%;border-collapse:collapse;font-size:15px}
th{background:var(--ink);color:#fff;text-align:left;padding:11px 14px;font-family:Oswald;font-weight:500}td{border-bottom:1px solid var(--line);padding:11px 14px;vertical-align:top}tr:nth-child(even) td{background:var(--bg)}
.tip{background:#fff8e6;border:1px solid #f3dfa6;border-radius:8px;padding:14px 18px;margin:20px 0}
aside.side>div{background:var(--bg);border-radius:12px;padding:22px;margin-bottom:20px}aside.side{position:sticky;top:90px;height:fit-content}
aside.side h4{margin:0 0 10px;font-size:17px}aside.side a{display:block;padding:5px 0;font-size:14px;color:var(--mut)}aside.side a:hover{color:var(--g)}
.cta{background:var(--ink)!important;color:#cfd8dc}.cta h4{color:#fff}.cta p{font-size:14px}
.author{display:flex;gap:14px;align-items:center;border-top:1px solid var(--line);margin-top:40px;padding-top:20px;font-size:14px;color:var(--mut)}
.author i{font-size:30px;color:var(--g)}
.gquote{background:var(--bg);border:1px solid var(--line);border-radius:14px;padding:28px;margin-top:36px}
.gquote h3{margin:0 0 6px;font-size:24px}.gquote p{margin:0 0 18px;color:var(--mut);font-size:15px}
.gquote .qgrid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:12px}
.gquote input,.gquote textarea{width:100%;padding:11px 13px;border:1px solid #cfd8dc;border-radius:7px;font:inherit;font-size:15px;background:#fff}
.gquote textarea{min-height:92px;resize:vertical;margin-bottom:12px}
.gquote .qacts{display:flex;gap:12px;flex-wrap:wrap;align-items:center}
.gquote button.btn{border:0;cursor:pointer;font:inherit;font-weight:600;font-size:15px}
.gquote .wabtn{display:inline-flex;align-items:center;gap:8px;padding:10px 18px;border-radius:6px;border:1px solid var(--g);color:var(--gd);font-weight:600;font-size:14.5px;background:#fff}
.gquote .wabtn:hover{background:#e8f8f4}
.related{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}.card{border:1px solid var(--line);border-radius:12px;padding:20px;background:#fff;transition:.2s}
.card:hover{transform:translateY(-3px);box-shadow:0 10px 26px rgba(0,0,0,.07)}.card small{color:var(--g);font-weight:700;text-transform:uppercase;font-size:12px}
.card h3{font-size:18px;margin:6px 0}.card p{color:var(--mut);font-size:14px;margin:0}
.card.has-thumb{padding:0;overflow:hidden}
.card .ph{position:relative;display:block;overflow:hidden;background:var(--bg)}
.card .ph img{width:100%;aspect-ratio:4/3;object-fit:cover;object-position:center;display:block;transition:transform .55s ease}
.card.has-thumb:hover .ph img{transform:scale(1.05)}
.card .ph-t{position:absolute;left:0;right:0;bottom:0;padding:70px 20px 18px;color:#fff;
  background:linear-gradient(180deg,rgba(15,22,25,0) 0%,rgba(15,22,25,.72) 42%,rgba(13,19,22,.96) 100%)}
.card .ph-t small,.card .ph-t h3,.card .ph-t p{text-shadow:0 1px 3px rgba(0,0,0,.55)}
.card .ph-t small{color:#6fe0c4;font-weight:700;text-transform:uppercase;font-size:11.5px;letter-spacing:1.2px}
.card .ph-t h3{color:#fff;font-size:19px;line-height:1.28;margin:6px 0 0}
.card .ph-t p{color:#c3ced2;font-size:13.5px;line-height:1.45;margin:7px 0 0;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.post .lead{margin:22px 0 6px}.post .lead img{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:14px}
.chart{margin:26px 0 6px}.chart img{width:100%;border:1px solid var(--line);border-radius:12px;
  box-shadow:0 8px 24px rgba(31,42,46,.07)}
.chart figcaption{font-size:13px;color:var(--mut);text-align:center;margin-top:9px}
.chart img.zoomable,.vcard img.zoomable{cursor:zoom-in}
.vgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin:26px 0}
.vgrid.v2{grid-template-columns:repeat(2,1fr)}
.vcard{margin:0;border:1px solid var(--line);border-radius:12px;overflow:hidden;background:#fff;box-shadow:0 6px 18px rgba(31,42,46,.05)}
.vcard img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:0;margin:0;transition:transform .35s ease}
.vcard:hover img{transform:scale(1.03)}
.vcard figcaption{padding:14px 16px;background:#fff}
.vcard figcaption strong{display:block;font-family:Oswald,sans-serif;font-size:18px;color:var(--ink);margin-bottom:4px;line-height:1.25}
.vcard figcaption span{display:block;font-size:14px;color:var(--mut);line-height:1.5}
#lb{position:fixed;inset:0;background:rgba(15,22,25,.92);display:none;align-items:center;justify-content:center;
  z-index:200;padding:24px;cursor:zoom-out}#lb.on{display:flex}
#lb img{max-width:min(1500px,96vw);max-height:94vh;border-radius:10px;box-shadow:0 20px 60px rgba(0,0,0,.5)}
#lb button{position:absolute;top:18px;right:24px;background:none;border:0;color:#fff;font-size:40px;
  line-height:1;cursor:pointer;opacity:.8}#lb button:hover{opacity:1}
.hub-hero{background:linear-gradient(120deg,#f0faf7,#fff 60%);padding:56px 0 36px}.hub-hero h1{font-size:46px;margin:.2em 0}.hub-hero p{color:var(--mut);max-width:680px;font-size:17px}
.cats{display:flex;gap:10px;flex-wrap:wrap;margin:22px 0}.cats button{border:1px solid var(--line);background:#fff;border-radius:20px;padding:7px 16px;cursor:pointer;font:inherit;font-size:14px}
.cats button.on{background:var(--ink);color:#fff;border-color:var(--ink)}.hub{display:grid;grid-template-columns:repeat(3,1fr);gap:20px;padding-bottom:70px}
footer{background:var(--ink);color:#cfd8dc;padding:40px 0 24px;font-size:14px}footer .cols{display:grid;grid-template-columns:2fr 1fr 1fr 1.4fr;gap:30px}
footer h4{color:#fff;margin:0 0 12px}footer a{display:block;margin:5px 0}.copy{border-top:1px solid #36454b;margin-top:26px;padding-top:16px;text-align:center;color:#8a9a9f}
@media(max-width:900px){.post{grid-template-columns:1fr}aside.side{position:static}.related,.hub,.vgrid{grid-template-columns:1fr 1fr}nav a:not(.btn){display:none}.post h1,.hub-hero h1{font-size:32px}footer .cols{grid-template-columns:1fr 1fr}}
@media(max-width:560px){.related,.hub,.vgrid,.vgrid.v2,.gquote .qgrid{grid-template-columns:1fr}}"""

def e(s): return html.escape(str(s), quote=True)

def clamp(text, limit):
    """Trim to a whole word at or under `limit`, for meta descriptions."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return cut + "..."

def search_title(p):
    """Full <title>. seo_title is authored to fit ~60 chars; titles are long by design."""
    return p.get("seo_title") or f'{p["title"]} | Caihe Tech'

def head(title, desc, canon, img, schemas, extra=""):
    ld = "\n".join(f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in schemas)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:type" content="article"><meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{canon}"><meta property="og:image" content="{BASE}{img}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/svg+xml" href="/favicon.svg"><link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png"><link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png"><link rel="alternate" type="application/rss+xml" title="Caihe Tech Guides" href="{BASE}/feed.xml">
{extra}<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Oswald:wght@500;700&display=swap" rel="stylesheet">
{ld}
<style>{CSS}</style>
</head>
<body>
<div class="top"><div class="wrap"><a href="mailto:{SITE['email']}"><i class="fas fa-envelope"></i> {SITE['email']}</a><a href="{SITE['whatsapp_link']}"><i class="fab fa-whatsapp"></i> {SITE['whatsapp']}</a></div></div>
<header><div class="wrap"><a class="logo" href="/">CAIHE<span>TECH</span></a>
<nav><a href="/stickers.html">Stickers</a><a href="/roll-labels.html">Roll Labels</a><a href="/guides/">Guides</a><a href="/factory.html">Factory</a><a class="btn" href="/#quote">Get a Quote</a></nav></div></header>
"""

def foot():
    return f"""<footer><div class="wrap"><div class="cols">
<div><div class="logo" style="color:#fff">CAIHE<span>TECH</span></div><p>{e(SITE['summary'])}</p></div>
<div><h4>Products</h4><a href="/stickers.html">Custom Stickers</a><a href="/roll-labels.html">Roll Labels</a><a href="/manuals.html">Manuals</a><a href="/labeling-machine.html">Labeling Machines</a></div>
<div><h4>Learn</h4><a href="/guides/">All Guides</a><a href="/factory.html">Factory</a><a href="/feed.xml">RSS</a></div>
<div><h4>Contact</h4><a href="mailto:{SITE['email']}">{SITE['email']}</a><a href="{SITE['whatsapp_link']}">WhatsApp {SITE['whatsapp']}</a><span>{SITE['city']}, China</span></div>
</div><div class="copy">&copy; {date.today().year} Caihe Tech. All Rights Reserved.</div></div></footer>
</body></html>"""

ORG = {"@type": "Organization", "name": SITE["name"], "legalName": SITE["legal_name"], "url": BASE + "/",
       "email": SITE["email"], "telephone": SITE["whatsapp"],
       "address": {"@type": "PostalAddress", "addressLocality": SITE["city"], "addressCountry": SITE["country"]}}

def photo(p):
    """Real product photography for cards and heroes; the infographic is never a thumbnail."""
    return p.get("photo") or p.get("image") or SITE["default_image"]

_DERIVED = {}
def _variants(rel):
    """Return (card, hero) derivative paths, falling back to the original."""
    if rel not in _DERIVED:
        _DERIVED[rel] = _derive(rel)
    got = _DERIVED[rel]
    return got if got else (rel, rel)

def card_photo(p):
    return _variants(photo(p))[0]

def hero_photo(p):
    return _variants(photo(p))[1]

def card(p):
    return (f'<a class="card has-thumb" href="{p["url"]}" data-cat="{p["category"]}">'
            f'<span class="ph"><img src="{card_photo(p)}" alt="{e(p["title"])}" '
            f'width="720" height="540" loading="lazy" decoding="async">'
            f'<span class="ph-t"><small>{e(SITE["categories"][p["category"]])}</small>'
            f'<h3>{e(p["title"])}</h3><p>{e(p["description"])}</p></span></span></a>')

def render_post(p, posts):
    canon = BASE + p["url"]; img = p.get("image") or SITE["default_image"]
    schemas = [
        {"@context": "https://schema.org", "@type": "Article", "headline": p["title"], "description": p["description"],
         "image": BASE + img, "datePublished": p["date"], "dateModified": p["updated"], "mainEntityOfPage": canon,
         "keywords": p.get("keywords", ""), "articleSection": SITE["categories"][p["category"]], "wordCount": p["words"],
         "author": {"@type": "Organization", "name": SITE["author"], "url": BASE + "/factory.html"}, "publisher": ORG},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Guides", "item": BASE + "/guides/"},
            {"@type": "ListItem", "position": 3, "name": p["title"], "item": canon}]}]
    if p["faq"]:
        schemas.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in p["faq"]]})
    same = [x for x in posts if x is not p and x["category"] == p["category"]]
    rel = (same + [x for x in posts if x is not p and x not in same])[:3]
    toc = "".join(f'<a href="#{h}">{e(t)}</a>' for h, t in p["toc"])
    hero = (f'<div class="lead"><img src="{hero_photo(p)}" alt="{e(p["title"])}" '
            f'width="1280" height="720" fetchpriority="high" decoding="async"></div>')
    chart = (f'<figure class="chart"><img src="{p["chart"]}" alt="Summary graphic: {e(p["title"])}" '
             f'class="zoomable" loading="lazy">'
             f'<figcaption>Click to enlarge &middot; free to share with your team</figcaption></figure>'
             if p.get("chart") else "")
    return head(search_title(p), clamp(p["description"], 158), canon, img, schemas) + f"""
<div class="wrap"><div class="crumb"><a href="/">Home</a> / <a href="/guides/">Guides</a> / {e(SITE['categories'][p['category']])}</div>
<div class="post"><article>
<div class="meta"><b>{e(SITE['categories'][p['category']])}</b><span><i class="far fa-calendar"></i> Updated <time datetime="{p['updated']}">{p['updated']}</time></span><span><i class="far fa-clock"></i> {max(1, p['words']//220)} min read</span></div>
<h1>{e(p['title'])}</h1>
<div class="answer"><b>Quick answer</b> {inline(p['summary'])}</div>
 {hero}{chart}<div class="body">
{p['html']}
</div>
<div class="author"><i class="fas fa-user-gear"></i><div><b>{e(SITE['author'])}</b><br>Written by the team that prints and ships these labels in our Dongguan factory. Published {p['date']}.</div></div>
<section class="gquote" id="guide-quote">
<h3>Get a Factory Quote or Free Material Sample</h3>
<p>Tell us your container, size and quantity. Free sample pack (shipping only) &amp; free cut-line proof within 24 hours.</p>
<form class="quoteform" action="https://formspree.io/f/mnneryyq" method="POST">
<input type="hidden" name="source" value="Guide: {e(p['slug'])}">
<div class="qgrid">
<input type="email" name="email" placeholder="Business Email *" required aria-label="Business Email">
<input type="text" name="name" placeholder="Name / Company" aria-label="Name or Company">
</div>
<textarea name="message" placeholder="Size, material or application (e.g. 50 x 30 mm waterproof BOPP roll labels, 5,000 pcs)..." required aria-label="Project details"></textarea>
<div class="qacts">
<button type="submit" class="btn">Send Quote Request</button>
<a class="wabtn" href="{SITE['whatsapp_link']}?text=Hi%20Caihe%20Tech%2C%20I%20read%20your%20guide%20({e(p['slug'])})%20and%20need%20a%20quote%3A"><i class="fab fa-whatsapp"></i> Ask on WhatsApp</a>
</div>
</form>
</section>
</article>
<aside class="side">
{'<div><h4>On this page</h4>' + toc + '</div>' if toc else ''}
<div class="cta"><h4>Need a quote?</h4><p>Free samples (you only pay shipping), free cut-line proof, bulk in about 7 days.</p><a class="btn" href="#guide-quote">Get a Free Quote</a></div>
</aside></div>
<h2>Related guides</h2><div class="related" style="margin-bottom:60px">{''.join(card(x) for x in rel)}</div></div>
""" + (LIGHTBOX if (p.get("chart") or 'class="zoomable"' in p["html"]) else "") + foot()

LIGHTBOX = """<div id="lb" aria-hidden="true"><img alt="Enlarged diagram"><button aria-label="Close">&times;</button></div>
<script>(function(){var lb=document.getElementById('lb'),im=lb.querySelector('img');
document.querySelectorAll('img.zoomable').forEach(function(t){t.addEventListener('click',function(){
im.src=t.currentSrc||t.src;lb.classList.add('on');lb.setAttribute('aria-hidden','false');});});
function close(){lb.classList.remove('on');lb.setAttribute('aria-hidden','true');}
lb.addEventListener('click',close);document.addEventListener('keydown',function(e){if(e.key==='Escape')close();});})();</script>"""

def render_hub(posts):
    canon = BASE + "/guides/"
    schemas = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "Sticker & Label Guides", "url": canon,
                "publisher": ORG, "hasPart": [{"@type": "Article", "headline": p["title"], "url": BASE + p["url"]} for p in posts[:50]]}]
    used = [c for c in SITE["categories"] if any(p["category"] == c for p in posts)]
    btns = '<button class="on" data-c="all">All</button>' + "".join(f'<button data-c="{c}">{e(SITE["categories"][c])}</button>' for c in used)
    return head("Sticker & Label Guides: Materials & Pricing",
                "Practical guides from a sticker and label factory: materials, die cut vs kiss cut, roll labels, pricing, artwork and troubleshooting.",
                canon, SITE["default_image"], schemas) + f"""
<section class="hub-hero"><div class="wrap"><div class="crumb"><a href="/">Home</a> / Guides</div>
<h1>Sticker &amp; Label Guides</h1><p>Straight answers from the people who print the labels: which material to choose, how to prepare artwork, what affects price and how to fix common problems.</p>
<div class="cats">{btns}</div></div></section>
<div class="wrap"><div class="hub">{''.join(card(p) for p in posts)}</div></div>
<script>document.querySelectorAll('.cats button').forEach(b=>b.onclick=()=>{{document.querySelectorAll('.cats button').forEach(x=>x.classList.remove('on'));b.classList.add('on');
document.querySelectorAll('.hub .card').forEach(c=>c.style.display=(b.dataset.c==='all'||c.dataset.cat===b.dataset.c)?'':'none')}})</script>
""" + foot()

# ---------------------------------------------------------------- feeds
def sitemap(posts):
    rows = [(BASE + s["path"], date.today().isoformat(), s["priority"]) for s in SITE["static_pages"]]
    rows += [(BASE + p["url"], p["updated"], "0.7") for p in posts if p.get("source") != "legacy"]
    rows += [(BASE + p["url"], p["updated"], "0.5") for p in posts if p.get("source") == "legacy"]
    body = "".join(f"<url><loc>{u}</loc><lastmod>{d}</lastmod><priority>{pr}</priority></url>\n" for u, d, pr in rows)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}</urlset>\n'

def robots():
    return f"""User-agent: *
Allow: /
Disallow: /content/
Disallow: /archives/

# AI search and answer engines are welcome to read and cite our guides
User-agent: GPTBot
Allow: /
User-agent: OAI-SearchBot
Allow: /
User-agent: ChatGPT-User
Allow: /
User-agent: PerplexityBot
Allow: /
User-agent: ClaudeBot
Allow: /
User-agent: Google-Extended
Allow: /
User-agent: Bingbot
Allow: /

Sitemap: {BASE}/sitemap.xml
"""

def llms(posts):
    L = [f"# {SITE['name']} ({SITE['legal_name']})", "", f"> {SITE['summary']}", "", "## Key facts"]
    L += [f"- {f}" for f in SITE["facts"]]
    L += ["", f"Contact: {SITE['email']} | WhatsApp {SITE['whatsapp']} | Quote form: {BASE}/#quote", "", "## Main pages"]
    L += [f"- [{s['title']}]({BASE}{s['path']}): {s['summary']}" for s in SITE["static_pages"]]
    L += ["", "## Guides"]
    L += [f"- [{p['title']}]({BASE}{p['url']}): {p['description']}" for p in posts]
    return "\n".join(L) + "\n"

def rss(posts):
    items = "".join(f"<item><title>{e(p['title'])}</title><link>{BASE}{p['url']}</link><guid>{BASE}{p['url']}</guid>"
                    f"<pubDate>{p['date']}</pubDate><description>{e(p['description'])}</description></item>\n" for p in posts[:30])
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Caihe Tech Sticker &amp; Label Guides</title>'
            f'<link>{BASE}/guides/</link><description>Guides from a sticker and label factory</description>\n{items}</channel></rss>\n')

def redirect_page(target):
    """Static HTML redirect kept in place so old URLs never 404."""
    url = target if target.startswith("http") else BASE + target
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<title>Moved | Caihe Tech</title>
<link rel="canonical" href="{url}">
<meta name="robots" content="noindex,follow">
<meta http-equiv="refresh" content="0; url={url}">
<script>location.replace("{url}" + location.hash);</script>
</head><body><p>This page has moved to <a href="{url}">{url}</a>.</p></body></html>
"""

def refresh_copyright():
    """Keep the footer year and contact email current on hand-maintained pages.

    These pages are not regenerated by the renderer, so a hardcoded year or old email
    silently goes stale when content/site.json is updated.
    """
    y = str(date.today().year)
    em = SITE["email"].strip()
    n = 0
    for p in list(ROOT.glob("*.html")):
        s = p.read_text(encoding="utf-8")
        new = re.sub(r"(&copy;|\u00a9)\s*20\d\d(\s*Caihe Tech)", lambda m: f"{m.group(1)} {y}{m.group(2)}", s)
        new = re.sub(r"mailto:(?:qq280709358@gmail\.com|[a-zA-Z0-9._%+-]+@caihe-print\.com)", f"mailto:{em}", new)
        new = re.sub(r"(?<![a-zA-Z0-9._%+-])(?:qq280709358@gmail\.com|[a-zA-Z0-9._%+-]+@caihe-print\.com)(?![a-zA-Z0-9._%+-])", em, new)
        if new != s:
            p.write_text(new, encoding="utf-8"); n += 1
    return n

def write_redirects():
    table = json.loads((CONTENT / "redirects.json").read_text(encoding="utf-8"))
    n = 0
    for src, dst in table.items():
        p = ROOT / src.lstrip("/")
        if src.endswith("/"):
            p = ROOT / src.strip("/") / "index.html"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(redirect_page(dst), encoding="utf-8")
        n += 1
    return n

def refresh_home(posts):
    idx = ROOT / "index.html"; s = idx.read_text(encoding="utf-8")
    a, b = "<!-- GUIDES:START -->", "<!-- GUIDES:END -->"
    if a not in s:
        print("[warn] index.html has no GUIDES markers; homepage not refreshed"); return
    def g(x):
        return (f'<a class="guide has-thumb" href="{x["url"]}">'
                f'<span class="gph"><img class="gthumb" src="{card_photo(x)}" alt="{e(x["title"])}" width="720" height="540" loading="lazy" decoding="async">'
                f'<span class="gph-t"><small>{e(SITE["categories"][x["category"]])}</small>'
                f'<h3>{e(x["title"])}</h3></span></span>'
                f'<span class="guide-t"><span>Read guide →</span></span></a>\n')
    cards = "".join(g(p) for p in posts[:SITE["home_guides_count"]])
    s = re.sub(re.escape(a) + ".*?" + re.escape(b), a + "\n" + cards + b, s, flags=re.S)
    idx.write_text(s, encoding="utf-8")

# ---------------------------------------------------------------- main
def main():
    OUT.mkdir(exist_ok=True)
    try:
        from thumbs import main as _thumbs_main
        _thumbs_main()
    except Exception as exc:
        print(f"[warn] thumbnail pass skipped: {exc}")
    new = [p for p in (parse_post(f) for f in sorted(POSTS.glob("*.md"))) if p]
    slugs = [p["slug"] for p in new]
    dup = {s for s in slugs if slugs.count(s) > 1}
    if dup: sys.exit(f"[error] duplicate slug: {dup}")
    new.sort(key=lambda p: (p["updated"], p["date"]), reverse=True)
    for p in new:
        (OUT / f"{p['slug']}.html").write_text(render_post(p, new), encoding="utf-8")
    # Legacy /blog/ articles are migrated to /guides/; old URLs are kept as redirects
    # (content/redirects.json) so no ranking signal or inbound link is lost.
    allp = new
    (OUT / "index.html").write_text(render_hub(allp), encoding="utf-8")
    (ROOT / "sitemap.xml").write_text(sitemap(allp), encoding="utf-8")
    (ROOT / "robots.txt").write_text(robots(), encoding="utf-8")
    (ROOT / "llms.txt").write_text(llms(allp), encoding="utf-8")
    (ROOT / "feed.xml").write_text(rss(new), encoding="utf-8")
    refresh_home(allp)
    nc = refresh_copyright()
    nr = write_redirects()
    import tracking; tracking.main()
    print(f"[ok] {len(new)} guides -> guides/, sitemap.xml, robots.txt, llms.txt, feed.xml; {nr} redirects; {nc} copyright year")
    for p in new: print(f"     {p['updated']}  {p['url']}  ({p['words']} words, {len(p['faq'])} FAQ)")

if __name__ == "__main__":
    main()
