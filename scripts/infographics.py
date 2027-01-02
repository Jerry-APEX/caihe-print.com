#!/usr/bin/env python3
"""Render the comparison tables used in the guides as shareable infographic images.

    python3 scripts/infographics.py            # render all
    python3 scripts/infographics.py bopp paper # render selected keys

Each spec is a dict: key, file, width, height, title, kicker, subtitle, and a
`body` builder returning HTML. Chrome headless renders it at 2x, then Pillow
converts to WebP at 1800 px wide.
"""
import subprocess, sys, tempfile, pathlib, shutil
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "images"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="infographic-"))

CSS = """
*{box-sizing:border-box;margin:0}
body{font-family:'Inter','Helvetica Neue',Helvetica,Arial,sans-serif;color:#1f2a2e;background:#fff;
     -webkit-font-smoothing:antialiased}
.card{width:var(--w);padding:56px 60px 0;background:linear-gradient(160deg,#f0faf7 0%,#fff 42%)}
.brand{display:flex;align-items:center;gap:10px;font-family:'Oswald','Helvetica Neue',sans-serif;
       font-size:20px;font-weight:700;letter-spacing:.5px;color:#9aa7ab;margin-bottom:26px}
.brand b{color:#1f2a2e;font-weight:700}
.brand b span{color:#00b894}
.kicker{display:inline-block;font-size:12.5px;font-weight:700;letter-spacing:2.4px;text-transform:uppercase;
        color:#00916f;background:#e2f6f1;padding:7px 15px;border-radius:30px}
h1{font-family:'Oswald','Helvetica Neue',sans-serif;font-size:52px;line-height:1.06;font-weight:700;
   letter-spacing:-.2px;margin:18px 0 14px}
.sub{font-size:19px;line-height:1.55;color:#5f6b70;max-width:1000px}
.rule{height:4px;width:78px;background:#00b894;border-radius:3px;margin:26px 0 34px}
.grid{display:grid;gap:14px}
table{width:100%;border-collapse:separate;border-spacing:0;font-size:18px}
th{background:#1f2a2e;color:#fff;font-family:'Oswald','Helvetica Neue',sans-serif;font-weight:500;
   text-align:left;padding:17px 20px;font-size:17px;letter-spacing:.6px;text-transform:uppercase}
th:first-child{border-radius:10px 0 0 0}th:last-child{border-radius:0 10px 0 0}
td{padding:16px 20px;border-bottom:1px solid #e3e7e9;background:#fff;vertical-align:middle;line-height:1.4}
tr:nth-child(even) td{background:#f7f9fa}
td:first-child{font-weight:600;width:26%}
.yes{color:#00916f;font-weight:700}.no{color:#c0392b;font-weight:700}.mid{color:#b8860b;font-weight:700}
.chips{display:flex;flex-wrap:wrap;gap:10px}
.chip{background:#fff;border:1px solid #e3e7e9;border-radius:11px;padding:14px 18px;font-size:16.5px;
      line-height:1.35;box-shadow:0 1px 2px rgba(0,0,0,.03)}
.chip b{display:block;font-family:'Oswald','Helvetica Neue',sans-serif;font-size:19px;margin-bottom:3px}
.chip i{font-style:normal;color:#5f6b70;font-size:15px}
.rank{display:flex;align-items:center;gap:16px;background:#fff;border:1px solid #e3e7e9;border-radius:12px;
      padding:14px 20px;margin-bottom:10px}
.rank .n{font-family:'Oswald','Helvetica Neue',sans-serif;font-size:26px;color:#c8d3d6;width:34px;flex:0 0 34px}
.rank .t{font-weight:600;font-size:18.5px;flex:1}
.rank .t i{display:block;font-style:normal;font-weight:400;font-size:15px;color:#5f6b70;margin-top:2px}
.bar{height:11px;border-radius:6px;background:#eceff1;width:190px;flex:0 0 190px;overflow:hidden}
.bar span{display:block;height:100%;background:linear-gradient(90deg,#00b894,#00916f)}
.two{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.panel{border-radius:14px;padding:26px 26px 24px;background:#fff;border:1px solid #e3e7e9}
.panel.win{border:2px solid #00b894;background:#f4fcfa}
.panel h3{font-family:'Oswald','Helvetica Neue',sans-serif;font-size:26px;margin-bottom:4px}
.panel .tag{font-size:13px;font-weight:700;letter-spacing:1.6px;text-transform:uppercase;color:#00916f;
            margin-bottom:12px;display:block}
.panel ul{list-style:none;padding:0;font-size:16.5px;line-height:1.7;color:#3a4448}
.panel li{padding-left:22px;position:relative}
.panel li:before{content:"";position:absolute;left:0;top:10px;width:8px;height:8px;border-radius:50%;background:#00b894}
.tl{position:relative;padding-left:34px}
.tl:before{content:"";position:absolute;left:9px;top:8px;bottom:14px;width:3px;background:#e3e7e9;border-radius:2px}
.step{position:relative;padding:0 0 22px}
.step:before{content:"";position:absolute;left:-32px;top:5px;width:16px;height:16px;border-radius:50%;
             background:#fff;border:4px solid #00b894}
.step b{font-family:'Oswald','Helvetica Neue',sans-serif;font-size:21px;display:block}
.step .d{font-size:15px;color:#00916f;font-weight:700;letter-spacing:.4px}
.step p{font-size:16px;color:#5f6b70;line-height:1.5;margin-top:3px}
.foot{display:flex;justify-content:space-between;align-items:center;gap:20px;margin:40px -60px 0;
      padding:22px 60px;background:#1f2a2e;color:#9fb0b5;font-size:15px}
.foot b{color:#fff;font-weight:600}
"""

def page(w, h, kicker, title, sub, body, foot="www.caihe-print.com"):
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Oswald:wght@500;700&display=swap" rel="stylesheet">
<style>{CSS}:root{{--w:{w}px}}</style></head><body>
<div class="card" style="min-height:{h}px">
<div class="brand"><b>CAIHE<span>TECH</span></b> &nbsp;/&nbsp; STICKER &amp; LABEL FACTORY, DONGGUAN</div>
<span class="kicker">{kicker}</span>
<h1>{title}</h1><p class="sub">{sub}</p><div class="rule"></div>
{body}
<div class="foot"><span><b>Caihe Tech</b> &middot; ISO 9001:2015 &middot; 20,000 m&sup2; factory in Dongguan</span><span>{foot}</span></div>
</div></body></html>"""

SPECS = []

def spec(key, w, h, **kw):
    SPECS.append(dict(key=key, w=w, h=h, **kw))

# 1 ---------------------------------------------------------- materials
def mat_rows():
    rows = [
        ("Vinyl", "Glossy or matte", "Thick, waterproof, scratch resistant with UV lamination", "Die-cut stickers, laptops, merch", "yes"),
        ("White BOPP", "Clean white film", "Water and oil resistant, tears cleanly", "Bottles, jars, sauces, candles", "yes"),
        ("Clear BOPP", "Transparent", "No-label look, needs white ink under the artwork", "Cosmetics, glass jars", "yes"),
        ("Holographic", "Rainbow metallic", "Eye-catching, best with bold simple shapes", "Brand and logo stickers", "mid"),
        ("Silver PET", "Metallic grey", "Very durable film for harsh conditions", "Industrial and equipment labels", "yes"),
        ("Brown kraft", "Natural paper", "Eco feel, not water resistant unless laminated", "Craft brands, packaging seals", "no"),
        ("Tamper evident", "Security film", "Shows a void pattern if the package is opened", "Boxes and containers", "yes"),
    ]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td></tr>" for a, b, c, d, _ in rows)
    return f"""<table><thead><tr><th>Material</th><th>Look</th><th>Strengths</th><th>Typical use</th></tr></thead>
<tbody>{tr}</tbody></table>"""

spec("materials", 1240, 780, kicker="Materials &amp; finishes",
     title="Which sticker material<br>should you choose?",
     sub="Pick by where the label has to survive, not by how it looks in a catalogue. Water, oil, sunlight and handling decide the film.",
     body=mat_rows())

# 2 ---------------------------------------------------------- bopp vs paper
def bopp_body():
    rows = [("Waterproof", "Yes", "No", "yes"), ("Oil resistance", "Excellent", "Poor", "yes"),
            ("Outdoor use", "Good with UV lamination", "Not recommended", "mid"),
            ("Tear strength", "High", "Low", "yes"), ("Cost", "Medium", "Lowest", "mid"),
            ("Best for", "Bottles, jars, fridges, bathrooms", "Dry shelf products", "none")]
    tr = ""
    for a, b, c, k in rows:
        cls = ' class="yes"' if k == "yes" else (' class="mid"' if k == "mid" else "")
        tr += f"<tr><td>{a}</td><td{cls}>{b}</td><td>{c}</td></tr>"
    return f"""<table><thead><tr><th>Feature</th><th>White BOPP film</th><th>Coated paper</th></tr></thead>
