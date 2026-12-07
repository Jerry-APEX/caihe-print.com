#!/usr/bin/env python3
"""Insert Google Analytics 4 + Search Console verification into every page.

IDs live in content/site.json:
  "ga4_id": "G-XXXXXXXXXX"
  "gsc_verification": "<content value of google-site-verification meta>"
Run:  python3 tracking.py   (build.py also runs it automatically)
Events sent to GA4: generate_lead (quote form submit), whatsapp_click, email_click.
"""
import json, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = json.loads((ROOT / "content" / "site.json").read_text(encoding="utf-8"))
A, B = "<!-- TRACKING:START -->", "<!-- TRACKING:END -->"


def block():
    ga = SITE.get("ga4_id", "").strip()
    gsc = SITE.get("gsc_verification", "").strip()
    if not ga and not gsc:
        return ""
    out = [A]
    if gsc:
        out.append(f'<meta name="google-site-verification" content="{gsc}">')
    if ga:
        out.append(f'''<script async src="https://www.googletagmanager.com/gtag/js?id={ga}"></script>
<script>
window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}
gtag('js',new Date());gtag('config','{ga}');
document.addEventListener('click',function(e){{var a=e.target.closest&&e.target.closest('a[href]');if(!a)return;var h=a.getAttribute('href');
if(h.indexOf('wa.me')>-1)gtag('event','whatsapp_click',{{link_url:h,page_path:location.pathname}});
else if(h.indexOf('mailto:')===0)gtag('event','email_click',{{page_path:location.pathname}});}});
document.addEventListener('submit',function(e){{if(e.target.matches&&e.target.matches('form.quoteform'))gtag('event','generate_lead',{{form_id:'quote',page_path:location.pathname}});}});
</script>''')
    out.append(B)
    return "\n".join(out)


def pages():
    files = subprocess.run(["git", "ls-files", "*.html"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    files += [str(p.relative_to(ROOT)) for p in (ROOT / "guides").glob("*.html")]
    return sorted(set(files))


def main():
    blk, n = block(), 0
    for f in pages():
        p = ROOT / f
        if not p.exists():
            continue
        s = p.read_text(encoding="utf-8")
        s2 = re.sub(re.escape(A) + ".*?" + re.escape(B) + r"\n?", "", s, flags=re.S)
        if blk and "</head>" in s2:
            s2 = s2.replace("</head>", blk + "\n</head>", 1)
        if s2 != s:
            p.write_text(s2, encoding="utf-8"); n += 1
    print(f"[tracking] {'applied' if blk else 'no IDs set, nothing inserted'}; {n} pages changed")


if __name__ == "__main__":
    main()
