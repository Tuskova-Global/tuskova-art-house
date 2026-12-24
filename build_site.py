#!/usr/bin/env python3
"""Tuskova Art House: generates the crawlable pages (paintings, workshops, custom, about, privacy, 404),
sitemap.xml, robots.txt, llms.txt, and the structured data block in index.html.
Runs nightly in the GitHub Action, or by hand:  python tools/build_site.py
It reads paintings from your Google backend (config.js API) and falls back to catalogue.json."""
import json, re, hashlib, html, os, shutil, urllib.request
from datetime import date
from pathlib import Path

R = Path(__file__).resolve().parent.parent
SITE = "https://tuskova.info"; NAME = "Tuskova Art House"
ORG, PER, WEB = SITE + "/#organization", SITE + "/#laasya", SITE + "/#website"
IG = "https://www.instagram.com/laach_art_zone/"; GLOBAL = "https://tuskovaglobal.com"
PROFILES = [IG]   # add your official profiles here (LinkedIn page, Facebook page, YouTube, Google Business Profile...)
KEY = "a3f9c2d17b4e4c0e9d52b8a6f1e7c4d0"          # IndexNow key (public by design); file <KEY>.txt sits in the site root
TODAY = date.today().isoformat(); esc = html.escape
ENTITY = "Tuskova Art House is a Hyderabad-based art studio founded by artist Laasya V that creates handmade paintings, takes custom commissions and runs art workshops for children."
FIN = [("Stretched canvas, unframed", "Canvas stretched on a wooden frame, ready to hang as it is."), ("Canvas in a wooden frame", "The same canvas set in a wooden frame."), ("Framed under glass or acrylic sheet", "Paper artwork in a frame with a protective glass or acrylic front."), ("Laminated paper artwork", "Paper artwork sealed in a protective plastic film."), ("Mounted on board", "Artwork fixed to a rigid board.")]
KIND = {"Canvas painting": ("Painting", "Canvas"), "Wood painting": ("Painting", "Wood"), "Colour sketch": ("Drawing", "Paper"), "Pen and pencil art": ("Drawing", "Paper")}

LMP = R / "tools" / "lastmod.json"
LM = json.loads(LMP.read_text()) if LMP.exists() else {}
CH, PAGES = [], []

def emit(rel, content, url=None, sitemap=True):
    """Write a file. Keeps an honest last-modified date: it only changes when the content changes."""
    h = hashlib.sha1(content.encode()).hexdigest(); old = LM.get(rel, {})
    d = old.get("d", TODAY) if old.get("h") == h else TODAY
    if old.get("h") != h and url: CH.append(url)
    LM[rel] = {"h": h, "d": d}
    p = R / rel; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content.replace("@@LM@@", d), encoding="utf-8")
    if url and sitemap: PAGES.append((url, d))
    return d

def norm(x):
    g = x.get("tags", ""); g = g if isinstance(g, list) else str(g).split(",")
    yes = lambda v: v is True or str(v).upper() == "Y"
    return dict(id=str(x["id"]), title=x.get("title", ""), desc=x.get("desc", ""), tags=[t.strip().lower() for t in g if t.strip()],
                price=int(float(x.get("price") or 0)), status=x.get("status", ""), custom=yes(x.get("custom")), sketch=yes(x.get("sketch")),
                medium=x.get("medium") or "Canvas painting", img=x.get("img", ""), archived=str(x.get("archived", "N")).upper() == "Y")

def load():
    cfg = (R / "config.js").read_text() if (R / "config.js").exists() else ""
    m = re.search(r'API:\s*"([^"]+)"', cfg)
    if m:
        try:
            with urllib.request.urlopen(m.group(1) + "?action=catalogue", timeout=60) as r:
                items = json.load(r)["items"]
            print("Catalogue from your Google backend:", len(items)); return [norm(x) for x in items]
        except Exception as e:
            print("Backend unavailable, using catalogue.json:", e)
    return [norm(x) for x in json.load(open(R / "catalogue.json"))]

