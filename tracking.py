#!/usr/bin/env python3
"""Insert attribution capture + optional GA4 / Google Ads / GSC tags into every page.

IDs live in content/site.json:
  "ga4_id": "G-XXXXXXXXXX"
  "gads_id": "AW-XXXXXXXXXX"
  "gads_lead_label": "AW-XXXXXXXXXX/AbCdEfGhIjKl"
  "gsc_verification": "<content value of google-site-verification meta>"
Run:  python3 tracking.py   (build.py also runs it automatically)
"""
import json, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = json.loads((ROOT / "content" / "site.json").read_text(encoding="utf-8"))
A, B = "<!-- TRACKING:START -->", "<!-- TRACKING:END -->"

ATTR_SCRIPT = """<script>
(function(){
  try {
    var ss = window.sessionStorage;
    if (ss && !ss.getItem('ch_lp')) {
      ss.setItem('ch_lp', location.pathname + location.search);
      ss.setItem('ch_ref', document.referrer || '(direct)');
    }
    var sp = new URLSearchParams(location.search);
    ['utm_source','utm_medium','utm_campaign','utm_term','gclid'].forEach(function(k){
      if (ss && sp.get(k)) ss.setItem('ch_' + k, sp.get(k));
    });
    document.addEventListener('submit', function(e){
      var f = e.target;
      if (!f || !f.action || f.action.indexOf('formspree.io') === -1) return;
      function setHidden(name, val) {
        if (!val) return;
        var el = f.querySelector('input[name="' + name + '"]');
        if (!el) { el = document.createElement('input'); el.type = 'hidden'; el.name = name; f.appendChild(el); }
        el.value = val;
      }
      setHidden('submit_page', location.pathname);
      if (ss) {
        setHidden('first_landing_page', ss.getItem('ch_lp') || location.pathname);
        setHidden('first_referrer', ss.getItem('ch_ref') || '(direct)');
        ['utm_source','utm_medium','utm_campaign','utm_term','gclid'].forEach(function(k){
          setHidden(k, ss.getItem('ch_' + k) || '');
        });
      }
    }, true);
  } catch (_) {}
})();
</script>"""


def block():
    ga = SITE.get("ga4_id", "").strip()
    aw = SITE.get("gads_id", "").strip()
    aw_lbl = SITE.get("gads_lead_label", "").strip()
    gsc = SITE.get("gsc_verification", "").strip()
    out = [A]
    if gsc:
        out.append(f'<meta name="google-site-verification" content="{gsc}">')
    tag_id = ga or aw
    if tag_id:
        cfg = []
        if ga:
            cfg.append(f"gtag('config','{ga}');")
        if aw:
            cfg.append(f"gtag('config','{aw}');")
        conv = (f"gtag('event','conversion',{{'send_to':'{aw_lbl}'}});" if aw_lbl else "")
        out.append(f"""<script async src="https://www.googletagmanager.com/gtag/js?id={tag_id}"></script>
<script>
window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}
gtag('js',new Date());{''.join(cfg)}
document.addEventListener('click',function(e){{var a=e.target.closest&&e.target.closest('a[href]');if(!a)return;var h=a.getAttribute('href');
if(h.indexOf('wa.me')>-1)gtag('event','whatsapp_click',{{link_url:h,page_path:location.pathname}});
else if(h.indexOf('mailto:')===0)gtag('event','email_click',{{page_path:location.pathname}});}});
document.addEventListener('submit',function(e){{var f=e.target;if(!f||!f.matches)return;
if(f.matches('form.quoteform,form[action*="formspree.io"]')){{
var srcEl=f.querySelector('input[name="source"]');
gtag('event','generate_lead',{{form_id:'quote',lead_source:srcEl?srcEl.value:location.pathname,page_path:location.pathname}});{conv}
}}}});
</script>""")
    out.append(ATTR_SCRIPT)
    out.append(B)
    return "\n".join(out)


def pages():
    files = subprocess.run(["git", "ls-files", "*.html"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    files += [str(p.relative_to(ROOT)) for p in (ROOT / "guides").glob("*.html")]
    return sorted(set(files))


def main():
    blk, n = block(), 0
    ga_on = bool(SITE.get("ga4_id", "").strip() or SITE.get("gads_id", "").strip() or SITE.get("gsc_verification", "").strip())
    for f in pages():
        p = ROOT / f
        if not p.exists():
            continue
        s = p.read_text(encoding="utf-8")
        if 'meta http-equiv="refresh"' in s:
            continue
        s2 = re.sub(re.escape(A) + ".*?" + re.escape(B) + r"\n?", "", s, flags=re.S)
        if blk and "</head>" in s2:
            s2 = s2.replace("</head>", blk + "\n</head>", 1)
        if s2 != s:
            p.write_text(s2, encoding="utf-8"); n += 1
    print(f"[tracking] attribution active ({'GA4/GSC/Ads IDs set' if ga_on else 'awaiting GA4/GSC IDs'}); {n} pages updated")


if __name__ == "__main__":
    main()
