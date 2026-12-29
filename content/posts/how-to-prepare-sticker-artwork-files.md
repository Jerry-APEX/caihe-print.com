---
title: How to Prepare Sticker Artwork Files (Bleed, Cut Line, DPI)
seo_title: Sticker Artwork Files: Bleed, Cut Line, DPI
description: Avoid blurry prints and wrong cuts: file format, 300 dpi, bleed, safe area, vector cut lines and CMYK color setup for custom stickers.
slug: how-to-prepare-sticker-artwork-files
category: ordering
date: 2026-12-07
updated: 2026-12-29
keywords: sticker artwork guidelines, sticker bleed, cut line file, sticker file format, 300 dpi sticker
image: /images/sticker-format-kiss-cut.webp
chart: /images/info-artwork-checklist.webp
summary: Send vector artwork (AI, PDF or EPS) whenever possible, or a 300 dpi raster file at 100% print size. Extend background colors 2 mm past the dieline for bleed, keep important text 2 mm inside the cut path, place the vector cut contour on its own named layer, outline all fonts and convert RGB colors to CMYK.
---

Almost every blurry logo, clipped letter or unexpected white sliver along the edge of a custom sticker starts before the press ever turns on — inside the artwork file. Spending five minutes checking seven prepress specs before you upload your design prevents multi-day proof revisions and guarantees crisp edges.

## The 7-point print-ready file checklist

| Prepress spec | Factory requirement | What goes wrong if skipped |
|---|---|---|
| **1. File format** | `.AI`, vector `.PDF` or `.EPS` preferred (high-res `.PSD` / `.PNG` accepted) | JPEGs saved from web pages carry compression halos around letters |
| **2. Raster resolution** | **300 dpi minimum at 100% physical print dimensions** | Scaling a 72 dpi web image up to 80 mm looks soft and blocky in print |
| **3. Full bleed** | Extend background colors/art **2 mm (0.08") outside** the cut line | Mechanical tolerance (~0.2–0.5 mm) leaves an uneven hairline sliver at the edge |
| **4. Inner safe zone** | Keep text, QR codes and border rings **2 mm inside** the cut line | Tight frame borders look visibly lopsided if the knife shifts 0.3 mm |
| **5. Cut contour (dieline)** | Closed `100% Magenta` spot-color vector stroke on a separate layer named `CutContour` | Flattened cut lines print right onto your finished sticker! |
| **6. Fonts & strokes** | Convert all type to outlines (`Create Outlines`) and expand thin strokes | Missing fonts automatically substitute to generic system Arial |
| **7. Color space** | **CMYK** document mode + exact **Pantone (PMS)** callouts for strict brand colors | Neon RGB screen greens and blues shift darker on physical ink presses |

## How bleed, cut line and safe zone work together

Think of your sticker edge as three concentric boundaries spaced 2 mm apart:

1. **Safe Zone (inner boundary, -2 mm):** Every letter, barcode, phone number and logo mark stays inside this line. Avoid running thin decorative keyline borders right parallel to the cut edge — even tiny normal die-cut tolerance makes a 1 mm border look thicker on the left than on the right.
2. **Cut Line / Trim Line (0 mm — exact finished size):** A smooth, single continuous vector path (`0.25 pt` stroke, no fill) drawn on its own unlocked layer. Round sharp interior V-notches to at least a **1 mm–1.5 mm radius** so vinyl and BOPP peel smoothly without tearing at tight corners.
3. **Bleed Line (outer boundary, +2 mm):** Pull background colors, gradients or background photos all the way out to this line. Never just add a blank white box around a full-bleed dark sticker — actually extend the dark background artwork!

## Vector vs. 300 dpi raster: how to check your file in 10 seconds

Open your PDF or AI file and **zoom in to 400%–600%** on the smallest text:

- If the curves of letters stay razor-sharp no matter how far you zoom, your text is **true vector**.
- If stair-stepped square pixels appear around the letters, a raster image was placed inside a PDF wrapper. Simply "Saving as PDF" from a low-resolution PNG does **not** turn pixels into vector paths — rebuild small text directly in Illustrator, CorelDRAW or Affinity Designer, or export from Canva as **PDF Print (CMYK)** at full size.

## Special layers: foil stamping, spot UV and kiss-cut sheets

- **Hot foil or Spot UV masks:** Place foil or raised-varnish areas on a dedicated top vector layer filled with `100% K` spot color (named `Gold_Foil` or `Spot_UV`), aligned directly over your print layer.
- **Kiss-cut sticker sheets:** Include two separate vector cut layers — one named `KissCut` (cuts only through the vinyl face stock around each sticker) and one named `ThruCut` (cuts completely through the backing card around the outer sheet perimeter). See [die-cut vs. kiss-cut stickers](/guides/die-cut-vs-kiss-cut-stickers.html).

## What happens if your file isn't print-ready yet?

Don't worry if you only have a high-resolution PNG logo and don't own Adobe Illustrator. Every order at Caihe Tech goes through manual prepress inspection, and we generate a **free digital cut-line proof** showing exact dimensions, bleed, dieline path and color notes before anything goes to press. (See [why printed colors don't match your screen](/guides/why-printed-colors-dont-match-screen.html) if your artwork was built in RGB.)

## FAQ

### Can you draw the die-cut outline around my PNG logo for free?
Yes. Send a clean 300 dpi PNG with a transparent background and tell us whether you want a white border offset (typically 2 mm–3 mm) or a full-bleed cut, and our prepress engineers draw the smooth vector cut path for your approval.

### What is the smallest text size that prints legibly on stickers?
For dark text on a light background, keep body type at **5.5 pt–6 pt or larger**. For light/white text reversed out of a dark rich-black background, use **6.5 pt–7 pt minimum** with a medium or bold weight so surrounding ink does not pinch thin letter strokes shut.

### How do I avoid black backgrounds looking washed out or smudging?
For small black text and barcodes, use pure `C:0 M:0 Y:0 K:100` so edges stay crisp on a single plate. For large solid black backgrounds, use a balanced rich black (around `C:40 M:30 Y:30 K:100`) so black areas look deep and velvety without over-saturating the stock. [Send your file specs for a free check](/#quote).