def iu(i, ab=False):
    if not i: return (SITE if ab else "") + "/og-image.jpg"
    return i if i.startswith("http") else (SITE if ab else "") + "/" + i.lstrip("/")

# ---------- structured data ----------
def org(): return {"@type": "Organization", "@id": ORG, "name": NAME, "url": SITE + "/", "logo": SITE + "/icon-512.png", "description": ENTITY, "founder": {"@id": PER},
    "parentOrganization": {"@type": "Organization", "name": "Tuskova Global", "url": GLOBAL}, "areaServed": {"@type": "City", "name": "Hyderabad"},
    "address": {"@type": "PostalAddress", "addressLocality": "Hyderabad", "addressRegion": "Telangana", "addressCountry": "IN"}, "sameAs": PROFILES}
def person(): return {"@type": "Person", "@id": PER, "name": "Laasya V", "jobTitle": "Artist and founder", "worksFor": {"@id": ORG}, "url": SITE + "/about/", "sameAs": PROFILES}
def website(): return {"@type": "WebSite", "@id": WEB, "url": SITE + "/", "name": NAME, "publisher": {"@id": ORG}, "inLanguage": "en-IN"}
def bcld(c): return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(c)]}
def script(nodes): return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": nodes}, ensure_ascii=False) + '</script>'