<tbody>{tr}</tbody></table>
<div class="chips" style="margin-top:18px">
<div class="chip" style="flex:1"><b>Choose BOPP when</b><i>the product meets water, oil, a fridge or heavy handling.</i></div>
<div class="chip" style="flex:1"><b>Choose paper when</b><i>the product sits on a dry shelf and texture or cost matters.</i></div>
</div>"""

spec("bopp-vs-paper", 1240, 700, kicker="Materials &amp; finishes",
     title="BOPP film vs. coated paper",
     sub="Same print quality, very different life span. One absorbs water, the other does not.",
     body=bopp_body())

# 3 ---------------------------------------------------------- die cut vs kiss cut
def cut_body():
    rows = [("Backing", "Custom, matches the artwork", "Square or rectangle"),
            ("Presentation", "Premium, looks like a product", "Standard, looks like a sheet"),
            ("Peel speed", "Medium", "Fast"),
            ("Edge protection", "Medium", "High"),
            ("Best use", "Handouts, retail, gifting", "Bulk stacks, packing lines")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f"""<div class="two" style="margin-bottom:18px">
<div class="panel win"><span class="tag">Cut through vinyl + backing</span><h3>Die cut</h3>
<ul><li>Follows the outline of your design</li><li>Feels like a finished product</li><li>Higher cutting cost per shape</li></ul></div>
<div class="panel"><span class="tag">Cut through vinyl only</span><h3>Kiss cut</h3>
<ul><li>Stays on a square backing sheet</li><li>Protects the edges, peels faster</li><li>Cheaper for volume and machines</li></ul></div></div>
<table><thead><tr><th>Feature</th><th>Die cut</th><th>Kiss cut</th></tr></thead><tbody>{tr}</tbody></table>"""

spec("die-cut-vs-kiss-cut", 1240, 800, kicker="Formats &amp; shapes",
     title="Die cut vs. kiss cut",
     sub="The cut decides how the sticker is presented, how fast it peels and how much edge protection it gets.",
     body=cut_body())

# 4 ---------------------------------------------------------- price factors
def price_body():
    rows = [("Quantity", 100, "Setup cost is shared across every piece", "Order a larger batch, less often"),
            ("Size", 72, "Bigger stickers use more material", "Use the smallest size that still reads"),
            ("Material", 64, "Paper &lt; standard vinyl / BOPP &lt; specialty films", "Use specialty film only where it adds value"),
            ("Finishes", 55, "Foil, embossing and spot UV add machine passes", "Use one premium finish, not all of them"),
            ("Shape", 42, "Complex outlines cut slower and waste more stock", "Keep contours simple"),
            ("Design count", 34, "Each design adds file and setup work", "Combine designs on one sheet"),
            ("Shipping", 28, "Express &gt; air &gt; sea", "Plan ahead, ship bulk by air or sea")]
    body = ""
    for i, (t, pct, eff, save) in enumerate(rows, 1):
        body += (f'<div class="rank"><div class="n">{i:02d}</div><div class="t">{t}<i>{eff} &rarr; {save}</i></div>'
                 f'<div class="bar"><span style="width:{pct}%"></span></div></div>')
    return body

spec("price-factors", 1240, 760, kicker="Ordering &amp; pricing",
     title="7 factors that drive<br>custom sticker price",
     sub="Unit cost is not one number, it is seven decisions. The bar shows how much each one usually moves your quote.",
     body=price_body())

# 5 ---------------------------------------------------------- digital vs flexo
def digital_body():
    rows = [("Plate cost", "None", "Per colour, per change"),
            ("Best run length", "Short to medium", "Long repeat runs"),
            ("Artwork changes", "Cheap, just resend the file", "Requires new plates"),
            ("Variable data", "Yes, unique code per label", "Very limited"),
            ("Setup waste", "Low", "Higher"),
            ("Unit cost at high volume", "Higher", "Lowest")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f"""<table><thead><tr><th>Factor</th><th>Digital (HP Indigo)</th><th>Flexo</th></tr></thead><tbody>{tr}</tbody></table>
<div class="chips" style="margin-top:18px">
<div class="chip" style="flex:1"><b>Digital wins when</b><i>you have several designs, changing artwork, or serial numbers and QR codes.</i></div>
<div class="chip" style="flex:1"><b>Flexo wins when</b><i>the same design runs in very large volume and nothing changes.</i></div>
</div>"""

spec("digital-vs-flexo", 1240, 720, kicker="Printing technology",
     title="Digital printing vs. flexo",
     sub="Flexo is cheaper per label at huge volume. Digital removes the plate fee that makes small and changing orders expensive.",
     body=digital_body())

# 6 ---------------------------------------------------------- lead time
def lead_body():
    steps = [("1", "Same day", "Quote and artwork check", "Send AI, PDF or EPS at 300 dpi with the cut line on its own layer."),
             ("2", "1&ndash;2 days", "Cut-line proof", "You approve the shape, size, colour and material before anything prints."),
             ("3", "4&ndash;5 days", "Optional sample run", "Only if the material is new to you. Sample cost is free, you pay shipping."),
             ("4", "5&ndash;7 days", "Bulk production", "Printing, lamination, die cutting and inspection."),
             ("5", "2&ndash;3 days", "Express delivery", "DHL, FedEx or UPS door to door. Air is 7&ndash;9 days, sea 25&ndash;35 days.")]
    body = ""
    for n, d, t, p in steps:
        body += f'<div class="step"><span class="d">{d}</span><b>{t}</b><p>{p}</p></div>'
    return f"""<div class="two" style="align-items:start">