# ---------- page frame ----------
def head(title, desc, path, img=None, ld=None, robots="index, follow", og="website"):
    url = SITE + path; img = img or SITE + "/og-image.jpg"
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{url}"><meta name="robots" content="{robots}">
<meta property="og:type" content="{og}"><meta property="og:site_name" content="{NAME}"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{img}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{esc(title)}"><meta name="twitter:description" content="{esc(desc)}"><meta name="twitter:image" content="{img}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="icon" href="/icon-192.png" sizes="192x192" type="image/png"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest"><meta name="theme-color" content="#6e1b37">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Marcellus&family=Manrope:wght@400;600;700&display=swap" rel="stylesheet"><link rel="stylesheet" href="/static.css">
<script>try{{var t=localStorage.theme;if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>{script(ld) if ld else ""}</head><body>'''

def shell(body, crumbs=None):
    nav = '<header class="nv"><a class="lo" href="/">Tuskova Art House</a><nav aria-label="Main"><a href="/art/">Paintings</a><a href="/custom-paintings/">Custom</a><a href="/workshops/">Workshops</a><a href="/about/">About</a><a class="btn" href="/#order">Order</a></nav></header>'
    bc = ""
    if crumbs: bc = '<nav class="bc" aria-label="Breadcrumb">' + " › ".join(f'<a href="{u}">{esc(n)}</a>' for n, u in crumbs[:-1]) + " › " + esc(crumbs[-1][0]) + "</nav>"
    foot = f'<footer><p><b>{NAME}</b> is a Hyderabad-based art studio founded by artist Laasya V, by <a href="{GLOBAL}">Tuskova Global</a>.</p><p><a href="/art/">All paintings</a> · <a href="/custom-paintings/">Custom paintings</a> · <a href="/workshops/">Children’s workshops</a> · <a href="/about/">About</a> · <a href="/privacy/">Privacy</a> · <a href="{IG}">Instagram</a></p><p>© 2026 {NAME}</p></footer>'
    return nav + '<main class="wrap">' + bc + body + "</main>" + foot + "</body></html>"

def page(path, title, desc, body, crumbs, extra=None, robots="index, follow", img=None, og="website", sitemap=True):
    url = SITE + path
    nodes = [{"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": title, "description": desc, "isPartOf": {"@id": WEB}, "about": {"@id": ORG}, "inLanguage": "en-IN", "dateModified": "@@LM@@"}]
    if len(crumbs) > 1: nodes.append(bcld(crumbs))
    emit(path.strip("/") + "/index.html" if path != "/404.html" else "404.html", head(title, desc, path, img, nodes + (extra or []), robots, og) + shell(body, crumbs if len(crumbs) > 1 else None), url, sitemap and robots.startswith("index"))

def faq(qa):
    return "".join(f"<h3>{esc(q)}</h3><p>{a}</p>" for q, a in qa), {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub("<[^>]+>", "", a)}} for q, a in qa]}

CTA_W = '<p><a class="btn" href="/#book-a-call">Plan a workshop</a></p>'
def money(n): return "₹{:,}".format(n)

# ---------- static pages ----------
def p_workshops():
    qa = [("What ages are the workshops for?", "Children aged 6 to 15. We match the activities to each age group, so younger children explore colour and shapes while older ones try shading and composition."),
          ("Does my child need any art experience?", "No. Workshops are built for beginners, and children who already love art are given room to go further."),
          ("Which places do you visit?", "Schools, playschools, summer camps, apartment communities and children’s homes in Hyderabad and Secunderabad."),
          ("How much does a workshop cost?", "The price depends on the group size, venue and activities. We share a clear quote after a short call, before anything is confirmed."),
          ("How do I book a workshop?", 'Use the <a href="/#book-a-call">Plan a workshop</a> form on our home page. We will call you to plan the date and details.'),
          ("Who runs the workshops?", "Artist Laasya V, the founder of Tuskova Art House, with helpers. Part of every painting sale supports the workshops.")]
    fh, fl = faq(qa)
    body = f'''<h1>Children’s art workshops in Hyderabad</h1>
<p class="lead">Tuskova Art House runs fun, hands-on art workshops for children aged 6 to 15 in Hyderabad and Secunderabad. We visit schools, playschools, summer camps, apartment communities and children’s homes. No experience is needed, and every child goes home with art they made themselves.</p>
{CTA_W}<h2>What a session feels like</h2>
<h3>A playful start</h3><p>Colour games to warm up, make friends and get brushes moving.</p><h3>Learning by doing</h3><p>Gentle guidance, then room for each child’s own ideas.</p>
<h3>Every child celebrated</h3><p>Everyone’s work is shown and cheered, not judged.</p><h3>Safe and supervised</h3><p>We work with your staff present, and share no photos of children without permission.</p>
<h2>Workshops for every age</h2><h3>Ages 6 to 9</h3><p>Finger painting, colours and shapes, and animals that come to life.</p><h3>Ages 10 to 12</h3><p>Landscapes, textures and simple techniques to try.</p><h3>Ages 13 to 15</h3><p>Shading, composition and finding a style of their own.</p>
<h2>How to book a workshop</h2><ol><li>Tell us about your group using the booking form. It takes a minute.</li><li>We call you to plan the date, venue and activities together.</li><li>We run the session, and every child’s artwork is celebrated.</li></ol>{CTA_W}
<h2>Questions organisers and parents ask</h2>{fh}<p class="upd">Last updated: @@LM@@</p>'''
    page("/workshops/", "Kids Art Workshops in Hyderabad | Tuskova Art House", "Fun, hands-on art workshops for children aged 6 to 15 in Hyderabad and Secunderabad. For schools, playschools, summer camps, apartments and children’s homes.", body, [("Home", "/"), ("Children’s art workshops", "/workshops/")], [fl])

def p_custom(items):
    qa = [("How much does a custom painting cost?", "The price depends on the size, detail and time involved. We send a clear quote after hearing your idea, and you approve it before we begin."),
          ("How long does a custom painting take?", "Usually around 3 to 4 weeks, depending on the size. We confirm the date with you before you pay."),
          ("Do you paint portraits of people?", "No. We paint pets and animals, landscapes, patterns and tattoo designs."),
          ("Is delivery included?", "Yes. Delivery is included in the price we quote."),
          ("Can I choose the size and the frame?", "Yes. Tell us the size and finish you would like in your request, and we include it in the quote.")]
    fh, fl = faq(qa)
    ex = [x for x in items if x["custom"]][:8]
    cards = "".join(f'<a class="c" href="/art/{slugs[x["id"]]}/"><img loading="lazy" src="{iu(x["img"])}" alt="{esc(x["title"])}"><b>{esc(x["title"])}</b></a>' for x in ex)
    body = f'''<h1>Custom paintings made to your idea</h1>
<p class="lead">Tuskova Art House paints custom artwork in Hyderabad: pets and animals, landscapes, patterns and tattoo designs. You share an idea, we send a clear price, and you receive a finished painting with delivery included.</p>
<p><a class="btn" href="/#order">Start your custom painting</a></p>
<h2>What we paint</h2><ul><li>Pets and animals</li><li>Landscapes and nature</li><li>Patterns and decorative art</li><li>Tattoo designs</li></ul><p>We do not take portrait commissions of people.</p>
<h2>How it works</h2><ol><li>Share your idea in the order form: the subject, size, colours and when you need it.</li><li>We reply with a clear price.</li><li>Once you approve, we paint your piece.</li><li>Your finished painting is delivered to you.</li></ol>
<h2>Finish options</h2><dl>{"".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in FIN)}</dl>
<h2>Examples of our work</h2><div class="grid">{cards}</div><p><a href="/art/">Browse all paintings</a></p>
<h2>Questions about custom paintings</h2>{fh}<p class="upd">Last updated: @@LM@@</p>'''
    page("/custom-paintings/", "Custom Paintings in Hyderabad | Tuskova Art House", "Commission a custom painting in Hyderabad: pets and animals, landscapes, patterns and tattoo designs, made to your idea. A clear price before we begin.", body, [("Home", "/"), ("Custom paintings", "/custom-paintings/")], [fl])

def p_about():
    body = f'''<h1>About Tuskova Art House</h1><p class="lead">{ENTITY}</p>
<h2>Meet Laasya V</h2>
<p>Art found me early. As a child, I would stand in front of the paintings on our living-room walls and try to recreate them, stroke by stroke, until my copies slowly started to look like my own. That habit of looking closely and trying again has never left me.</p>
<p>Today I paint animals, landscapes, patterns and tattoo designs, and I love a piece most when it feels alive. I am a computer science graduate and I work in tech, but painting is where I slow down.</p>
<p>Along the way, I discovered what I most enjoy: bringing the natural world to life in colour, and helping children do the same. In a world full of screens, art stays wonderfully human. There is no single right answer, only imagination, and every child leaves a colourful signature in whatever they make.</p>
<p>That is why Tuskova Art House has two sides that belong together. Part of every painting sale supports our children’s workshops, and the workshops give the paintings a bigger purpose.</p>
<h2>What we do</h2><ul><li><a href="/art/">Original paintings and sketches</a>, ready to buy</li><li><a href="/custom-paintings/">Custom paintings</a> made to your idea</li><li><a href="/workshops/">Art workshops for children</a> aged 6 to 15</li></ul>
<h2>Where we are</h2><p>Hyderabad and Secunderabad, Telangana, India.</p>
<h2>Part of Tuskova Global</h2><p>Tuskova Art House is part of <a href="{GLOBAL}">Tuskova Global</a>.</p>
<h2>Contact</h2><p>Use the <a href="/#order">order form</a> or the <a href="/#book-a-call">workshop booking form</a>, or message us on <a href="{IG}">Instagram</a>. A business email address is coming soon.</p>
<h2>Independence</h2><p>Tuskova Art House is an independent art studio and is not affiliated with other businesses of a similar name.</p><p class="upd">Last updated: @@LM@@</p>'''
    page("/about/", "About Tuskova Art House | Artist Laasya V, Hyderabad", "Tuskova Art House is a Hyderabad art studio founded by artist Laasya V: handmade paintings, custom commissions and art workshops for children.", body,
         [("Home", "/"), ("About", "/about/")], [org(), person()], og="profile")

def p_privacy():
    body = f'''<h1>Privacy</h1><p class="lead">This page explains what {NAME} collects when you use this website, and why.</p>
<h2>What we collect</h2><p>When you send an order, workshop or review form, we receive the details you type: your name, phone number and message. We also count visits anonymously: your browser stores a random code, with no name, and we do not store your IP address.</p>
<h2>Why we use it</h2><p>To reply to you, plan your painting or workshop, deliver your order, and understand which paintings people enjoy.</p>
<h2>Where it is kept</h2><p>In a private Google Sheet and Google Drive owned by the studio. We do not sell your information. If we deliver a painting, we share your delivery details with the courier.</p>
<h2>Cookies and storage</h2><p>We do not use advertising cookies. Your browser stores a visit code, your light or dark choice and a saved copy of the paintings list to make the site load faster.</p>
<h2>Children</h2><p>We publish photographs of children from workshops only with permission from the school or guardians.</p>
<h2>Your choices</h2><p>You can ask us to correct or delete what you sent by messaging us on <a href="{IG}">Instagram</a>.</p><p class="upd">Last updated: @@LM@@</p>'''
    page("/privacy/", "Privacy | Tuskova Art House", "How Tuskova Art House handles the details you send through its forms and how visits are counted anonymously.", body, [("Home", "/"), ("Privacy", "/privacy/")], sitemap=False)

def p_404():
    body = '<h1>This page could not be found</h1><p class="lead">The page may have moved. Try one of these instead:</p><ul><li><a href="/">Home</a></li><li><a href="/art/">All paintings</a></li><li><a href="/custom-paintings/">Custom paintings</a></li><li><a href="/workshops/">Children’s workshops</a></li></ul>'
    page("/404.html", "Page not found | Tuskova Art House", "This page could not be found. Visit the Tuskova Art House home page.", body, [("Home", "/")], robots="noindex, follow")

# ---------- paintings ----------
def related(x, items):
    sc = lambda y: len(set(x["tags"]) & set(y["tags"])) * 2 + (y["medium"] == x["medium"])
    return [y for y in sorted([y for y in items if y["id"] != x["id"]], key=lambda y: -sc(y)) if sc(y) > 0][:4]

def p_art(x, items):
    s = slugs[x["id"]]; path = f"/art/{s}/"; med = x["medium"].lower(); kind, surf = KIND.get(x["medium"], ("Painting", "Canvas"))
    ready, sold = x["status"] == "Ready", x["status"] == "Sold"
    desc = (x["desc"].rstrip(".") + f". Original {med} by Laasya V, Tuskova Art House, Hyderabad.")[:158]
    status = "Available to buy" if ready else "Sold" if sold else "Not currently for sale"
    if ready: cta = f'<p><a class="btn" href="/?ask={x["id"]}#order">Buy this painting</a></p>'
    elif sold: cta = '<p>This piece has found a home. We can paint something similar for you.</p><p><a class="btn" href="/custom-paintings/">Ask for a similar painting</a></p>'
    else: cta = '<p><a class="btn" href="/custom-paintings/">Ask for a similar painting</a></p>'
    rel = "".join(f'<a class="c" href="/art/{slugs[y["id"]]}/"><img loading="lazy" src="{iu(y["img"])}" alt="{esc(y["title"])}"><b>{esc(y["title"])}</b></a>' for y in related(x, items))
    body = f'''<h1>{esc(x["title"])}</h1><p class="lead">{esc(x["title"])} is an original {med} by Laasya V of Tuskova Art House in Hyderabad. {esc(x["desc"].rstrip("."))}.</p>
<div class="im"><img src="{iu(x["img"])}" alt="{esc(x["title"])}, {med} by Laasya V"></div>
<dl><dt>Artist</dt><dd>Laasya V</dd><dt>Type</dt><dd>{kind}, {esc(x["medium"].lower())}</dd><dt>Subjects</dt><dd>{esc(", ".join(x["tags"]))}</dd><dt>Status</dt><dd>{status}</dd>{f"<dt>Price</dt><dd>{money(x['price'])}, delivery included</dd>" if ready and x["price"] else ""}</dl>
{cta}{f"<h2>More like this</h2><div class='grid'>{rel}</div>" if rel else ""}<p><a href="/art/">Browse all paintings</a></p>'''
    node = {"@type": ["VisualArtwork", "Product"] if ready else "VisualArtwork", "@id": SITE + path + "#artwork", "name": x["title"], "description": x["desc"], "image": iu(x["img"], True), "url": SITE + path,
            "creator": {"@type": "Person", "@id": PER, "name": "Laasya V"}, "artform": kind, "artworkSurface": surf}
    if ready:
        node["brand"] = {"@id": ORG}
        if x["price"]: node["offers"] = {"@type": "Offer", "price": str(x["price"]), "priceCurrency": "INR", "availability": "https://schema.org/InStock", "url": SITE + path, "seller": {"@id": ORG}}
    page(path, f"{x['title']} | Tuskova Art House", desc, body, [("Home", "/"), ("Paintings", "/art/"), (x["title"], path)], [node], img=iu(x["img"], True), og="article")

def p_artindex(items):
    groups = [("Ready to buy", lambda x: x["status"] == "Ready"), ("Sold paintings", lambda x: x["status"] == "Sold")] + [(m + "s" if m.endswith("painting") else m, (lambda m: lambda x: x["medium"] == m and x["status"] not in ("Ready", "Sold"))(m)) for m in ["Canvas painting", "Wood painting", "Colour sketch", "Pen and pencil art"]]
    out = ""
    for g, f in groups:
        l = [x for x in items if f(x)]
        if l: out += f"<h2>{g}</h2><div class='grid'>" + "".join(f'<a class="c" href="/art/{slugs[x["id"]]}/"><img loading="lazy" src="{iu(x["img"])}" alt="{esc(x["title"])}"><b>{esc(x["title"])}</b><span>{"Sold" if x["status"] == "Sold" else ""}</span></a>' for x in l) + "</div>"
    body = f'<h1>Original paintings and sketches by Laasya V</h1><p class="lead">Browse handmade paintings, colour sketches and pen art from Tuskova Art House in Hyderabad. Ready-to-buy pieces come first, followed by our other work. Want something made for you? See <a href="/custom-paintings/">custom paintings</a>.</p>{out}<p class="upd">Last updated: @@LM@@</p>'
    page("/art/", "Paintings and Sketches by Laasya V | Tuskova Art House", "Browse original handmade paintings, colour sketches and pen art by Hyderabad artist Laasya V. Ready to buy, custom samples and sold work.", body, [("Home", "/"), ("Paintings", "/art/")])

# ---------- files ----------
CSS = """:root{--bg:#f7f1e6;--card:#fffaf2;--ink:#2b1c24;--main:#6e1b37;--line:#6e1b3730;--sand:#e6dac6}
:root[data-theme=dark]{--bg:#2c2229;--card:#41343e;--ink:#f6ece3;--main:#f2b6c7;--line:#f2b6c755;--sand:#52424d}
*{box-sizing:border-box;margin:0}body{background:var(--bg);color:var(--ink);font:17px/1.7 Manrope,system-ui,sans-serif}
h1,h2,h3,.lo{font-family:Marcellus,Georgia,serif;font-weight:400;line-height:1.25}h1{font-size:clamp(2rem,4.5vw,3.1rem);color:var(--main);margin-bottom:12px}h2{font-size:1.7rem;color:var(--main);margin:36px 0 10px}h3{font-size:1.2rem;margin:18px 0 4px}
a{color:var(--main)}.wrap{max-width:900px;margin:0 auto;padding:0 5vw 20px}.lead{font-size:1.15rem;margin-bottom:18px}ul,ol{padding-left:1.4em}li{margin:4px 0}
.nv{display:flex;flex-wrap:wrap;gap:8px 20px;align-items:center;max-width:1100px;margin:12px auto;padding:10px 20px;background:var(--card);border:1px solid var(--line);border-radius:28px}.nv .lo{margin-right:auto;font-size:1.25rem;color:var(--main);text-decoration:none}.nv nav{display:flex;flex-wrap:wrap;gap:6px 18px;align-items:center}.nv nav a:not(.btn){font-weight:600;font-size:.9rem;text-decoration:none;color:inherit}
.btn{display:inline-block;background:var(--main);color:var(--card)!important;border-radius:30px;padding:10px 24px;font-weight:700;text-decoration:none;font-size:.95rem}.bc{font-size:.85rem;margin:20px 0 8px;opacity:.85}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:16px;margin:12px 0}.c{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px;text-decoration:none;color:inherit}.c img{width:100%;aspect-ratio:1;object-fit:contain;background:var(--sand);display:block}.c b{display:block;font-size:.95rem;margin-top:6px}.c span{font-size:.8rem;color:var(--main);font-weight:700}
.im{background:var(--sand);aspect-ratio:1;max-width:560px;margin:14px 0}.im img{width:100%;height:100%;object-fit:contain;display:block}
dl{display:grid;grid-template-columns:max-content 1fr;gap:6px 18px;margin:14px 0}dt{font-weight:700}.upd{opacity:.7;font-size:.9rem;margin-top:30px}
footer{border-top:1px solid var(--line);margin-top:50px;padding:30px 5vw;text-align:center;font-size:.9rem}footer p{margin:6px 0}"""

def main():
    global slugs
    items = [x for x in load() if not x["archived"] and x["status"] != "Workshop only"]
    slugs, used = {}, set()
    for x in items:
        s = re.sub(r"[^a-z0-9]+", "-", x["title"].lower()).strip("-") or "painting"
        if s in used: s += "-" + x["id"]
        used.add(s); slugs[x["id"]] = s
    shutil.rmtree(R / "art", ignore_errors=True)
    emit("static.css", CSS)
    for x in items: p_art(x, items)
    p_artindex(items); p_custom(items); p_workshops(); p_about(); p_privacy(); p_404()
    # home page: refresh its structured data block
    idx = (R / "index.html").read_text(encoding="utf-8")
    blk = script([org(), website(), person()])
    idx = re.sub(r"<!--LD-->.*?<!--/LD-->", lambda m: "<!--LD-->" + blk + "<!--/LD-->", idx, flags=re.S)
    emit("index.html", idx, SITE + "/")
    PAGES.sort(key=lambda p: (p[0] != SITE + "/", p[0]))
    emit("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in PAGES) + "</urlset>\n")
    ai = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "PerplexityBot", "Google-Extended", "Applebot-Extended", "Bingbot"]
    emit("robots.txt", "User-agent: *\nAllow: /\nDisallow: /admin.html\n\n" + "".join(f"User-agent: {a}\n" for a in ai) + "Allow: /\nDisallow: /admin.html\n\nSitemap: " + SITE + "/sitemap.xml\n")
    emit("llms.txt", f"# {NAME}\n\n> {ENTITY}\n\n## Key pages\n- [Paintings]({SITE}/art/): original paintings and sketches, with what is ready to buy\n- [Custom paintings]({SITE}/custom-paintings/): how to commission a painting\n- [Children’s art workshops]({SITE}/workshops/): workshops for ages 6 to 15\n- [About]({SITE}/about/): the artist, location and contact\n\n## Facts\n- Founder and artist: Laasya V\n- Based in: Hyderabad and Secunderabad, Telangana, India\n- Part of: Tuskova Global ({GLOBAL})\n- Instagram: {IG}\n")
    emit(f"{KEY}.txt", KEY)
    emit("site.webmanifest", json.dumps({"name": NAME, "short_name": "Tuskova", "start_url": "/", "display": "standalone", "theme_color": "#6e1b37", "background_color": "#f7f1e6", "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"}]}, indent=1))
    LMP.parent.mkdir(exist_ok=True); LMP.write_text(json.dumps(LM, indent=0))
    print(f"Built {len(items)} painting pages and {len(PAGES)} sitemap URLs; changed: {len(CH)}")
    if CH and os.environ.get("INDEXNOW") == "1":      # tell Bing and other IndexNow engines about changed pages
        try:
            req = urllib.request.Request("https://api.indexnow.org/indexnow", json.dumps({"host": "tuskova.info", "key": KEY, "keyLocation": f"{SITE}/{KEY}.txt", "urlList": CH[:9000]}).encode(), {"Content-Type": "application/json; charset=utf-8"})
            urllib.request.urlopen(req, timeout=30); print("IndexNow notified")
        except Exception as e: print("IndexNow skipped:", e)

if __name__ == "__main__": main()