<div class="tl">{body}</div>
<div class="panel" style="background:#1f2a2e;border:0;color:#cfd8dc">
<span class="tag" style="color:#00d6a8">Plan backwards</span>
<h3 style="color:#fff;font-size:30px;line-height:1.15;margin-bottom:14px">Fix the date you need stickers in hand</h3>
<p style="font-size:17px;line-height:1.6;color:#cfd8dc">Subtract shipping, subtract production, subtract the proof. What is left is your artwork deadline.</p>
<p style="font-size:17px;line-height:1.6;color:#cfd8dc;margin-top:14px">A typical order with express shipping lands about <b style="color:#00d6a8">two weeks</b> after you first ask for a quote.</p>
</div></div>"""

spec("lead-time", 1240, 800, kicker="Ordering &amp; pricing",
     title="How long does a sticker<br>order really take?",
     sub="Production starts when the proof is approved, not when payment arrives. That is the step most orders lose a week on.",
     body=lead_body())


# 7 ---------------------------------------------------------- order steps
def order_body():
    steps = [("1", "Send the spec", "Size, quantity, material and where the sticker goes. No artwork needed yet for a rough price."),
             ("2", "Send print-ready artwork", "AI, PDF or EPS at 300 dpi. Cut line on its own layer. PNG at 300 dpi also works."),
             ("3", "Approve the free proof", "A cut-line proof shows shape, size and colour before anything prints."),
             ("4", "Test with free samples", "You pay shipping only. Check the material on your real product."),
             ("5", "Bulk production", "Typically around 7 working days after you approve the proof."),
             ("6", "Choose the shipping", "Express 2-3 days, air 7-9 days, sea 25-35 days for volume.")]
    body = ""
    for n, t, d in steps:
        body += f'<div class="step"><b>{n}. {t}</b><p>{d}</p></div>'
    return f'''<div class="two" style="align-items:start"><div class="tl">{body}</div>
<div class="panel win" style="position:sticky;top:0"><span class="tag">What you get first</span>
<h3 style="font-size:24px;line-height:1.2;margin-bottom:10px">Free cut-line proof<br>Free samples<br>No MOQ on standard vinyl</h3>
<ul style="margin-top:6px"><li>Quote usually the same working day</li><li>Proof in 1&ndash;2 days</li><li>Samples in 4&ndash;5 days</li><li>Bulk in about 7 days</li></ul></div></div>'''

spec("order-steps", 1240, 760, kicker="Ordering &amp; pricing",
     title="How to order custom stickers<br>from a factory",
     sub="Six steps from first message to a delivered carton. Most of the delay happens in steps 2 and 3, not in printing.",
     body=order_body())

# 8 ---------------------------------------------------------- colour
def color_body():
    rows = [("Colour model", "RGB, made of light", "CMYK, made of ink"),
            ("Brightness", "Backlit, can look electric", "Reflects light, cannot glow"),
            ("Varies by", "Screen brightness and settings", "Material, finish and press"),
            ("Risky colours", "Neon green, electric blue, bright orange, purple", "&mdash;")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<div class="two" style="margin-bottom:20px">
<div class="panel"><span class="tag">What you see</span><h3>Screen = RGB light</h3>
<ul><li>Emits light, so it looks brighter</li><li>Every phone shows it differently</li><li>Neon and saturated blues look easy</li></ul></div>
<div class="panel win"><span class="tag">What we print</span><h3>Print = CMYK ink</h3>
<ul><li>Reflects light off the material</li><li>Bounded by the ink gamut</li><li>Pantone spot ink closes the gap</li></ul></div></div>
<table><thead><tr><th></th><th>Screen</th><th>Print</th></tr></thead><tbody>{tr}</tbody></table>'''

spec("screen-vs-print-color", 1240, 700, kicker="Printing technology",
     title="Why printed colours<br>never match your screen",
     sub="A screen emits light, ink reflects it. That single difference explains almost every colour argument in a sticker order.",
     body=color_body())

# 9 ---------------------------------------------------------- frozen / wet / oily
def frozen_body():
    rows = [("Freezer / frozen food", "BOPP film", "Freezer-grade adhesive", "Laminate if handled often"),
            ("Fridge, cold drinks, condensation", "BOPP or vinyl", "Adhesive for cold, damp surfaces", "Lamination"),
            ("Oily jars and sauces", "BOPP film, oil resistant", "Permanent adhesive", "Gloss lamination, easy to wipe"),
            ("Shower, bath, cosmetics", "Clear or white BOPP", "Permanent, water resistant", "Lamination")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td></tr>" for a, b, c, d in rows)
    return f'''<table><thead><tr><th>Condition</th><th>Face stock</th><th>Adhesive</th><th>Extra protection</th></tr></thead>
<tbody>{tr}</tbody></table>
<div class="chips" style="margin-top:18px">
<div class="chip" style="flex:1"><b>Never paper</b><i>Paper absorbs water and oil, then lifts at the edge.</i></div>
<div class="chip" style="flex:1"><b>Test cold</b><i>Apply a sample to a real chilled bottle, not a dry one.</i></div>
<div class="chip" style="flex:1"><b>Laminate</b><i>Protects the print from condensation and scuffing.</i></div></div>'''

spec("frozen-wet-oily", 1240, 700, kicker="By application",
     title="Labels for frozen, wet<br>and oily products",
     sub="The face stock, the adhesive and the lamination each solve a different failure. Getting one wrong is enough to lose the label.",
     body=frozen_body())

# 10 --------------------------------------------------------- bubbles
def bubble_body():
    rows = [("Many small bubbles across the label", "Dust or oil on the bottle", "Add air blow-off or a wiping station"),
            ("Bubbles at the leading edge", "Peel plate too loose or too far", "Sharpen the angle, move it closer"),
            ("Bubbles on one side only", "Uneven roller pressure", "Replace or realign the sponge roller"),
            ("Wrinkles rather than bubbles", "Face stock too soft", "Switch to BOPP or PET with PET liner")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<table><thead><tr><th>Symptom</th><th>Usual cause</th><th>Adjustment</th></tr></thead><tbody>{tr}</tbody></table>
<div class="chips" style="margin-top:18px">
<div class="chip" style="flex:1"><b>1. Clean the bottle</b><i>Dust and oil trap air under the film.</i></div>
<div class="chip" style="flex:1"><b>2. Sharpen the peel plate</b><i>A tighter angle peels the label off cleanly.</i></div>
<div class="chip" style="flex:1"><b>3. Even the pressure</b><i>One soft spot in the roller makes one-sided bubbles.</i></div>
<div class="chip" style="flex:1"><b>4. Match the stiffness</b><i>Soft film wrinkles. BOPP and PET behave better.</i></div></div>'''

spec("bubbles-troubleshooting", 1240, 740, kicker="Troubleshooting",
     title="Bubbles in automatic labeling:<br>4 adjustments that fix it",
     sub="Bubbles are a machine and material problem, not a print problem. Work through these four in order.",
     body=bubble_body())

# 11 --------------------------------------------------------- labeling machine
def machine_body():
    rows = [("Daily output", "About 1,000&ndash;3,000 pcs", "10,000+ pcs"),
            ("Operation", "Manual feeding, one operator", "Inline conveyor, minimal operator"),
            ("Cost", "Lower", "Higher"),
            ("Setup time", "Minutes", "About 30 minutes"),
            ("Best for", "Small batches, many SKUs", "One product, high volume")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<div class="two" style="margin-bottom:20px">
<div class="panel"><span class="tag">Under ~3,000 pcs a day</span><h3>Semi-automatic</h3>
<ul><li>One person feeds the bottles</li><li>Fast to change between SKUs</li><li>Lowest entry cost</li></ul></div>
<div class="panel win"><span class="tag">Above ~10,000 pcs a day</span><h3>Fully automatic</h3>
<ul><li>Conveyor inline with filling</li><li>Stable output, one supervisor</li><li>Needs a fixed product range</li></ul></div></div>
<table><thead><tr><th>Factor</th><th>Semi-automatic</th><th>Fully automatic</th></tr></thead><tbody>{tr}</tbody></table>'''

spec("labeling-machine", 1240, 760, kicker="Labeling machinery",
     title="Semi-automatic or fully<br>automatic labeling?",
     sub="Volume decides the machine, product shape decides the head. Buying by price alone usually means buying twice.",
     body=machine_body())


# 12 --------------------------------------------------------- peel / fade
def peel_body():
    rows = [("Edges lift, sticker falls off", "Adhesive does not suit the surface", "Stronger or surface-specific adhesive, test on the real product"),
            ("Ink smudges, paper goes soft", "Uncoated paper stock", "Switch to vinyl or BOPP film"),
            ("Colours fade outdoors", "No UV protection", "Add UV lamination"),
            ("Scratches and scuffs", "No laminate over the ink", "Add gloss or matte lamination")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<table><thead><tr><th>What you see</th><th>Most likely cause</th><th>The fix</th></tr></thead><tbody>{tr}</tbody></table>
<div class="chips" style="margin-top:18px">
<div class="chip" style="flex:1"><b>Surface</b><i>Textured, curved, oily and cold surfaces need a different adhesive.</i></div>
<div class="chip" style="flex:1"><b>Material</b><i>Paper fails where film survives. Water is the usual killer.</i></div>
<div class="chip" style="flex:1"><b>Lamination</b><i>It stops UV, moisture and scuffing in one extra pass.</i></div></div>'''

spec("peel-fade-fix", 1240, 700, kicker="Troubleshooting",
     title="Stickers peel, fade or smudge?<br>Four causes, four fixes",
     sub="Almost every sticker failure traces back to one of these four decisions made before printing.",
     body=peel_body())

# 13 --------------------------------------------------------- artwork checklist
def art_body():
    rows = [("File format", "AI, PDF or EPS; 300 dpi PNG also works", "Vector stays sharp at any size"),
            ("Resolution", "300 dpi at the final print size", "Lower resolution prints blurry"),
            ("Bleed", "Extend the background past the cut line", "No white slivers if the cut shifts"),
            ("Safe area", "Keep text and logos off the cut edge", "Nothing important gets trimmed"),
            ("Cut line", "One path on its own layer", "The cutter follows it exactly"),
            ("Fonts", "Convert text to outlines", "No missing or substituted fonts"),
            ("Colour", "CMYK plus Pantone for brand colours", "Predictable colour on press")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<table><thead><tr><th>Checklist item</th><th>What to do</th><th>Why it matters</th></tr></thead><tbody>{tr}</tbody></table>
<div class="chips" style="margin-top:18px">
<div class="chip" style="flex:1"><b>Free proof</b><i>Every order gets a cut-line proof before printing.</i></div>
<div class="chip" style="flex:1"><b>No rebuild fee</b><i>A clean file means we print the same day it is approved.</i></div></div>'''

spec("artwork-checklist", 1240, 760, kicker="Ordering &amp; pricing",
     title="The sticker artwork checklist",
     sub="Seven items that decide whether your file prints right the first time. Miss one and the order comes back to you.",
     body=art_body())

# 14 --------------------------------------------------------- roll vs sheet
def roll_body():
    rows = [("Time per bottle, hand applied sheet", 100, "About 15 seconds"),
            ("Time per bottle, roll with a dispenser", 34, "About 5 seconds"),
            ("Time per bottle, roll on a machine", 8, "About 1 second")]
    body = ""
    for i, (t, pct, v) in enumerate(rows, 1):
        body += (f'<div class="rank"><div class="n">{i:02d}</div><div class="t">{t}<i>{v} per unit</i></div>'
                 f'<div class="bar"><span style="width:{pct}%"></span></div></div>')
    rows2 = [("Unit price at 500 pcs", "High", "Medium"), ("Unit price at 5,000 pcs", "Very high", "Lowest"),
             ("Peel speed", "Slow", "Fast"), ("Machine compatible", "No", "Yes"),
             ("Waste removal", "Manual", "Automatic, matrix removed")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows2)
    return f'''<div style="margin-bottom:20px">{body}</div>
<table><thead><tr><th>Feature</th><th>Sheet labels</th><th>Roll labels</th></tr></thead><tbody>{tr}</tbody></table>'''

spec("roll-vs-sheet", 1240, 760, kicker="Formats &amp; shapes",
     title="Roll labels vs. sheet labels",
     sub="Same material, same print. The format changes how fast you apply and what you pay per unit.",
     body=roll_body())

# 15 --------------------------------------------------------- sustainability
def eco_body():
    items = [("FSC certified paper", "Chain of custody from forest to press, so the claim is auditable."),
             ("Soy-based ink", "Renewable, lower VOC than conventional ink, and de-inks more easily."),
             ("Wash-off adhesive", "Lets bottles be washed and reused instead of landfilled with the label."),
             ("Avoid mixed materials", "A paper label on a plastic bottle is harder to recycle than either alone."),
             ("Thin FSC manual paper", "Cuts pack weight, which cuts shipping emissions and freight cost.")]
    chips = "".join(f'<div class="chip" style="flex:1 1 46%"><b>{a}</b><i>{b}</i></div>' for a, b in items)
    return f'''<div class="chips">{chips}</div>
<div class="panel win" style="margin-top:18px"><span class="tag">Say it precisely</span>
<h3 style="font-size:23px;line-height:1.25">"FSC certified paper with soy-based ink" is a fact. "Eco-friendly sticker" is not.</h3>
<ul><li>Buyers and auditors ask for the certificate number</li><li>Recyclability depends on the whole pack, not the label alone</li></ul></div>'''

spec("sustainable-labels", 1240, 720, kicker="Sustainability",
     title="FSC paper and soy ink:<br>what you can actually claim",
     sub="Five levers that make a label more sustainable, and the wording that survives a buyer's audit.",
     body=eco_body())

# 16 --------------------------------------------------------- variable data
def vdp_body():
    rows = [("Anti-counterfeiting", "Unique serial plus QR", "Verifiable authenticity per unit"),
            ("Batch and expiry", "Batch code, date, lot", "Traceability and recall control"),
            ("Personalisation", "Customer name or number", "Gifts, memberships, events"),
            ("Promotions", "Unique prize URL", "Measurable scan-to-win campaigns")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<table><thead><tr><th>Use case</th><th>What is printed</th><th>What it gives you</th></tr></thead><tbody>{tr}</tbody></table>
<div class="chips" style="margin-top:18px">
<div class="chip" style="flex:1"><b>No plates</b><i>Digital means a different code on every label at no extra setup.</i></div>
<div class="chip" style="flex:1"><b>Data in, labels out</b><i>Send a CSV or serial range and we print straight from it.</i></div>
<div class="chip" style="flex:1"><b>Verify at the end</b><i>Codes can be scanned back to confirm the sequence.</i></div></div>'''

spec("variable-data", 1240, 700, kicker="Printing technology",
     title="Variable data: a different QR code<br>on every label",
     sub="Digital printing removes the plate, so uniqueness costs almost nothing. The value is in what you print.",
     body=vdp_body())

# 17 --------------------------------------------------------- screen vs flexo
def screen_body():
    rows = [("Speed", "Very fast", "Medium"),
            ("Tactile feel", "Flat", "High build, raised"),
            ("Opacity", "Medium", "High, solid white"),
            ("Durability", "Good", "Very good, including outdoor"),
            ("Best use", "Long runs, full colour", "Premium effects, spot white, heavy duty")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<table><thead><tr><th>Feature</th><th>Flexo</th><th>Screen printing</th></tr></thead><tbody>{tr}</tbody></table>
<div class="chips" style="margin-top:18px">
<div class="chip" style="flex:1"><b>Braille and raised ink</b><i>Only a thick ink deposit gives a readable tactile dot.</i></div>
<div class="chip" style="flex:1"><b>White on clear film</b><i>Screen lays an opaque white a flexo unit cannot match.</i></div>
<div class="chip" style="flex:1"><b>Outdoor and chemical</b><i>Thicker ink resists sun, solvent and abrasion longer.</i></div></div>'''

spec("screen-vs-flexo", 1240, 720, kicker="Printing technology",
     title="Screen printing vs. flexo",
     sub="Flexo wins on speed and cost. Screen wins whenever the label has to be felt, be opaque, or survive abuse.",
     body=screen_body())

# 18 --------------------------------------------------------- compare quotes
def quotes_body():
    rows = [("Material", "Exact film or paper name, e.g. white BOPP vs. white vinyl", "Different films can differ a lot in cost"),
            ("Size &amp; shape", "Finished size in mm and the cut type", "Bigger or complex shapes use more stock"),
            ("Quantity", "Price per piece at each tier you asked for", "Setup cost is spread over the run"),
            ("Finish", "Lamination, foil, spot UV or none", "Each finish adds a machine pass"),
            ("Format", "Sheets, single die-cut or rolls (core, direction)", "Rolls for machines need extra spec"),
            ("Proof &amp; samples", "Is a proof included? Who pays samples?", "Hidden extras show up later"),
            ("Shipping", "Price to your door, not just ex-works", "Freight can change the total")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<table><thead><tr><th>Line item</th><th>Ask the supplier to state</th><th>Why it moves the price</th></tr></thead>
<tbody>{tr}</tbody></table>
<div class="chips" style="margin-top:18px">
<div class="chip" style="flex:1"><b>Same spec first</b><i>Send every supplier one identical spec sheet.</i></div>
<div class="chip" style="flex:1"><b>Compare landed cost</b><i>Unit price + setup + samples + freight.</i></div>
<div class="chip" style="flex:1"><b>Cheapest is a question</b><i>Ask what was left out before you choose it.</i></div></div>'''

spec("compare-quotes", 1240, 760, kicker="Ordering &amp; pricing",
     title="How to compare<br>sticker quotes fairly",
     sub="Most quotes look different because they price different stickers. Line them up item by item before you compare the total.",
     body=quotes_body())

# 19 --------------------------------------------------------- order overseas safely
def overseas_body():
    rows = [("Wrong material arrives", "Name the exact film and finish in writing", "Ask for samples on your real product"),
            ("Colour or cut is off", "Approve a cut-line proof before printing", "Keep the approved proof as the reference"),
            ("Date slips", "Get the production date on the invoice", "Book shipping when you approve the proof"),
            ("Supplier is not a factory", "Ask for factory photos and certificates", "Video call from the production floor"),
            ("Payment risk", "Start with samples or a small first order", "Use a payment method with records")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<table><thead><tr><th>Risk</th><th>Prevent it</th><th>Check it</th></tr></thead><tbody>{tr}</tbody></table>
<div class="two" style="margin-top:20px">
<div class="panel win"><span class="tag">Green flags</span><h3>Signs of a real factory</h3>
<ul><li>Free proof before printing</li><li>Samples offered before bulk</li><li>Clear dates in writing</li></ul></div>
<div class="panel"><span class="tag">Red flags</span><h3>Slow down if you see</h3>
<ul><li>No proof, &ldquo;just trust us&rdquo;</li><li>Vague material names</li><li>Full payment before any sample</li></ul></div></div>'''

spec("order-overseas", 1240, 800, kicker="Ordering &amp; pricing",
     title="Ordering stickers from overseas<br>without getting burned",
     sub="Five risks cause almost every bad overseas order. Each one has a simple step that prevents it.",
     body=overseas_body())

# 20 --------------------------------------------------------- common sizes
def sizes_body():
    rows = [("25 &times; 25 mm", "Seals, tiny logos, thank-you stickers", "Keep text above 6 pt"),
            ("40 &times; 40 mm", "QR codes, social handles", "Leave a 2 mm quiet zone"),
            ("50 &times; 50 mm", "Product seals, brand marks", "Needs a simple shape"),
            ("60 &times; 40 mm", "Small bottles, jars, tins", "Two lines of text maximum"),
            ("70 &times; 50 mm", "Cosmetic bottles, sauces, candles", "The workhorse label size"),
            ("90 &times; 55 mm", "Address and shipping labels", "Room for barcode and address"),
            ("100 &times; 100 mm", "Boxes, mailers, pouches", "Good for a short ingredient list"),
            ("A4 / A5 sheet", "Multi-design sheets, handouts", "One sheet, many designs")]
    tr = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<table><thead><tr><th>Common size</th><th>Usually used for</th><th>Watch out for</th></tr></thead>
<tbody>{tr}</tbody></table>
<div class="chips" style="margin-top:18px">
<div class="chip" style="flex:1"><b>Measure the surface</b><i>Leave 3&ndash;5 mm of margin on every side.</i></div>
<div class="chip" style="flex:1"><b>Match the curve</b><i>On small bottles the label wraps, so keep art centred.</i></div>
<div class="chip" style="flex:1"><b>Round up to a standard die</b><i>A stock size avoids a new cutting die.</i></div></div>'''

spec("common-sizes", 1240, 800, kicker="Formats &amp; shapes",
     title="Common sticker and<br>label sizes explained",
     sub="Most orders fit one of eight sizes. Start from the surface you are labelling, not from a number in a template.",
     body=sizes_body())

# 21 --------------------------------------------------------- label test before bulk
def test_body():
    rows = [("Cold test", "24 hours in a freezer, then straight into use", "No lifting at the edges"),
            ("Water test", "Submerge for 24 hours, then rub the surface", "Print stays sharp, film stays down"),
            ("Oil test", "Wipe with cooking oil, leave for an hour", "No bleed, no curling"),
            ("Abrasion test", "Rub 20 times with a thumb or cloth", "No scuffing through the print"),
            ("Time test", "Leave on the real product for one week", "No shrinkage or yellowing")]
    tr = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<table><thead><tr><th>Test</th><th>How to run it</th><th>Pass looks like</th></tr></thead><tbody>{tr}</tbody></table>
<div class="two" style="margin-top:20px">
<div class="panel win"><span class="tag">Do this</span><h3>Test on your own product</h3>
<ul><li>Use the real bottle, jar or box</li><li>Clean the surface as you normally would</li><li>Test at the temperature you store at</li></ul></div>
<div class="panel"><span class="tag">Not this</span><h3>Judging from a flat sample</h3>
<ul><li>A sample on a desk proves nothing</li><li>A photo cannot show edge lift</li><li>One hour is not a week</li></ul></div></div>'''

spec("label-test", 1240, 780, kicker="Troubleshooting",
     title="Test a label before<br>you order in bulk",
     sub="Five tests, one week, and a real product. This is the cheapest insurance in a label order.",
     body=test_body())

# 22 --------------------------------------------------------- hand application
def apply_body():
    steps = [("1", "Start clean", "Wipe the surface and let it dry. Dust and oil are the main cause of bubbles."),
             ("2", "Peel a corner only", "Bend the backing away from the sticker instead of lifting the whole sticker."),
             ("3", "Place the top edge first", "Anchor the top edge, then let the rest fall into place."),
             ("4", "Squeeze outwards", "Push from the centre to the edges with a thumb or a felt edge."),
             ("5", "Work in small sections", "On large labels, apply 30 mm at a time and smooth as you go.")]
    body = ""
    for n, t, p in steps:
        body += f'<div class="step"><b>{n}. {t}</b><p>{p}</p></div>'
    return f'''<div class="two" style="align-items:start"><div class="tl">{body}</div>
<div class="panel win"><span class="tag">Fix a bubble you already have</span>
<h3 style="font-size:24px;line-height:1.2;margin-bottom:10px">Small bubble</h3>
<p style="font-size:17px;line-height:1.6">Press it towards the nearest edge with a thumb. Most small bubbles flatten within a day.</p>
<h3 style="font-size:24px;line-height:1.2;margin:16px 0 10px">Large bubble</h3>
<p style="font-size:17px;line-height:1.6">Prick the edge with a pin, press flat, and smooth outwards. Never lift a whole label to reapply it.</p></div></div>'''

spec("hand-application", 1240, 740, kicker="Troubleshooting",
     title="How to apply stickers<br>by hand without bubbles",
     sub="Bubbles are almost always trapped air from a rushed peel, not a problem with the sticker itself.",
     body=apply_body())

# 23 --------------------------------------------------------- cosmetics packaging
def cosmetic_body():
    rows = [("Clear BOPP", "No-label look on glass and PET", "Needs white ink under the artwork"),
            ("White BOPP", "Opaque front label on coloured bottles", "Cheapest strong option"),
            ("Textured / matte", "Premium skincare feel", "Slightly lower scuff resistance"),
            ("Foil or holographic", "Accent labels on gift sets", "Best with bold simple shapes")]
    tr = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<table><thead><tr><th>Material</th><th>Why cosmetics brands choose it</th><th>Trade-off</th></tr></thead>
<tbody>{tr}</tbody></table>
<div class="chips" style="margin-top:18px">
<div class="chip" style="flex:1"><b>Small bottles</b><i>50&ndash;70 mm wide labels carry a brand and two lines.</i></div>
<div class="chip" style="flex:1"><b>Shower and bath</b><i>Oily surfaces need a film label, not paper.</i></div>
<div class="chip" style="flex:1"><b>Ingredient text</b><i>Small type prints cleanly on white film.</i></div>
<div class="chip" style="flex:1"><b>Samples and sets</b><i>Foil accents lift a small sachet or jar.</i></div></div>'''

spec("cosmetics-labels", 1240, 720, kicker="By application",
     title="Labels for cosmetics<br>and skincare packaging",
     sub="Bathrooms, oily fingers and small bottles. The film decides whether the label still looks new after a month.",
     body=cosmetic_body())

# 24 --------------------------------------------------------- booklet labels
def booklet_body():
    rows = [
        ("Top face ply (outer)", "Brand logo, product name, 'Peel here' tab", "Waterproof BOPP or laminated film; peels smoothly"),
        ("Inside top ply (page 2)", "Secondary language, directions, hidden QR", "Printed on reverse or inner laminated layer"),
        ("Base ply (page 3)", "INCI ingredients, warnings, lot / batch code", "Permanently bonded to the bottle or jar"),
        ("Hinge strip (4–6 mm)", "Permanent anchor edge (keep clear of text)", "Holds top ply attached for repeated resealing"),
        ("Dry-peel starter tab", "Small non-tacky lift corner", "Easy fingernail opening without tearing"),
    ]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<table><thead><tr><th>Layer / Zone</th><th>What Goes On It</th><th>Function</th></tr></thead><tbody>{tr}</tbody></table>
<div class="chips" style="margin-top:18px">
<div class="chip" style="flex:1"><b>5 mm Hinge Rule</b><i>Keep tiny text off the fold strip so copy stays legible.</i></div>
<div class="chip" style="flex:1"><b>No Tab Overlap</b><i>On 360&deg; wraps, overlap on the hinge side, never the lift tab.</i></div>
<div class="chip" style="flex:1"><b>Machine Ready</b><i>Supplied on 76 mm cores for standard round-bottle labelers.</i></div></div>'''

spec("booklet-labels", 1240, 760, kicker="Extended content labels",
     title="Anatomy of a 2-ply<br>peel-and-read booklet label",
     sub="Fit 2&ndash;3&times; more multi-language ingredients and warnings onto small 30 ml bottles without adding an outer folding carton.",
     body=booklet_body())

# 25 --------------------------------------------------------- uv transfer vs clear
def uv_transfer_body():
    rows = [
        ("Background film", '<span class="yes">None (carrier peels away)</span>', "Transparent film across cut shape"),
        ("Tactile finish", '<span class="yes">Raised 3D gloss or metallic</span>', "Smooth, flat laminated film"),
        ("Application speed", '<span class="mid">Hand rub-on (piece by piece)</span>', '<span class="yes">Fast (hand or roll labeler)</span>'),
        ("Disconnected letters", '<span class="yes">Held in exact spacing by carrier</span>', "Held together on one clear shape"),
        ("Best surfaces", "Matte rigid boxes, glass, metal, acrylic", "Bottles, jars, pouches, squeeze tubes"),
    ]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<table><thead><tr><th>Feature</th><th>UV Transfer Decals</th><th>Clear Vinyl / Clear BOPP</th></tr></thead><tbody>{tr}</tbody></table>
<div class="two" style="margin-top:18px">
<div class="panel win"><span class="tag">Pick UV Transfer When</span><h3>Zero film edge matters</h3><ul><li>Matte black luxury boxes &amp; PR kits</li><li>Small-batch drinkware &amp; hard housings</li><li>Delicate disconnected script logos</li></ul></div>
<div class="panel"><span class="tag">Pick Clear Stickers When</span><h3>Speed &amp; volume matter</h3><ul><li>500+ retail bottles on roll applicators</li><li>Squeeze tubes or curved flexible pouches</li><li>Fast hand-peel fulfillment lines</li></ul></div></div>'''

spec("uv-transfer-vs-clear", 1240, 820, kicker="Formats &amp; finishes",
     title="UV transfer decals vs.<br>clear vinyl &amp; BOPP stickers",
     sub="Both put your logo directly onto glass, metal or dark boxes &mdash; but they look and apply very differently.",
     body=uv_transfer_body())

# 26 --------------------------------------------------------- pi pcb labels
def pi_pcb_body():
    rows = [
        ("BOPP / Vinyl (PVC)", '<span class="no">Melts &amp; shrinks above 80&ndash;100 &deg;C</span>', "Outer cartons only &mdash; never on boards"),
        ("Standard PET", '<span class="mid">Distorts around 150&ndash;180 &deg;C</span>', "Post-assembly housings &amp; power bricks"),
        ("Polyimide (PI) film", '<span class="yes">Stable through 260&ndash;300 &deg;C reflow</span>', "Direct top/bottom SMT &amp; wave PCB tracking"),
    ]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<table><thead><tr><th>Substrate</th><th>Lead-Free SMT Reflow (260 &deg;C+)</th><th>Typical Electronics Role</th></tr></thead><tbody>{tr}</tbody></table>
<div class="chips" style="margin-top:18px">
<div class="chip" style="flex:1"><b>1 mil (25 &mu;m) PI</b><i>Ultra-low profile for tight clearance &amp; auto SMT feeders.</i></div>
<div class="chip" style="flex:1"><b>2 mil (50 &mu;m) PI</b><i>Extra stiffness for manual tweezer placement.</i></div>
<div class="chip" style="flex:1"><b>Resin Ribbon + 2D</b><i>Full-resin thermal transfer keeps 5&times;5 mm DataMatrix crisp through flux wash.</i></div>
<div class="chip" style="flex:1"><b>ESD Option</b><i>Low-static topcoat &amp; silicone adhesive protect sensitive CMOS/RF boards.</i></div></div>'''

spec("pi-pcb-labels", 1240, 720, kicker="Electronics traceability",
     title="High-temperature polyimide<br>(PI) PCB labels for SMT reflow",
     sub="Standard films char or curl inside lead-free solder ovens. Match film thickness, silicone adhesive and resin ribbon to your oven profile.",
     body=pi_pcb_body())

# 27 --------------------------------------------------------- cable flag vs wrap
def cable_body():
    rows = [
        ("Construction", "White print zone + clear film tail", "Two wings folded adhesive-to-adhesive"),
        ("Profile on wire", '<span class="yes">Flush cylinder (pulls through conduit)</span>', "Flat projecting tag for instant reading"),
        ("Print protection", '<span class="yes">Clear tail over-wraps &amp; seals print</span>', "Laminated face; stays off tight bends"),
        ("Best wire diameter", "3 mm to 18 mm+ power, Cat6, harness", "1.6&ndash;3 mm fiber jumpers &amp; patch cords"),
        ("Silicone / nylon cord", '<span class="mid">Needs film-to-film overlap</span>', '<span class="yes">Self-bonding wings never rely on cord tack</span>'),
    ]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<table><thead><tr><th>Decision Factor</th><th>Self-Laminating Wrap</th><th>P-Type / T-Type Flag Label</th></tr></thead><tbody>{tr}</tbody></table>
<div class="chips" style="margin-top:18px">
<div class="chip" style="flex:1"><b>Wrap Sizing Rule</b><i>Total length &ge; 3&ndash;3.5&times; cable circumference (&pi;&times;OD) so clear tail seals over print.</i></div>
<div class="chip" style="flex:1"><b>Example: 6 mm Cat6</b><i>Circumference ~19 mm &rarr; use 25 mm wide &times; 50&ndash;65 mm tall wrap.</i></div>
<div class="chip" style="flex:1"><b>Pre-Printed Rolls</b><i>Sequential rack/port IDs (PN03-001) or blank thermal-transfer rolls.</i></div></div>'''

spec("cable-flag-vs-wrap", 1240, 780, kicker="Wire &amp; harness ID",
     title="Wire &amp; cable labels:<br>flag vs. self-laminating wrap",
     sub="Ordinary stickers spring open on narrow cables. Choose wrap-around tails for conduit abrasion or self-bonding flags for thin patch cords.",
     body=cable_body())

# 28 --------------------------------------------------------- wash-off recyclable
def washoff_body():
    rows = [
        ("Clear PET bottles", "White/Clear BOPP + caustic wash-off", '<span class="yes">BOPP (&lt;1.0 g/cm&sup3;) floats away from sinking PET (1.38)</span>'),
        ("Returnable glass", "Wash-off film or wet-strength paper", '<span class="yes">Releases intact in 65&ndash;85 &deg;C alkaline bottle washer</span>'),
        ("PP / HDPE jars", "Mono-material BOPP or PE film", '<span class="yes">Same polyolefin polymer family as container &amp; cap</span>'),
        ("Cardboard cartons", "Uncoated FSC kraft/paper + aqueous varnish", '<span class="yes">Repulps cleanly with zero plastic laminate</span>'),
    ]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return f'''<table><thead><tr><th>Container Stream</th><th>Recycling-Friendly Label</th><th>Why It Separates Cleanly</th></tr></thead><tbody>{tr}</tbody></table>
<div class="chips" style="margin-top:18px">
<div class="chip" style="flex:1"><b>Ice-Bucket Safe</b><i>Caustic wash-off stays waterproof in cold water &amp; fridges; releases only in hot alkaline baths.</i></div>
<div class="chip" style="flex:1"><b>Skip PVC on PET</b><i>Dense PVC sinks alongside PET flakes and contaminates recycled rPET resin.</i></div></div>'''

spec("wash-off-recyclable", 1240, 720, kicker="Design for recycling",
     title="Wash-off &amp; recyclable<br>bottle label matching guide",
     sub="Match label density and adhesive release to your container stream so bottles survive cold use yet recycle cleanly.",
     body=washoff_body())

# 29 --------------------------------------------------------- unwind direction chart
def _unwind_svg(num, rot, wind_in=False):
    fill_lbl = "#e8f8f4" if not wind_in else "#eef2f4"
    stroke_lbl = "#00916f" if not wind_in else "#5f6b70"
    dash = 'stroke-dasharray="4,3"' if wind_in else ""
    rx, ry, rw, rh = (65, 63, 50, 56) if abs(rot) == 90 else (56, 68, 68, 44)
    return f'''<svg viewBox="0 0 180 150" width="100%" height="132" style="display:block;margin:0 auto 6px">
      <ellipse cx="90" cy="40" rx="46" ry="22" fill="#dfe6e9" stroke="#1f2a2e" stroke-width="2.2"/>
      <ellipse cx="90" cy="40" rx="18" ry="8.5" fill="#fff" stroke="#1f2a2e" stroke-width="2"/>
      <path d="M44,40 L44,126 L136,126 L136,40" fill="#f7f9fa" stroke="#1f2a2e" stroke-width="2"/>
      <ellipse cx="90" cy="40" rx="46" ry="22" fill="#eef2f4" stroke="#1f2a2e" stroke-width="2.2"/>
      <ellipse cx="90" cy="40" rx="18" ry="8.5" fill="#fff" stroke="#1f2a2e" stroke-width="2"/>
      <rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" rx="5" fill="{fill_lbl}" stroke="{stroke_lbl}" stroke-width="2" {dash}/>
      <g transform="translate(90,91) rotate({rot})">
        <text x="0" y="5" text-anchor="middle" font-family="Oswald,sans-serif" font-size="14.5" font-weight="700" fill="#1f2a2e">ABC &#8593;</text>
      </g>
      <path d="M90,129 L90,145 M84,139 L90,146 L96,139" stroke="#00b894" stroke-width="2.6" fill="none" stroke-linecap="round"/>
    </svg>'''

def unwind_body():
    out_items = [
        ("#1 Top Off", 180, False, "Top edge feeds first"),
        ("#2 Bottom Off", 0, False, "Bottom edge feeds first"),
        ("#3 Right Off", -90, False, "Right side feeds first"),
        ("#4 Left Off", 90, False, "Left side feeds first"),
    ]
    in_items = [
        ("#5 Top In", 180, True, "Inside wind, top first"),
        ("#6 Bottom In", 0, True, "Inside wind, bottom first"),
        ("#7 Right In", -90, True, "Inside wind, right first"),
        ("#8 Left In", 90, True, "Inside wind, left first"),
    ]
    def row_html(items, badge):
        cards = ""
        for name, rot, wi, desc in items:
            cards += (f'<div style="background:#fff;border:1.5px solid {"#00b894" if not wi else "#cfd8dc"};'
                      f'border-radius:12px;padding:12px 10px;text-align:center">'
                      f'<span style="font-size:11px;font-weight:700;color:{"#00916f" if not wi else "#5f6b70"};'
                      f'text-transform:uppercase;letter-spacing:1px">{badge}</span>'
                      f'{_unwind_svg(name, rot, wi)}'
                      f'<b style="font-family:Oswald,sans-serif;font-size:20px;display:block">{name}</b>'
                      f'<span style="font-size:13.5px;color:#5f6b70">{desc}</span></div>')
        return f'<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:14px">{cards}</div>'
    return (row_html(out_items, "Wind Out (Face Outside)") +
            row_html(in_items, "Wind In (Face Inside)") +
            '''<div class="chips" style="margin-top:8px">
            <div class="chip" style="flex:1"><b>3" Core (76 mm)</b><i>Standard for inline &amp; semi-auto bottle labelers.</i></div>
            <div class="chip" style="flex:1"><b>1" Core (25 mm)</b><i>Compact rolls for desktop printers &amp; hand dispensers.</i></div>
            <div class="chip" style="flex:1"><b>Most Common: #3 &amp; #4</b><i>Horizontal bottle wrap applicators usually feed #3 or #4.</i></div></div>''')

spec("unwind-direction-chart", 1240, 860, kicker="Roll specification",
     title="Roll label unwind chart (#1&ndash;#8)<br>&amp; core sizing at a glance",
     sub="Arrow shows label web travel off the roll. Confirm #1&ndash;#8 before printing so your applicator never applies labels upside down.",
     body=unwind_body())

# 30 --------------------------------------------------------- tamper evident types
def tamper_body():
    svg = '''<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-bottom:18px">
      <div class="panel win" style="padding:20px">
        <span class="tag">1. Full-Transfer VOID</span>
        <svg viewBox="0 0 300 120" width="100%" height="110"><rect x="10" y="72" width="280" height="36" rx="6" fill="#dfe6e9"/>
          <text x="30" y="96" font-family="Oswald" font-size="18" font-weight="700" fill="#c0392b">VOID   OPENED   VOID</text>
          <path d="M10,72 L155,72 L245,22 L100,22 Z" fill="#1f2a2e" opacity=".9"/>
          <text x="65" y="54" font-family="Oswald" font-size="15" fill="#6fe0c4">PEELING FILM &#8599;</text></svg>
        <h3>Leaves alert text behind</h3>
        <p style="font-size:15px;color:#5f6b70;margin-top:4px">Splits on removal &mdash; bold VOID / OPENED pattern stays bonded to shipping cartons &amp; pouches.</p>
      </div>
      <div class="panel" style="padding:20px">
        <span class="tag">2. Non-Residue VOID</span>
        <svg viewBox="0 0 300 120" width="100%" height="110"><rect x="10" y="72" width="280" height="36" rx="6" fill="#eef2f4" stroke="#cfd8dc"/>
          <text x="32" y="95" font-family="Inter" font-size="14" font-weight="600" fill="#00916f">Clean surface &mdash; zero sticky glue</text>
          <path d="M18,70 L165,70 L255,18 L108,18 Z" fill="#2980b9"/>
          <text x="82" y="50" font-family="Oswald" font-size="16" font-weight="700" fill="#fff">OPEN VOID</text></svg>
        <h3>Reveals inside film only</h3>
        <p style="font-size:15px;color:#5f6b70;margin-top:4px">Message appears in the lifted seal without marring electronics, glass, metal or painted doors.</p>
      </div>
      <div class="panel" style="padding:20px">
        <span class="tag">3. Destructible Vinyl</span>
        <svg viewBox="0 0 300 120" width="100%" height="110"><rect x="10" y="72" width="280" height="36" rx="6" fill="#dfe6e9"/>
          <rect x="28" y="48" width="140" height="26" rx="3" fill="#fff" stroke="#1f2a2e" stroke-width="2"/>
          <polygon points="175,44 198,34 205,52 182,60" fill="#fff" stroke="#c0392b" stroke-width="2"/>
          <polygon points="208,28 232,22 236,40 214,44" fill="#fff" stroke="#c0392b" stroke-width="2"/>
          <polygon points="196,62 222,56 226,70 202,72" fill="#fff" stroke="#c0392b" stroke-width="2"/>
          <text x="44" y="66" font-family="Oswald" font-size="14" fill="#1f2a2e">SN: 004918</text></svg>
        <h3>Fragments into tiny chips</h3>
        <p style="font-size:15px;color:#5f6b70;margin-top:4px">Brittle cast film shatters at the edge &mdash; stops serial-number &amp; warranty-tag swapping.</p>
      </div>
    </div>'''
    rows = [
        ("Shipping cartons &amp; pharma boxes", "Full-Transfer VOID PET or paper seal", "Instant visible evidence on cardboard/film"),
        ("Devices, lenses &amp; cosmetic compacts", "Non-Residue (Dry-Peel) VOID PET", "Tamper proof without sticky cleanup"),
        ("PCB warranty &amp; calibration tags", "Ultra-Destructible Vinyl", "Cannot be lifted intact with heat or blades"),
    ]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return svg + f"<table><thead><tr><th>Target Surface</th><th>Recommended Seal</th><th>Why Buyers Pick It</th></tr></thead><tbody>{tr}</tbody></table>"

spec("tamper-evident-types", 1240, 820, kicker="Security &amp; anti-tamper",
     title="Tamper-evident labels:<br>3 ways to stop unauthorized opening",
     sub="Pick how the seal breaks based on whether sticky residue is welcome on the package or must come off clean.",
     body=tamper_body())

# 31 --------------------------------------------------------- vial edge lifting
def vial_body():
    diag = '''<div class="two" style="margin-bottom:18px">
      <div class="panel" style="border:2px solid #e6b0aa;background:#fff9f8">
        <span class="tag" style="color:#c0392b">Why Edges Lift ("Flagging")</span>
        <svg viewBox="0 0 460 150" width="100%" height="138">
          <circle cx="230" cy="82" r="46" fill="#eef2f4" stroke="#1f2a2e" stroke-width="2.5"/>
          <text x="230" y="86" text-anchor="middle" font-family="Oswald" font-size="12.5" fill="#5f6b70">10&ndash;20 mm Vial</text>
          <path d="M140,36 Q184,36 184,82 A46,46 0 0,0 276,82 Q276,36 320,36" fill="none" stroke="#c0392b" stroke-width="5" stroke-linecap="round"/>
          <text x="64" y="28" font-family="Inter" font-size="13" font-weight="700" fill="#c0392b">Stiff film springs flat &#8593;</text>
          <text x="296" y="28" font-family="Inter" font-size="13" font-weight="700" fill="#c0392b">&#8593; Wing lifts in 24h</text>
        </svg>
        <h3>Thick facestock + wrong grain</h3>
        <ul><li>Thick vinyl/paper acts like a coiled spring on &lt;25 mm tubes</li><li>Heavy gloss laminate doubles film stiffness</li><li>Silicone mold release or oil weakens initial tack</li></ul>
      </div>
      <div class="panel win">
        <span class="tag">How Factory Vial Labels Stay Flat</span>
        <svg viewBox="0 0 460 150" width="100%" height="138">
          <circle cx="230" cy="82" r="46" fill="#e8f8f4" stroke="#1f2a2e" stroke-width="2.5"/>
          <text x="230" y="86" text-anchor="middle" font-family="Oswald" font-size="12.5" fill="#00916f">Tight Conform</text>
          <circle cx="230" cy="82" r="51" fill="none" stroke="#00b894" stroke-width="4.5"/>
          <path d="M230,26 L248,32" stroke="#00916f" stroke-width="4.5" stroke-linecap="round"/>
          <text x="260" y="32" font-family="Inter" font-size="13" font-weight="700" fill="#00916f">Thin BOPP/PE + 3 mm overlap</text>
        </svg>
        <h3>Thin conformable film + mandrel tack</h3>
        <ul><li>Thin BOPP/PE or thin paper with UV varnish instead of thick lam</li><li>Grain direction aligned parallel to the bottle height</li><li>Full-wrap 2&ndash;3 mm film-on-film overlap locks the tail down</li></ul>
      </div>
    </div>'''
    return diag + '''<div class="chips">
      <div class="chip" style="flex:1"><b>&le;15 mm Vials</b><i>Use thin film + UV varnish + 3 mm overlap tail.</i></div>
      <div class="chip" style="flex:1"><b>16&ndash;25 mm Dropper</b><i>50 &mu;m BOPP + tight-mandrel adhesive; keep 2 mm gap or overlap.</i></div>
      <div class="chip" style="flex:1"><b>Too Much Copy?</b><i>Switch to a 2-layer peel-and-read booklet label.</i></div></div>'''

spec("vial-edge-lifting", 1240, 780, kicker="Small-diameter containers",
     title="10ml&ndash;30ml vial &amp; dropper labels:<br>how to stop edge lifting",
     sub="On narrow glass and HDPE tubes, stiffness beats glue. Lower the facestock memory first, then lock the seam.",
     body=vial_body())

# 32 --------------------------------------------------------- digital vs rotary die
def diecut_body():
    flow = '''<div style="display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin-bottom:20px">
      <div class="chip" style="text-align:center;border-top:4px solid #00b894"><b>1. Unwind &amp; Lam</b><i>Cold gloss/matte film shields print</i></div>
      <div class="chip" style="text-align:center;border-top:4px solid #00b894"><b>2. CCD Mark Scan</b><i>Reads black eye-marks for precision</i></div>
      <div class="chip" style="text-align:center;border-top:4px solid #00b894"><b>3. Servo Blades</b><i>4+ carbide heads cut any vector path</i></div>
      <div class="chip" style="text-align:center;border-top:4px solid #00b894"><b>4. Waste Matrix</b><i>Strips skeleton cleanly off liner</i></div>
      <div class="chip" style="text-align:center;border-top:4px solid #00b894"><b>5. Roll Slitting</b><i>Splits web into finished 1"/3" cores</i></div>
    </div>'''
    rows = [
        ("Tooling / die fee", '<span class="yes">$0 (cuts straight from AI/PDF vector)</span>', "Steel / flexible magnetic die per shape"),
        ("Shape change time", '<span class="yes">Minutes (load new cut file)</span>', "Wait for die fabrication + cylinder swap"),
        ("Best order profile", "Multi-SKU launches, custom contours, 100&ndash;10,000 pcs", "Single shape repeated at 20,000&ndash;500,000+ pcs"),
        ("Corner &amp; micro-detail", "Great for custom logos &amp; sample runs", '<span class="yes">Fastest linear speed on high-volume webs</span>'),
    ]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return flow + f"<table><thead><tr><th>Comparison</th><th>Digital Servo-Blade Finisher</th><th>Rotary Steel / Magnetic Die</th></tr></thead><tbody>{tr}</tbody></table>"

spec("digital-vs-rotary-die", 1240, 740, kicker="Converting &amp; machinery",
     title="Digital blade die-cutting vs.<br>rotary steel dies",
     sub="How roll-to-roll digital finishers cut any custom sticker contour with zero tooling fees &mdash; and when rotary dies take over.",
     body=diecut_body())

# 33 --------------------------------------------------------- manual binding types
def manual_body():
    cards = '''<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:20px">
      <div class="panel win" style="padding:18px;text-align:center">
        <span class="tag">2&ndash;12 Panels</span>
        <svg viewBox="0 0 180 100" width="100%" height="88"><polyline points="18,78 54,24 90,78 126,24 162,78" fill="none" stroke="#00916f" stroke-width="5" stroke-linejoin="round"/></svg>
        <h3 style="font-size:22px">Z-Fold / Accordion</h3>
        <p style="font-size:14.5px;color:#5f6b70">Single sheet, no staples, ultra-thin stack.</p>
      </div>
      <div class="panel" style="padding:18px;text-align:center">
        <span class="tag">Multi-Language</span>
        <svg viewBox="0 0 180 100" width="100%" height="88"><rect x="34" y="20" width="112" height="62" rx="4" fill="#e8f8f4" stroke="#00916f" stroke-width="3"/><line x1="90" y1="20" x2="90" y2="82" stroke="#00916f" stroke-width="2" stroke-dasharray="4,3"/><line x1="34" y1="51" x2="146" y2="51" stroke="#00916f" stroke-width="2" stroke-dasharray="4,3"/></svg>
        <h3 style="font-size:22px">Map-Fold Insert</h3>
        <p style="font-size:14.5px;color:#5f6b70">Large sheet folded down to thumb-size box cavity.</p>
      </div>
      <div class="panel" style="padding:18px;text-align:center">
        <span class="tag">8&ndash;64 Pages</span>
        <svg viewBox="0 0 180 100" width="100%" height="88"><path d="M24,72 L90,56 L156,72 L156,24 L90,40 L24,24 Z" fill="#f7f9fa" stroke="#1f2a2e" stroke-width="2.5"/><line x1="90" y1="40" x2="90" y2="56" stroke="#00b894" stroke-width="4"/></svg>
        <h3 style="font-size:22px">Saddle-Stitched</h3>
        <p style="font-size:14.5px;color:#5f6b70">2 wire staples on spine; opens flat; 4-page multiples.</p>
      </div>
      <div class="panel" style="padding:18px;text-align:center">
        <span class="tag">64+ Pages</span>
        <svg viewBox="0 0 180 100" width="100%" height="88"><rect x="34" y="26" width="112" height="44" rx="3" fill="#1f2a2e"/><rect x="38" y="62" width="104" height="14" fill="#fff" stroke="#1f2a2e" stroke-width="2"/></svg>
        <h3 style="font-size:22px">Perfect Bound</h3>
        <p style="font-size:14.5px;color:#5f6b70">Glued square spine; durable multi-region catalogs.</p>
      </div>
    </div>'''
    rows = [
        ("Small skincare, pharma &amp; earbud boxes", "Map-Fold or Z-Fold", "60&ndash;80 gsm uncoated offset (folds crisp, low bulk)"),
        ("Appliances, power tools &amp; electronics", "Saddle-Stitched Booklet (8&ndash;64p)", "80&ndash;105 gsm inside + 157&ndash;200 gsm cover"),
        ("Multi-language user guides &amp; catalogs", "Perfect-Bound Book (64p+)", "80&ndash;128 gsm inside + 250 gsm matte/gloss cover"),
    ]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return cards + f"<table><thead><tr><th>Packaging Scenario</th><th>Best Format</th><th>Typical Paper Spec</th></tr></thead><tbody>{tr}</tbody></table>"

spec("manual-binding-types", 1240, 780, kicker="Product manuals &amp; inserts",
     title="Instruction manual formats:<br>Z-fold, map-fold, saddle-stitch &amp; perfect bound",
     sub="Match page count and paper weight to your retail box cavity so inserts never bulge the carton.",
     body=manual_body())

# ---------------------------------------------------------------- render
def render(s):
    html = TMP / f"{s['key']}.html"
    html.write_text(page(s["w"], s["h"], s["kicker"], s["title"], s["sub"], s["body"]), encoding="utf-8")
    png = TMP / f"{s['key']}.png"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", "--default-background-color=FFFFFFFF",
                    f"--window-size={s['w']},2600", f"--screenshot={png}", html.as_uri()],
                   check=True, capture_output=True, timeout=90)
    im = Image.open(png).convert("RGB")
    ink = Image.eval(im, lambda v: 255 - v).getbbox()
    if not ink: sys.exit(f"[error] {s['key']}: blank render")
    im = im.crop((0, 0, im.width, min(im.height, ink[3])))
    target_w = 1800
    im = im.resize((target_w, round(im.height * target_w / im.width)), Image.LANCZOS)
    out = OUT / f"info-{s['key']}.webp"
    im.save(out, "WEBP", quality=84, method=6)
    print(f"[ok] {out.name}  {im.width}x{im.height}  {out.stat().st_size//1024} KB")

if __name__ == "__main__":
    keys = set(sys.argv[1:])
    for s in SPECS:
        if not keys or s["key"] in keys:
            render(s)
    shutil.rmtree(TMP, ignore_errors=True)
