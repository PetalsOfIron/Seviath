#!/usr/bin/env python3
"""
Portfolio generator - builds the whole static site from data/*.json.

Pages:  index.html (Portfolio), contacts.html, seviathstudio.html,
        portfolio.html (redirect to index), sitemap.xml, robots.txt, style.css

Edit data/design.json, programming.json, art.json and videos.json for works (see data/README.md) and data/site.json for contact info and the
Seviathstudio download link, then run:

    python3 generate.py
"""
import base64
import datetime
import hashlib
import json
import html
import re
from urllib.parse import quote
from pathlib import Path

ROOT = Path(__file__).parent
# One JSON file per section: add new works to these files, no code editing needed (see data/README.md).
WORK_FILES = [("programming", ROOT / "data" / "programming.json"), ("design", ROOT / "data" / "design.json"),
              ("illustration", ROOT / "data" / "art.json"), ("video", ROOT / "data" / "videos.json")]
PROJECTS_FILE = WORK_FILES[0][1]  # kept for older references
SITE_FILE = ROOT / "data" / "site.json"
DESCRIPTIONS_FILE = ROOT / "data" / "descriptions.json"   # picture path -> text shown on that work's own page


def load(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def esc(text):
    return html.escape(str(text), quote=True)


def load_works():
    """Read every section file; the section comes from the file name. An entry may list several
    pictures in "images": each becomes its own work named "<title> 1", "<title> 2" and so on."""
    works = []
    for section, path in WORK_FILES:
        for q in load(path).get("projects", []):
            q = dict(q)
            q.setdefault("section", section)
            if isinstance(q.get("images"), list):
                for i, href in enumerate(q.pop("images"), 1):
                    works.append({**q, "title": f'{q["title"]} {i}', "href": href})
            else:
                works.append(q)
    return works


# ---------------------------------------------------------------- portfolio

def render_button(project):
    title = esc(project.get("title", "Untitled"))
    href = esc(project.get("href", "#"))
    tip = esc(f'{project.get("title", "Untitled")} - {project.get("copyright") or "(c) Seviath"}. License: {LICENSE_URL}')
    link = work_link(project.get("title", "Untitled"), project.get("href", ""), project)
    if link and project.get("type", "image") != "video":
        return f'<a class="proj-btn" href="{esc(link)}" title="{tip}">{title}</a>'
    if project.get("type", "image") == "video":
        return f'<a class="proj-btn" href="{href}" target="_blank" rel="noopener" title="{tip}">🎬 {title} (YouTube)</a>'
    return f'<a class="proj-btn" href="{href}" target="_blank" rel="noopener" title="{tip}">{title}</a>'


def render_section(projects, section_id):
    if not projects:
        return ""
    buttons = "\n      ".join(render_button(p) for p in projects)
    return f'<div class="btn-grid" id="{section_id}">\n      {buttons}\n    </div>'


SECTIONS = [
    ("programming", "Programming", "programming-grid"),
    ("design", "Design", "design-grid"),
    ("illustration", "Illustration", "illustration-grid", "image"),
]


SECTION_INFO = {
    "programming-grid": ("Programming & DevOps projects",
        "Software and DevOps projects by Santa Madara Neilande: World of Warcraft addons, a digital painting app, "
        "provisioning scripts and CI demos on GitHub."),
    "design-grid": ("Graphic design and Twitch design",
        "Graphic design and Twitch design work sorted by type: logos, banners, panels, stream screens, brochures, business cards and posters."),
    "illustration-grid": ("Illustration & character design",
        "Digital illustration and character design: elves, pirates, warriors and fantasy portraits."),
    "video-grid": ("Video",
        "Videos by Seviath on YouTube: animations, VRoid and VTuber showcases, 3D environments and Unity game scenes."),
}


def asset_url(href):
    """Link to a file with a version code from its content, so browsers never show an old cached copy
    (for example a GIF that used to play only once)."""
    f = ROOT / href
    ver = hashlib.md5(f.read_bytes()).hexdigest()[:8] if f.exists() else "0"
    return quote(href) + "?v=" + ver


# ------------------------------------------------------------- work pages
# Every picture gets its own small page (work/<name>.html) so the browser tab shows the site icon
# instead of the picture's thumbnail. Buttons on the section pages open these pages.
WORK_DESCRIPTIONS = json.loads(DESCRIPTIONS_FILE.read_text(encoding="utf-8")) if DESCRIPTIONS_FILE.exists() else {}
WORK_PAGES = {}   # picture path -> {"slug", "title", "back", "back_label"}
CURRENT_SECTION = ["index.html", "About"]
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp")


def work_link(title, href, project=None):
    """Return the link a button should use: the work page for a picture, the plain link for anything else."""
    if href.startswith("http") or not href.lower().endswith(IMAGE_EXT):
        return None
    if href not in WORK_PAGES:
        base = re.sub(r"[^a-z0-9]+", "-", str(title).lower()).strip("-")[:50] or "work"
        slug = f"{base}-{hashlib.md5(href.encode('utf-8')).hexdigest()[:6]}"
        WORK_PAGES[href] = {"slug": slug, "title": str(title), "back": CURRENT_SECTION[0], "back_label": CURRENT_SECTION[1],
                            "description": str((project or {}).get("description") or WORK_DESCRIPTIONS.get(href, "")).strip(),
                            "license": str((project or {}).get("license") or "").strip()}
    return f'work/{WORK_PAGES[href]["slug"]}.html'


def work_page_body(site, href, w):
    t = esc(w["title"])
    desc = f'        <p>{esc(w["description"])}</p>\n' if w.get("description") else ""
    lic = w.get("license", "")
    lic = (f'        <p>License: <a href="{esc(lic)}">{esc(lic)}</a></p>\n' if lic.startswith("http") else f'        <p>License: {esc(lic)}</p>\n') if lic else ""
    return (f'<header class="hero">\n        <h1 class="hero-name">{t}</h1>\n'
            f'        <p class="hero-tagline">By Seviath &ndash; {esc(w["back_label"])}</p>\n    </header>\n\n'
            f'    <section class="section"><div class="card">\n'
            f'        <a href="{esc(asset_url(href))}"><img class="work-img" src="{esc(asset_url(href))}" alt="{t} by Seviath" decoding="async"></a>\n'
            f'{desc}{lic}'
            f'        <p>&copy; Seviath. All rights reserved. Showcase preview. License: <a href="license.html">license.html</a>. '
            f'To use or buy a design, see the <a href="shops.html">shops</a> or <a href="commissions.html">commissions</a>.</p>\n'
            f'        <div class="btn-grid"><a class="proj-btn" href="{w["back"]}">&larr; Back to {esc(w["back_label"])}</a></div>\n'
            f'    </div></section>')


def abs_url(site, href):
    if href.startswith("http"):
        return href
    return site["url"].rstrip("/") + "/" + quote(href)


LICENSE_URL = "https://seviath.art/license.html"


def yt_id(href):
    m = re.search(r"[?&]v=([^&]+)", href)
    return m.group(1) if m else ""


def video_thing(site, p):
    vid = yt_id(p.get("href", ""))
    return {"@type": "VideoObject", "name": p["title"],
            "description": p.get("description") or f'{p["title"]} - a video by Seviath.',
            "thumbnailUrl": [f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg", f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"],
            "uploadDate": p.get("uploadDate", ""), "duration": p.get("duration", ""),
            "embedUrl": f"https://www.youtube.com/embed/{vid}", "contentUrl": p["href"],
            "url": site["url"].rstrip("/") + "/videos.html",
            "creator": {"@id": site["url"].rstrip("/") + "/#person"}}


def video_slug(v):
    base = re.sub(r"[^a-z0-9]+", "-", v["title"].lower()).strip("-")[:50] or "video"
    return f"{base}-{yt_id(v['href'])[:6].lower()}"


def video_slug(v):
    base = re.sub(r"[^a-z0-9]+", "-", v["title"].lower()).strip("-")[:50] or "video"
    return f"{base}-{yt_id(v['href'])[:6].lower()}"


def videos_body(site, videos):
    """Compact grid: one button per video, each opens its own page (video/<name>.html)."""
    buttons = "\n            ".join(
        f'<a class="proj-btn" href="video/{video_slug(v)}.html" title="{esc(v.get("description") or v["title"])}">🎬 {esc(v["title"])}</a>'
        for v in videos)
    return f"""<header class="hero">
        <h1 class="hero-name">Videos</h1>
        <p class="hero-tagline">Seviath &ndash; animation, 3D and game projects</p>
    </header>

    <section class="section">
        <div class="btn-grid" id="video-grid">
            {buttons}
        </div>
        <div class="btn-grid">
            <a class="proj-btn" href="https://www.youtube.com/@PetalsOfIron" target="_blank" rel="me noopener">Seviath on YouTube</a>
        </div>
    </section>"""


def video_page_body(site, v):
    t = esc(v["title"])
    return f"""<header class="hero">
        <h1 class="hero-name">{t}</h1>
        <p class="hero-tagline">By Seviath &ndash; Videos</p>
    </header>

    <section class="section"><div class="card">
        <div class="video-frame"><iframe src="https://www.youtube-nocookie.com/embed/{yt_id(v["href"])}" title="{t}" loading="lazy" allowfullscreen></iframe></div>
        <p>{esc(v.get("description") or v["title"] + " - a video by Seviath.")}</p>
        <p>&copy; Seviath. All rights reserved. License: <a href="license.html">license.html</a>.</p>
        <div class="btn-grid"><a class="proj-btn" href="videos.html">&larr; Back to Videos</a>
        <a class="proj-btn" href="{esc(v["href"])}" target="_blank" rel="noopener">Watch on YouTube</a></div>
    </div></section>"""


def section_ld(site, topic, sid, items):
    """schema.org ItemList so Google understands what each section contains."""
    elems = []
    for i, p in enumerate(items, 1):
        url = abs_url(site, p.get("href", ""))
        if sid == "programming-grid":
            thing = {"@type": "SoftwareSourceCode", "name": p["title"], "codeRepository": url}
        elif p.get("type", "image") == "video":
            thing = video_thing(site, p)
        else:
            thing = {"@type": "ImageObject", "name": p["title"], "contentUrl": url,
                     "creator": {"@id": site["url"].rstrip("/") + "/#person"},
                     "creditText": p.get("credit") or site.get("credit", "Seviath"),
                     "copyrightNotice": p.get("copyright") or site.get("copyright", "(c) Seviath. All rights reserved."),
                     "license": p.get("license") or site.get("license", LICENSE_URL),
                     "acquireLicensePage": site["url"].rstrip("/") + "/shops.html"}
        elems.append({"@type": "ListItem", "position": i, "item": thing})
    return {"@type": "ItemList", "name": f'{topic} - {site["name"]}', "itemListElement": elems}


# ------------------------------------------------------------ twitch assets
# Everything dropped into images/twitch/ shows up in the Twitch Design section automatically.
# Rules: one entry per design (the biggest size is used), and a GIF always wins over a PNG of the same design.
# GIFs repeat forever (the loop flag is added to the file when it is missing).

TWITCH_DIR = ROOT / "images" / "twitch"
TWITCH_GROUPS = [  # (folder, title, description used for alt text)
    ("", "Panels", "Twitch channel panel"),
    ("Corner", "Corner", "Twitch stream corner animation"),
    ("Starting", "Starting soon screen", "Twitch starting soon screen"),
    ("Brb", "Be right back screen", "Twitch be right back screen"),
    ("Offline", "Offline screen", "Twitch offline screen"),
    ("Logo", "Logos", "Twitch channel logo"),
    ("Banner", "Banners", "Twitch channel banner"),
]


THEME_SETS = ("Purple", "Floral", "Snake", "Slash", "Helmet", "Hood", "Tessel", "Perfum", "Northbeam", "Strikeline", "Rose", "Nightwing", "Starcaller", "Crimson", "Lavender")
THEME_FOLDERS = {"Panels": "", "Emotes": "Emotes", "Badges": "Badges", "Points": "__points", "Flair": "Flair",
                 "Overlay": "Overlay", "Alert": "Alert", "Corner": "Corner", "Logo": "Logo", "Banner": "Banner", "Screens": "Offline"}
THEME_FILES = {"offline": "Offline", "logo": "Logo", "banner": "Banner"}  # loose files in Floral/


def ensure_gif_loop(path):
    """Make sure the GIF repeats forever (adds the NETSCAPE looping extension when it is missing)."""
    data = path.read_bytes()
    if b"NETSCAPE2.0" in data or data[:6] not in (b"GIF87a", b"GIF89a"):
        return
    pos = 13 + (3 * 2 ** ((data[10] & 7) + 1) if data[10] & 0x80 else 0)   # right after the global colour table
    ext = bytes([0x21, 0xFF, 0x0B]) + b"NETSCAPE2.0" + bytes([3, 1, 0, 0, 0])
    path.write_bytes(data[:pos] + ext + data[pos:])


def image_size(path):
    head = path.read_bytes()[:26]
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return int.from_bytes(head[6:8], "little"), int.from_bytes(head[8:10], "little")
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def pretty_label(stem):
    stem = re.sub(r"^(\d+)_(\d)year", r"\1.\2 year", stem)
    stem = re.sub(r"(\d)([a-z])", r"\1 \2", stem).replace("_", " ")
    return stem[:1].upper() + stem[1:]


LARGE_DIR = ROOT / "images" / "twitch-large"


def upscale_factor(w):
    return 6 if w <= 80 else 4 if w < 400 else 1   # the small originals are linked as enlarged copies; the files themselves stay untouched


def large_version(src, rel, is_gif, w, h):
    """Bigger, smooth copy of a small asset (badges, icons, emotes, panels). Returns the site path of the file to link.
    Uses Lanczos in premultiplied alpha (no dark halos) plus a light sharpen. Needs Pillow; without it the existing
    copy is used (the copies are committed, so the deploy does not need Pillow)."""
    apng = (LARGE_DIR / rel).with_suffix(".png")
    if is_gif and apng.exists():     # smooth animated PNG redraw of this animated asset
        return "images/twitch-large/" + rel.with_suffix(".png").as_posix()
    k = upscale_factor(w)
    if k == 1:
        return "images/twitch/" + rel.as_posix()
    dest = LARGE_DIR / rel
    href = "images/twitch-large/" + rel.as_posix()
    if dest.exists() and dest.stat().st_mtime >= src.stat().st_mtime:
        return href
    try:
        from PIL import Image, ImageFilter, ImageSequence

        import numpy as np

        def shock(img, iters=2, r=2):
            """Edge sharpening for flat illustrations: each pixel takes the colour of the lightest or darkest
            neighbour, whichever is closer in brightness. Edges become crisp without colour fringes."""
            arr = np.asarray(img).astype(np.float32)
            rgb, alpha = arr[..., :3], Image.fromarray(arr[..., 3].astype("uint8"))
            hh, ww, _ = rgb.shape
            for _ in range(iters):
                lum = (rgb * np.array([0.299, 0.587, 0.114], np.float32)).sum(-1)
                pl = np.pad(lum, r, mode="edge")
                pr = np.pad(rgb, ((r, r), (r, r), (0, 0)), mode="edge")
                bmax = np.full((hh, ww), -1, np.float32)
                bmin = np.full((hh, ww), 1e9, np.float32)
                cmax, cmin = np.zeros_like(rgb), np.zeros_like(rgb)
                for dy in range(-r, r + 1):
                    for dx in range(-r, r + 1):
                        if dx * dx + dy * dy > r * r + 1:
                            continue
                        l = pl[r + dy:r + dy + hh, r + dx:r + dx + ww]
                        c = pr[r + dy:r + dy + hh, r + dx:r + dx + ww]
                        m = l > bmax
                        bmax, cmax = np.where(m, l, bmax), np.where(m[..., None], c, cmax)
                        m = l < bmin
                        bmin, cmin = np.where(m, l, bmin), np.where(m[..., None], c, cmin)
                tmax, tmin = (bmax - lum) < (lum - bmin), (bmax - lum) > (lum - bmin)
                rgb = np.where(tmax[..., None], cmax, np.where(tmin[..., None], cmin, rgb))
            for _ in range(iters):
                mx = np.asarray(alpha.filter(ImageFilter.MaxFilter(2 * r + 1))).astype(int)
                mn = np.asarray(alpha.filter(ImageFilter.MinFilter(2 * r + 1))).astype(int)
                v = np.asarray(alpha).astype(int)
                alpha = Image.fromarray(np.where(mx - v < v - mn, mx, np.where(mx - v > v - mn, mn, v)).astype("uint8"))
            return Image.fromarray(np.dstack([rgb.clip(0, 255), np.asarray(alpha)]).astype("uint8"), "RGBA")

        def big(frame):
            frame = frame.convert("RGBA")
            pm = frame.convert("RGBa").resize((w * k, h * k), Image.LANCZOS).convert("RGBA")
            r, g, b, a = shock(pm, 2, 2 if k <= 4 else 3).split()
            rgb = Image.merge("RGB", (r, g, b)).filter(ImageFilter.GaussianBlur(k * 0.3)).filter(
                ImageFilter.UnsharpMask(radius=1.6, percent=80, threshold=1))
            r, g, b = rgb.split()
            return Image.merge("RGBA", (r, g, b, a.filter(ImageFilter.GaussianBlur(k * 0.2))))

        dest.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(src) as im:
            if is_gif:
                frames, durations = [], []
                for fr in ImageSequence.Iterator(im):
                    durations.append(fr.info.get("duration", 60))
                    frames.append(big(fr))
                frames[0].save(dest, save_all=True, append_images=frames[1:], duration=durations, disposal=2, loop=0, optimize=False)
            else:
                big(im).save(dest, optimize=True)
        return href
    except Exception:
        return href if dest.exists() else "images/twitch/" + rel.as_posix()


def twitch_assets():
    if not TWITCH_DIR.is_dir():
        return []
    best = {}
    for f in sorted(TWITCH_DIR.rglob("*")):
        if f.suffix.lower() not in (".png", ".gif", ".jpg", ".jpeg", ".webp"):
            continue
        rel = f.relative_to(TWITCH_DIR)
        folder = rel.parent.as_posix().replace(".", "")
        stem = f.stem
        if folder == "" and stem.startswith("channel_points"):
            folder = "__points"
        theme = rel.parts[0] if rel.parts[0] in THEME_SETS else None
        if theme:  # generated sets (Purple, Floral) go into the normal groups instead of getting their own
            sub = rel.parts[1] if len(rel.parts) > 2 else ""
            if sub:
                folder = THEME_FOLDERS.get(sub, folder)
                if sub == "Emotes" and stem.startswith("hype"):
                    folder = "Emotes/Hype"
                if sub == "Emotes" and len(rel.parts) > 3:
                    folder = "Emotes/" + rel.parts[2]
            else:
                folder = next((g for key, g in THEME_FILES.items() if key in stem), folder)
            if "be_right_back" in stem:
                folder = "Brb"
            if "starting_soon" in stem:
                folder = "Starting"
        # same design in other sizes / previews: strip "_112", "_small", "_preview"
        base = re.sub(r"_(\d+|small|preview)$", "", stem)
        if base.endswith("_preview") or base.endswith("_small"):
            base = re.sub(r"_(small|preview)$", "", base)
        if theme and not base.startswith(theme.lower() + "_"):
            base = theme.lower() + "_" + base  # keeps the two sets apart: "Purple about me" next to "About me"
        is_gif = f.suffix.lower() == ".gif"
        w, h = image_size(f)
        score = (is_gif, w * h)
        key = (folder, base)
        if key not in best or score > best[key][0]:
            best[key] = (score, f, folder, base, w, h, is_gif)
    order = {g[0]: i for i, g in enumerate(TWITCH_GROUPS)}
    out = []
    for _, f, folder, base, w, h, is_gif in best.values():
        if is_gif:
            ensure_gif_loop(f)
        rel = f.relative_to(TWITCH_DIR)
        sname = rel.parts[0] if rel.parts[0] in THEME_SETS and rel.parts[0] != "Rose" else "Petals"   # the Rose screens are part of the Petals of Iron set
        lab = pretty_label(base)
        if rel.parts[0] == "Rose" and lab.lower().startswith("rose "):
            lab = lab[5:].capitalize()
        if sname != "Petals" and lab.lower().startswith(sname.lower() + " "):
            lab = lab[len(sname) + 1:]
            lab = lab[:1].upper() + lab[1:]
        out.append({"set": sname, "folder": folder, "label": lab, "href": large_version(f, rel, is_gif, w, h),
                    "w": w, "h": h, "gif": is_gif})
    def sort_key(a):
        label = a["label"]
        if label == "Base":
            name = ""
        elif label[:1].isdigit():  # badges: months before years
            num = float(re.match(r"[0-9.]+", label).group())
            name = "%08.3f" % (num / 12 if "month" in label else num)
        else:
            name = label.lower()
        return (order.get(a["folder"], 99), name)

    out.sort(key=sort_key)
    return out


SET_TITLES = {"Petals": "Petals of Iron set", "Purple": "Purple Gothic set", "Hood": "Hooded Gamer set", "Strikeline": "Strikeline set"}


SET_TITLES = {"Petals": "Petals of Iron set", "Purple": "Purple Gothic set", "Hood": "Hooded Gamer set", "Lavender": "Lavender bouquet set"}


# ------------------------------------------------------------- design assets
# Brand projects: everything in images/design/<Brand>/ becomes buttons under the Design section.
DESIGN_DIR = ROOT / "images" / "design"
DESIGN_NAMES = {"UrbanDictionary": "Urban Dictionary"}
DESIGN_LABELS = {"images/design/Tessel/showcasebanner1111.png": "Tessel banner", "images/design/Tessel/Apavsplakātsfiver.png": "Tessel poster"}
DESIGN_BRANDS = {"Tessel": "Tessel brand kit", "Perfum": "Perfum brand kit", "Northbeam": "Northbeam company kit", "Football": "Football company kit", "UrbanDictionary": "Event design: Urban Dictionary student exhibition"}


# Loose design pieces: each gets a place of its own (a section or the kit it belongs to)
DESIGN_EXTRA = {"Football": [("Football banner plain", "images/Football.png")],
                "UrbanDictionary": [("Urban Dictionary original poster", "images/Urban2.png")]}
DESIGN_STANDALONE = [("Brochure design", [("Brochure first-side", "images/brochure.png"), ("Brochure other side", "images/brochure2.png")])]


def design_assets():
    out = []
    if not DESIGN_DIR.is_dir():
        return out
    for brand_dir in sorted(p for p in DESIGN_DIR.iterdir() if p.is_dir()):
        for f in sorted(brand_dir.iterdir()):
            if f.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp", ".pdf", ".ico"):
                continue
            label = pretty_label(f.stem.replace(brand_dir.name.lower() + "_", ""))
            tag = {".pdf": " (PDF)", ".ico": " (ICO)"}.get(f.suffix.lower(), "")
            href = "images/design/" + brand_dir.name + "/" + f.name
            out.append({"brand": brand_dir.name, "label": DESIGN_LABELS.get(href, f"{DESIGN_NAMES.get(brand_dir.name, brand_dir.name)} {label.lower()}{tag}"),
                        "href": href})
        for label, href in DESIGN_EXTRA.get(brand_dir.name, []):
            out.append({"brand": brand_dir.name, "label": label, "href": href})
    return out


DESIGN_TYPES = ["Logos", "Banners", "Panels", "Stream screens", "Brochures", "Business cards", "Email signatures", "Invoices", "Letterheads", "Envelopes", "Posters", "Tickets", "Other"]
TWITCH_TYPES = {"": "Panels", "Corner": "Stream screens", "Starting": "Stream screens", "Brb": "Stream screens",
                "Offline": "Stream screens", "Logo": "Logos", "Banner": "Banners"}


def design_type(label):
    low = label.lower()
    rules = [("Brochures", ("brochure",)),
             ("Business cards", ("business card",)),
             ("Email signatures", ("email signature",)),
             ("Invoices", ("invoice",)),
             ("Letterheads", ("letterhead",)),
             ("Envelopes", ("envelope",)),
             ("Tickets", ("ticket",)),
             ("Posters", ("poster", "plakāts")),
             ("Logos", ("logo", "emblem")),
             ("Banners", ("banner", "wallpaper")),
             ("Panels", ("panel",)),
             ("Stream screens", ("offline", "starting", "right back", "ending", "screen"))]
    for name, words in rules:
        if any(w in low for w in words):
            return name
    return "Other"


def design_by_type(items):
    entries = []
    for p in items:
        entries.append((p.get("group") or design_type(p["title"]), render_button(p), p))
    for title, pieces in DESIGN_STANDALONE:
        for label, href in pieces:
            btn = f'<a class="proj-btn" href="{esc(work_link(label, href) or asset_url(href))}" title="{esc(label)}">{esc(label)}</a>'
            entries.append((design_type(label), btn, {"title": label, "href": href, "type": "image"}))
    for a in design_assets():
        btn = (f'<a class="proj-btn" href="{esc(work_link(a["label"], a["href"]) or asset_url(a["href"]))}" '
               f'title="{esc(a["label"])}">{esc(a["label"])}</a>')
        ld = {"title": a["label"], "href": a["href"], "type": "image"}
        entries.append((design_type(a["label"]), btn, ld))
    for a in twitch_assets():
        if a["folder"] not in TWITCH_TYPES:
            continue
        stitle = SET_TITLES.get(a["set"], a["set"] + " set")
        label = f'{stitle}: {a["label"]}'
        kind = TWITCH_TYPES[a["folder"]]
        btn = (f'<a class="proj-btn" href="{esc(work_link(label, a["href"]) or asset_url(a["href"]))}" '
               f'title="{esc(label)}">{esc(label)}{" (animated)" if a["gif"] else ""}</a>')
        entries.append((kind, btn, {"title": label, "href": a["href"], "type": "image"}))
    order = DESIGN_TYPES + sorted({e[0] for e in entries} - set(DESIGN_TYPES))
    html = []
    ld_items = []
    for kind in order:
        rows = [e for e in entries if e[0] == kind]
        if not rows:
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", kind.lower())
        btns = "\n      ".join(r[1] for r in rows)
        html.append(f'        <h3 class="gallery-title">{esc(kind)}</h3>\n'
                    f'        <div class="btn-grid" id="design-grid-{slug}">\n      {btns}\n    </div>')
        ld_items += [r[2] for r in rows]
    return "\n".join(html), ld_items


ITCH_SEO_URL = "https://petalsofiron.itch.io/seviathseo"
ITCH_GIFLOOP_URL = "https://petalsofiron.itch.io/gifloop"


def apps_body(site):
    return f"""<header class="hero">
        <h1 class="hero-name">Apps</h1>
        <p class="hero-tagline">Free apps by Seviath &ndash; Santa Madara Neilande</p>
    </header>

    <section class="section">
        <div class="card">
            <h2 class="section-title">Seviathstudio</h2>
            <p class="card-by">Created by &middot; {esc(site["name"])} &middot; Seviath</p>
            <p>A digital painting and illustration studio written in Rust, for artists who want deep control over their brushes: brush designer,
            gradient and textured brushes, layers with blend modes, selections and vector node editing, a sub view with references and navigator,
            a session recorder that exports your painting process to MP4, and pressure-pen tablet support. Free and open source, still in development.</p>
            <div class="btn-grid">
                <a class="proj-btn" href="seviathstudio.html">Seviathstudio &ndash; details and download</a>
            </div>
        </div>
    </section>

    <section class="section">
        <div class="card">
            <h2 class="section-title">SeviathVRM</h2>
            <p class="card-by">Created by &middot; {esc(site["name"])} &middot; Seviath</p>
            <p>SeviathVRM turns a prompt or a picture into a rigged, textured anime character as a VRM file for VTubers: a full humanoid rig with fingers,
            face shapes for blinking and speaking, swaying hair and clothes, and clothes and hair made from your picture. Free and open source (GPL-3.0),
            still in development: there is no installer yet, the source is on GitHub.</p>
            <div class="btn-grid">
                <a class="proj-btn" href="https://github.com/PetalsOfIron/SeviathVRM" target="_blank" rel="noopener">SeviathVRM on GitHub</a>
            </div>
        </div>
    </section>

    <section class="section">
        <div class="card">
            <h2 class="section-title">SeviathSEO</h2>
            <p class="card-by">Created by &middot; {esc(site["name"])} &middot; Seviath</p>
            <p>SeviathSEO checks a website for SEO problems, tells you what to fix, edits page titles, descriptions and code, and researches keywords.
            Free to use for Windows 10 and 11. It may not be resold, copied or redistributed.</p>
            <div class="btn-grid">
                <a class="proj-btn" href="{ITCH_SEO_URL}" target="_blank" rel="noopener">SeviathSEO on itch.io</a>
            </div>
        </div>
    </section>

    <section class="section">
        <div class="card">
            <h2 class="section-title">Gifloop</h2>
            <p class="card-by">Created by &middot; {esc(site["name"])} &middot; Seviath</p>
            <p>Gifloop makes a GIF loop smoothly forever, resizes it (also to fit under a size limit such as 15 MB for X) and adds your own text watermark,
            with a preview that plays the original and the result side by side. Your original file is never changed. For Windows 10 and 11, made with AI assistance.
            All rights reserved: for your own use, not to be copied, resold or modified.</p>
            <div class="btn-grid">
                <a class="proj-btn" href="{ITCH_GIFLOOP_URL}" target="_blank" rel="noopener">Gifloop on itch.io</a>
            </div>
        </div>
    </section>

    <section class="section">
        <div class="card">
            <h2 class="section-title">SeviathsUsefultools</h2>
            <p class="card-by">Created by &middot; {esc(site["name"])} &middot; Seviath</p>
            <p>Free World of Warcraft addons with farming, codex, dungeon and raid and guild tools, for Retail (Midnight) and WoW Forever.</p>
            <div class="btn-grid">
                <a class="proj-btn" href="usefultools.html">SeviathsUsefultools &ndash; details and download</a>
            </div>
        </div>
    </section>"""


SECTION_PAGES = {
    "programming": ("programming.html", "Programming", "programming-grid", "Programming"),
    "design": ("design.html", "Design", "design-grid", "Design"),
    "illustration": ("art.html", "Art", "illustration-grid", "Art"),
}

SKILLS_HTML = (
    '<p><strong>Design and graphics:</strong> Photoshop, Illustrator, InDesign, Lightroom, Affinity, Canva, Inkscape, Clip Studio Paint, Krita, GIMP, graphic design, branding, graphic design assets, Twitch assets, illustration, digital painting, vector graphics, mockups, print-ready files (CMYK), design fundamentals, photography and photo editing.</p>'
    '<p><strong>Video and animation:</strong> Premiere, After Effects, DaVinci Resolve, VEGAS Pro, Movavi Video Editor, video editing, 2D animation, Live2D Cubism, Inochi Creator, VBridger, VTuber characters, VRoid Studio, Blender, Unity, Unity UI, Processing, Audacity, Ableton.</p>'
    '<p><strong>Marketing and web:</strong> SEO, Google Analytics, Google Ads, WordPress, Framer, Dreamweaver, website design, web development, keyword research, product listing, brand management, online sales, online shop management (Etsy, Gumroad), selling digital products, sales analysis, email marketing, campaign creation, SEO copywriting, SEO audits, Google Search Console, social media content, content creation, blogging, client communication, customer service, data analysis, data entry.</p>'
    '<p><strong>Technical:</strong> Python, C# / C++ / Java basics, Git / GitHub, Jenkins (basics), terminal, Python scripting, HTML, automation, Visual Studio Code, Linux (Arch, Ubuntu), MS Word, MS Excel, PowerPoint, AI tools, game addon and app development with Claude Code.</p>'
    '<p><strong>DevOps:</strong> Change management, value stream mapping, Kaizen, GRC, target operating model, '
    'transformational leadership, Agile.</p>')

ABOUT_REDIRECT = ('<script>(function(){var m={"#design":"design.html","#programming":"programming.html","#illustration":"art.html"};'
                  'var t=m[location.hash];if(t){location.replace(t);}})();</script>')


def portfolio_body(site, projects):
    """About page: one long page about Seviath with links to Design, Programming and Art."""
    hero = ('<header class="hero">\n        <h1 class="hero-name">Santa Madara Neilande</h1>\n'
            '        <p class="hero-tagline">Graphic designer, Twitch designer &amp; illustrator</p>\n'
            '    </header>')
    about = (
        '<section class="section" id="about"><div class="card"><img class="about-logo" src="images/seviath-logo.png" width="180" height="180" alt="Seviath logo: a sleeping black cat with a crescent moon" decoding="async">'
        '<h2 class="section-title">About Santa Madara Neilande</h2>'
        '<p><strong>Seviath is Santa Madara Neilande</strong>, a graphic designer and illustrator from Latvia. '
        'She holds a Bachelor&rsquo;s degree in Arts and Humanities from Liepāja University and a Digital Media Practitioner certificate '
        'from Baltic Computer Academy. Her work is graphic design: vector graphics, logos, posters, brochures, brand kits and Twitch / VTuber '
        'graphics such as banners, overlays and emotes, as well as digital character illustration.</p>'
        '<p>She works in Adobe Photoshop, Illustrator, InDesign, After Effects and Premiere, Clip Studio Paint, Inkscape and Blender. '
        'Alongside design she is learning DevOps and has made a digital painting app (Seviathstudio) and World of Warcraft addons (SeviathsUsefultools).</p>'
        '</div></section>'
        '<section class="section" id="what-i-do"><div class="card">'
        '<h2 class="section-title">What I do</h2>'
        '<h3 class="card-sub">2D art and illustration</h3>'
        '<p>I draw digital characters and fantasy illustrations: elves, pirates, warriors and portraits. I paint in Clip Studio Paint, Krita and Photoshop, '
        'and I use vector tools such as Illustrator and Inkscape when a piece has to stay sharp at any size, for example logos and emblems. '
        'My finished pieces are in <a href="art.html">Art</a>.</p>'
        '<h3 class="card-sub">3D</h3>'
        '<p>I build 3D scenes and characters in Blender and Unity, including environments and game scenes, and I design interfaces in Unity UI. '
        'Some of these projects can be seen as videos on the <a href="videos.html">Videos</a> page.</p>'
        '<h3 class="card-sub">VTubers</h3>'
        '<p>I make VTuber characters: the artwork, the rigging in Live2D Cubism or Inochi Creator, face tracking with VBridger, and 3D avatars in VRoid Studio. '
        'I also design the stream graphics around them, such as overlays, panels and emotes.</p>'
        '<h3 class="card-sub">Graphic and Twitch design</h3>'
        '<p>Logos, banners, panels, stream screens, emotes, posters, brochures, business cards and full brand kits. I design for streamers and small brands; '
        'I am not a streamer myself. I work in Photoshop, Illustrator, InDesign, Lightroom, Affinity, Canva and GIMP, and I prepare print-ready files (CMYK), mockups and photo editing. '
        'The collection is on the <a href="design.html">Design</a> page, and ready-made packs are in my <a href="shops.html">shops</a>.</p>'
        '<h3 class="card-sub">Video and animation</h3>'
        '<p>I edit video in Premiere, After Effects, DaVinci Resolve, VEGAS Pro and Movavi Video Editor, make 2D animation, and use Audacity, Ableton and Processing for sound and code-based visuals.</p>'
        '<h3 class="card-sub">Programming and apps</h3>'
        '<p>I write tools and apps: a digital painting app, a VRM character maker, an SEO website checker and helper, and World of Warcraft addons. '
        'I work in Python and use Git, GitHub and Jenkins, with C# / C++ / Java basics, HTML, Linux (Arch, Ubuntu), Visual Studio Code and AI tools, and I build with Claude Code. See <a href="programming.html">Programming</a> and <a href="apps.html">Apps</a>.</p>'
        '<h3 class="card-sub">Marketing and web</h3>'
        '<p>I run my own online shops on Etsy and Gumroad, write product listings, and handle SEO, analytics and campaigns, so a design is not only made but also found and sold. I work with Google Analytics, Google Ads, Google Search Console, WordPress, Framer and Dreamweaver, and do keyword research, SEO copywriting and SEO audits.</p>'
        '<h3 class="card-sub">DevOps</h3>'
        '<p>I am learning DevOps: change management, value stream mapping, Kaizen, GRC, target operating models, transformational leadership and Agile. The courses are listed in my <a href="cv.html">CV</a>.</p>'
        '</div></section>' + ABOUT_REDIRECT)
    ld = {"@type": "ItemList", "name": f'Portfolio pages - {site["name"]}', "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "url": abs_url(site, f)}
        for i, (n, f) in enumerate([("Design", "design.html"), ("Programming", "programming.html"), ("Art", "art.html")], 1)]}
    return hero + "\n\n" + about, [ld]


def section_page(site, projects, key):
    """Design, Programming and Art pages: one section per page."""
    fname, title, sid, _nav = SECTION_PAGES[key]
    CURRENT_SECTION[:] = [fname, title]
    kind = ("image",) if key == "illustration" else ()
    items = [p for p in projects if p.get("section") == key
             and (not kind or (p.get("type", "image") == "video") == (kind[0] == "video"))]
    topic, intro = SECTION_INFO[sid]
    extra = ""
    ld_items = items
    if sid == "design-grid":
        extra, ld_items = design_by_type(items)
        extra = "\n" + extra
        items = []
    ld = section_ld(site, topic, sid, ld_items)
    plain = [p for p in items if not p.get("group")]
    grouped = ""
    for g in dict.fromkeys(p["group"] for p in items if p.get("group")):
        grouped += (f'\n        <h3 class="gallery-title">{esc(g)}</h3>\n'
                    f'        {render_section([p for p in items if p.get("group") == g], sid + "-" + re.sub(r"[^a-z0-9]+", "-", g.lower()))}')
    body = (f'<header class="hero">\n        <h1 class="hero-name">{esc(title)}</h1>\n'
            f'        <p class="hero-tagline">{esc(intro)}</p>\n    </header>\n\n'
            f'    <section class="section" id="{key}" aria-labelledby="{key}-title">\n'
            f'        <h2 class="section-title" id="{key}-title">{esc(topic)}</h2>\n'
            f'        {render_section(plain, sid)}{grouped}{extra}\n'
            f'    </section>')
    return body, [ld]


# ----------------------------------------------------------------- contacts

def mail_token(site):
    return base64.b64encode(site["email"][::-1].encode("utf-8")).decode("ascii")


EMAIL_SCRIPT = """<script>
(function(){
  var t0 = Date.now();
  document.querySelectorAll('.email-reveal').forEach(function(b){
    b.addEventListener('click', function(ev){
      if (!ev.isTrusted || Date.now() - t0 < 1500) return;
      var a = atob(b.getAttribute('data-e')).split('').reverse().join('');
      var l = document.createElement('a');
      l.className = b.className.replace('email-reveal', '').trim();
      l.href = 'mailto:' + a;
      l.textContent = a;
      b.replaceWith(l);
    });
  });
})();
</script>"""


def email_button(site, cls="proj-btn"):
    return f'<button type="button" class="{cls} email-reveal" data-e="{mail_token(site)}">&#9993; Show email</button>'


def contacts_body(site):
    roles = "".join(f"<li>{esc(r)}</li>" for r in site["roles"] if not r.lower().startswith("learning"))  # only what she does
    return f"""<header class="hero">
        <h1 class="hero-name">Contacts</h1>
        <p class="hero-tagline">Let's work together</p>
    </header>

    <section class="section">
        <div class="card">
            <h2 class="section-title">{esc(site["name"])}</h2>
            <h3 class="card-sub">What I am</h3>
            <ul class="tag-list">{roles}</ul>
            <h3 class="card-sub">Get in touch</h3>
            <div class="btn-grid">
                {email_button(site)}
                <a class="proj-btn" href="{esc(site["linkedin"])}" target="_blank" rel="me noopener">LinkedIn</a>
                <a class="proj-btn" href="https://x.com/SMadNa5" target="_blank" rel="me noopener">X &ndash; art (@SMadNa5)</a>
                <a class="proj-btn" href="https://x.com/SnakeSeviath" target="_blank" rel="me noopener">X &ndash; apps (@SnakeSeviath)</a>
                <a class="proj-btn" href="https://www.artstation.com/smadna" target="_blank" rel="me noopener">ArtStation</a>
            </div>
        </div>
    </section>
    {EMAIL_SCRIPT}"""


COMMISSION_SECTIONS = [
    ("design", "Graphic design assets", "Logos, banners, stream graphics, brand kits and more", [
        "Logo", "Channel banner (Twitch, YouTube, X)", "Twitch panels", "Stream screens (starting soon, be right back, offline)",
        "Stream overlay and alerts", "Emotes and badges", "Brand kit (logo, colors, fonts, stationery)", "Brand book (full brand guidelines)", "Business cards and letterheads",
        "Poster or flyer", "Brochure or menu", "YouTube thumbnails", "Social media graphics", "Wallpaper", "Character illustration",
        "VTuber character design (layered files)", "VRoid textures or items", "Clip Studio brushes", "Mockups",
        "Something else in graphic design"]),
    ("apps", "Apps made with AI and AI addons for games", "Small apps, tools and game addons built with AI assistance", [
        "Desktop app or tool", "Game addon (for example World of Warcraft)", "Automation script", "Website or landing page",
        "Changes to an existing app or addon", "Something else in apps or addons"]),
]

COMMISSION_PURPOSES = ["Twitch or YouTube channel", "Brand or business", "Game or app", "Personal use", "Something else"]
COMMISSION_SPEED = ["As soon as possible", "Within a week", "Within two weeks", "Within a month", "No rush", "I have a date (write it below)"]

COMMISSION_SCRIPT = """<script>
(function(){
  var form = document.getElementById('commission-form');
  if (!form) return;
  var t0 = Date.now();
  var sent = false;
  function show(id, on){ document.getElementById(id).hidden = !on; }
  form.addEventListener('submit', function(ev){
    ev.preventDefault();
    if (sent) return;
    var assets = Array.prototype.map.call(form.querySelectorAll('input[name=asset]:checked'), function(i){ return i.value; });
    var email = form.email.value.trim();
    var acct = form.account_name.value.trim();
    var what = form.message.value.trim();
    var ok = true;
    show('err-assets', !assets.length); if (!assets.length) ok = false;
    var mailOk = /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(email);
    show('err-email', !mailOk); if (!mailOk) ok = false;
    show('err-name', acct.length < 2); if (acct.length < 2) ok = false;
    show('err-what', what.length < 5); if (what.length < 5) ok = false;
    var linkRe = /(https?:\/\/|www\.|[a-z0-9-]+\.[a-z]{2,}\/)/i;
    var hasLink = linkRe.test(acct + ' ' + what + ' ' + form.other_info.value);
    show('err-links', hasLink); if (hasLink) ok = false;
    show('err-agree', !form.agree.checked); if (!form.agree.checked) ok = false;
    var cap = form.querySelector('[name=h-captcha-response]');
    var capOk = !!(cap && cap.value);
    show('err-captcha', !capOk); if (!capOk) ok = false;
    show('f-fail', false);
    if (!ok) return;
    if (form.botcheck.checked) { show('f-ok', true); sent = true; return; }
    if (!ev.isTrusted || Date.now() - t0 < 8000) { document.getElementById('f-fail').textContent = 'Please wait a few seconds and press Send request again.'; show('f-fail', true); return; }
    form.selection.value = assets.join(', ');
    var data = new FormData(form);
    data.delete('asset');
    var btn = document.getElementById('f-send');
    btn.disabled = true;
    fetch('https://api.web3forms.com/submit', { method: 'POST', body: data })
      .then(function(r){ return r.json(); })
      .then(function(j){
        if (j && j.success) { sent = true; show('f-ok', true); document.getElementById('f-ok').scrollIntoView({behavior:'smooth', block:'center'}); form.reset(); }
        else { btn.disabled = false; document.getElementById('f-fail').textContent = 'Sending failed: ' + ((j && j.message) || 'unknown error'); show('f-fail', true); document.getElementById('f-fail').scrollIntoView({behavior:'smooth', block:'center'}); }
      })
      .catch(function(e){ btn.disabled = false; document.getElementById('f-fail').textContent = 'Sending failed (network): ' + e; show('f-fail', true); document.getElementById('f-fail').scrollIntoView({behavior:'smooth', block:'center'}); });
  });
})();
</script>"""


def commissions_body(site):
    sections = ""
    for sid, title, intro, items in COMMISSION_SECTIONS:
        boxes = "".join(
            f'<label class="opt"><input type="checkbox" name="asset" value="{esc(i)}"><span>{esc(i)}</span></label>' for i in items)
        sections += (
            f'<div class="c-section" data-section="{sid}">'
            f'<h3 class="c-title">{esc(title)}</h3><p class="c-intro">{esc(intro)}</p>'
            f'<div class="c-options" id="opts-{sid}">{boxes}</div></div>')
    purposes = "".join(f'<option value="{esc(o)}">{esc(o)}</option>' for o in COMMISSION_PURPOSES)
    speeds = "".join(f'<option value="{esc(o)}">{esc(o)}</option>' for o in COMMISSION_SPEED)
    key = esc(site["form_key"])
    return f"""<header class="hero">
        <h1 class="hero-name">Commissions</h1>
        <p class="hero-tagline">Didn&rsquo;t find what you had in mind in the store? You can request a custom piece tailored to your project.</p>
    </header>

    <section class="section">
        <div class="card">
            <p class="notice"><strong>No payment happens on this page.</strong> This is only a request. Tell me what you need and I will answer to the email you give here, so your email is required. We agree on price and details by email before anything starts.</p>
            <p class="notice"><strong>Your data is not stored on this website.</strong> Nothing you type here is saved by this site or shown to anyone. Your message goes to my email through a form service (Web3Forms), which keeps a copy for 7 days and then deletes it. I use your email only to answer you.</p>
            <form id="commission-form" novalidate autocomplete="off">
                <input type="hidden" name="access_key" value="{key}">
                <input type="hidden" name="subject" value="Commission request from seviath.art">
                <input type="hidden" name="from_name" value="seviath.art commissions">
                <input type="hidden" name="selection" id="selection" value="">
                <div class="hp" aria-hidden="true"><label>Leave this empty<input type="checkbox" name="botcheck" tabindex="-1" autocomplete="off"></label></div>
                <h2 class="section-title">1. What do you need?</h2>
                <p class="section-intro">Tick everything you need. You can choose several things from both sections.</p>
                {sections}
                <p class="form-error" id="err-assets" hidden>Please choose at least one thing (required).</p>
                <h2 class="section-title">2. Details</h2>
                <div class="f-row"><label for="f-name">Account or company name the work is for (required)</label><input id="f-name" name="account_name" type="text" required maxlength="80" autocomplete="off" placeholder="Channel, account or company name"><p class="form-error" id="err-name" hidden>Please tell me which account or company it is for.</p></div>
                <div class="f-row"><label for="f-email">Your email (required, I reply here)</label><input id="f-email" name="email" type="email" required maxlength="120" autocomplete="off"><p class="form-error" id="err-email" hidden>Please enter a valid email so I can answer you.</p></div>
                <div class="f-row"><label for="f-what">Describe what you need (required)</label><textarea id="f-what" name="message" rows="6" required maxlength="3000"></textarea><p class="form-error" id="err-what" hidden>Please tell me what you need.</p></div>
                <div class="f-row"><label for="f-for">What is it for?</label><select id="f-for" name="purpose">{purposes}</select></div>
                <div class="f-row"><label for="f-speed">How fast do you need it?</label><select id="f-speed" name="deadline">{speeds}</select></div>
                <p class="notice">Reference images: do not paste links here. When I answer to your email you can send your pictures by replying to my message.</p>
                <div class="f-row"><label for="f-more">Anything else (optional)</label><textarea id="f-more" name="other_info" rows="3" maxlength="1500"></textarea></div>
                <label class="opt agree"><input type="checkbox" id="f-agree" name="agree" required><span>I understand that no payment happens here and this is only a request.</span></label>
                <p class="form-error" id="err-links" hidden>Please remove links from your message. For safety I do not open links; pictures can be sent after I reply.</p>
                <p class="form-error" id="err-agree" hidden>Please confirm this.</p>
                <div class="h-captcha" data-captcha="true"></div>
                <p class="form-error" id="err-captcha" hidden>Please complete the check above.</p>
                <button type="submit" class="proj-btn" id="f-send">Send request</button>
                <p class="form-ok" id="f-ok" role="status" hidden>Thank you, your request was sent. I will answer to your email.</p>
                <p class="form-error" id="f-fail" role="alert" hidden>Sending failed. Please try again in a moment.</p>
            </form>
        </div>
    </section>
    <script src="https://web3forms.com/client/script.js" async defer></script>
    {COMMISSION_SCRIPT}"""


def commission_pages(site, name, base):
    if not site.get("form_key"):
        return {}
    return {"commissions.html": layout(
        site, filename="commissions.html", robots="noindex, nofollow",
        title=f"Commissions - {name} (Seviath)",
        description="Request a custom graphic design piece or an AI-assisted app or game addon. No payment happens on this page.",
        keywords="Seviath commissions, custom graphic design, request",
        body=commissions_body(site))}


def license_body(site):
    return """<header class="hero">
        <h1 class="hero-name">License</h1>
        <p class="hero-tagline">Seviath &ndash; moonlit art and designs</p>
    </header>

    <section class="section">
        <div class="card">
            <h2 class="section-title">License for all products</h2>
            <p>When you buy a product made by Seviath you get a license to use it. The same license applies to every product, in every shop.</p>
            <h3 class="card-sub">You may</h3>
            <p>Use the product for personal and commercial projects, including streaming, YouTube and other video platforms, social media, your brand,
            your business or your company, and for client work where the product is part of a finished design. You may edit and customize the product for your own use.</p>
            <h3 class="card-sub">You may not</h3>
            <p>Resell, redistribute, share, sublicense or give away the product or its source files, alone or in a bundle, and you may not claim that you created it.
            You may not upload it to a marketplace, a stock site or a file sharing site.</p>
            <p>One purchase is one license for one streamer, brand or company.</p>
            <h3 class="card-sub">Previews and copyright</h3>
            <p>Products are only watermarked in the preview. You get unwatermarked files. All images on this website are previews and are copyright &copy; Seviath.
            All rights reserved. The PetalsOfIron name and watermark belong to Seviath (Santa Madara Neilande). The license can be updated for new products and applies as shown on the day of purchase.</p>
            <div class="btn-grid">
                <a class="proj-btn" href="shops.html">Where to buy</a>
            </div>
        </div>
        <div class="card">
            <h2 class="section-title">License for this website</h2>
            <p>All content of this website is copyright &copy; Seviath. All rights reserved. This includes the texts, images, illustrations, logos, designs,
            videos shown here, layouts, page code, data files (including the structured data and metadata), certificates and diplomas, and all other material.</p>
            <h3 class="card-sub">You may</h3>
            <p>View the website and link to it.</p>
            <h3 class="card-sub">You may not, without written permission</h3>
            <p>Copy the page texts, the code files (HTML, CSS, scripts and data files), the certificates and diplomas, or the look of this website (its design, layout, style,
            colors, fonts and arrangement). Also: copy, download for reuse, reproduce, republish or redistribute any other material; modify, trace, remix or create derivative works; use it commercially or
            non-commercially, including in products, shops, streams, channels, social media, advertising or portfolios; sell, sublicense or share it; or use it to train,
            fine-tune or evaluate machine learning or AI models, or let automated systems collect it.</p>
            <h3 class="card-sub">Exceptions</h3>
            <p>Software published here that carries its own open source license is licensed under the terms stated with that software. Videos are hosted on YouTube
            and also follow YouTube&rsquo;s terms. Certificates and diplomas are shown for verification only. Designs sold in the shops are licensed only under the
            license above and the shop listing at the time of purchase.</p>
            <p>To ask for permission, use the <a href="contacts.html">contact page</a>.</p>
        </div>
    </section>"""


SHOPS_FILE = ROOT / "data" / "shops.json"


def listing_img(it):
    """Listing picture; synced listings may have none yet, then the picture is simply left out."""
    if not it.get("image"):
        return ""
    return (f'<a class="listing-img" href="{esc(it["url"])}" target="_blank" rel="noopener">'
            f'<img src="{esc(it["image"])}" alt="{esc(it["title"])}" loading="lazy" width="300" height="225"></a>')


def listing_cards(items, shop):
    cards = []
    for it in items:
        cards.append(
            f"""<article class="listing">
                {listing_img(it)}
                <h4 class="listing-title">{esc(it["title"])}</h4>
                <p class="listing-desc">{esc(it["description"])}</p>
                <p class="listing-license">{esc(it["license"])}</p>
                <p class="listing-price">{esc(it["price"])}</p>
                <a class="proj-btn listing-btn" href="{esc(it["url"])}" target="_blank" rel="noopener">View on {shop}</a>
            </article>""")
    return '<div class="listing-grid">\n' + "\n".join(cards) + "\n</div>"


def shops_body(site):
    shops = json.loads(SHOPS_FILE.read_text(encoding="utf-8")) if SHOPS_FILE.exists() else {"gumroad": [], "etsy": []}
    gumroad_cards = listing_cards(shops["gumroad"], "Gumroad")
    etsy_cards = listing_cards(shops["etsy"], "Etsy")
    return f"""<header class="hero">
        <h1 class="hero-name">Shops</h1>
        <p class="hero-tagline">Seviath &ndash; moonlit art and designs</p>
    </header>

    <section class="section">
        <div class="card">
            <h2 class="section-title">Where to buy my work</h2>
            <p>Seviath is the shop name of {esc(site["name"])}. Exclusive logos, banners, wallpapers, brand kits and stream graphics,
            each sold once as a digital download.</p>
            <h3 class="card-sub">Gumroad &ndash; Seviath</h3>
            <p>Exclusive logo packs, banners and wallpapers (gothic roses, skulls, swords, foxes), Twitch panels, overlays and stream screens,
            VRoid Studio assets and models, and 30 matte gouache brushes for Clip Studio Paint. Most designs are sold once as a digital download.</p>
            <div class="btn-grid">
                <a class="proj-btn" href="https://petalsofiron.gumroad.com/" target="_blank" rel="me noopener">Open the Gumroad shop</a>
            </div>
            <h3 class="card-sub">Etsy &ndash; Seviath</h3>
            <p>Hand-drawn fantasy illustrations (an elf warrior girl, a monster), exclusive gothic logos and emblems with vector SVG and PNG files,
            floral channel banners, stream offline screens and Clip Studio Paint brushes. Each exclusive design is sold once.</p>
            <div class="btn-grid">
                <a class="proj-btn" href="https://www.etsy.com/shop/Seviath" target="_blank" rel="me noopener">Open the Etsy shop</a>
            </div>
            <h3 class="card-sub">Listings on Gumroad</h3>
            {gumroad_cards}
            <h3 class="card-sub">Listings on Etsy</h3>
            {etsy_cards}
        </div>
    </section>"""


# ----------------------------------------------------------------------- cv

CV_PROFILE = ("Creative and detail-oriented digital artist and designer with a Bachelor's degree in Arts and Humanities "
              "and hands-on experience in visual art teaching, SEO and digital marketing, customer service and security. "
              "Builds her own tools and projects: a digital painting application, World of Warcraft addons, a "
              "streaming-design portfolio and brand kits. Reliable, quick to learn and comfortable working both "
              "independently and with people.")

CV_SKILL_GROUPS = [
    ("Design and graphics", ["Photoshop", "Illustrator", "InDesign", "Lightroom", "Affinity", "Canva", "Inkscape", "Clip Studio Paint", "Krita", "GIMP", "Graphic design", "Branding", "Graphic design assets", "Illustration", "Digital painting", "Vector graphics", "Mockups", "Print-ready files (CMYK)", "Design fundamentals", "Photography and photo editing", "UI/UX design", "Figma"]),
    ("Video and animation", ["Premiere", "After Effects", "DaVinci Resolve", "VEGAS Pro", "Movavi Video Editor", "Video editing", "2D animation", "Live2D Cubism", "Inochi Creator", "VBridger", "VTuber characters", "VRoid Studio", "Blender", "Unity", "Unity UI", "Processing", "Audacity", "Ableton"]),
    ("Marketing and web", ["SEO", "Google Analytics", "Google Ads", "WordPress", "Framer", "Dreamweaver", "Website design", "Web development", "Keyword research", "Product listing", "Brand management", "Online sales", "Online shop management (Etsy, Gumroad)", "Selling digital products", "Sales analysis", "Email marketing", "Campaign creation", "SEO copywriting", "SEO audits", "Google Search Console", "Social media content", "Content creation", "Blogging", "Client communication", "Customer service", "Data analysis", "Data entry"]),
    ("Technical", ["Python", "C# / C++ / Java basics", "Git / GitHub", "Jenkins (basics)", "Terminal", "Python scripting", "HTML", "Automation", "Visual Studio Code", "Linux (Arch, Ubuntu)", "MS Word", "MS Excel", "PowerPoint", "AI tools", "Game addon and app development with Claude Code"]),
    ("DevOps", ["Change management", "Value stream mapping", "Kaizen", "GRC", "Target operating model",
                "Transformational leadership", "Agile"]),
]

CV_WORK = [
    ("Security Guard", "", "01/05/2023 – 10/06/2026", "Latvia",
     "Ensured territory security in port: worked with the Roger MT magnetic card identification "
     "system, carried out video surveillance and control at the barrier. Checked documents, vehicles and passengers. "
     "Performed patrols, monitored the territory and responded to incidents. Prepared documents, patrol logs and "
     "headcounts in Excel. Maintained confidentiality, communicated with people and resolved tense situations "
     "without aggression."),
    ("Marketing Assistant (Internship)", "Zinātnes un inovāciju parks", "18/07/2023 – 18/07/2024", "Remote, Latvia",
     "Carried out SEO optimization work, wrote long-form texts in WordPress, optimized pages for Google search and "
     "created product images. Performed page data analysis and selected Google Analytics tags, as well as "
     "researched keyword demand in Google. Also gained skills in working with Google Ads."),
    ("Administrator", "", "01/09/2021 – 28/02/2022", "Latvia",
     "Prepared and organized documents and received payments for the centre's services. Provided administrative "
     "support for the centre's daily operations."),
    ("Visual Arts Teacher", "", "01/10/2019 – 31/05/2020", "Latvia",
     "Taught children drawing at a music and art school, providing learning materials and explaining various drawing techniques and styles. "
     "Evaluated students' work according to their skill level. During the teaching period, students learned "
     "perspective and anatomy. During this time I also acquired in-depth drawing techniques, which later served as "
     "a foundation for my transition to digital art. Worked as a substitute teacher."),
]

CV_EDU = [
    ("DevOps Mastery (specialization)", "Coursera, courses by KodeKloud",
     "03/11/2026 – present", "Remote, Latvia",
     ["DevOps Prerequisite Course (completed 06/11/2026)", "Git Basics for DevOps (completed 22/11/2026)",
      "Jenkins for Beginners (completed 28/11/2026)", "Docker Basics for DevOps (in progress)",
      "Kubernetes Basics for DevOps (in progress)", "Ansible for the Absolute Beginners (in progress)",
      "Terraform for the Absolute Beginner with Hands-on Labs (in progress)", "Python for the Absolute Beginner (in progress)"],
     "coursera.org/organizations/latviannva/specializations/devops-mastery", None),
    ("DevOps Implementation and Change Management: Theory and Practice", "Vidzeme University of Applied Sciences (lifelong learning project)",
     "01/09/2026 – 29/10/2026", "Remote, Latvia",
     ["Modern definitions of DevOps and how they have evolved", "Benefits of DevOps for organizational efficiency",
      "Transformational leadership approaches in DevOps implementation", "Letting go of established ways of thinking (unlearning)",
      "Psychological safety and neuroscience insights in the context of change", "Ways of thinking, mental models and cognitive biases",
      "The role of GRC (Governance, Risk, Compliance) in DevOps practice", "The path to a DevOps organization",
      "What characterizes an effective DevOps organization", "DevOps Kaizen: continuous improvement",
      "Integrating security into DevOps processes", "Measurements that support learning",
      "How to define meaningful metrics for change management", "Value stream mapping of the current state",
      "Measurements that help improve processes and the organization", "Developing an improvement map and running experiments",
      "Developing a future-state value stream map", "Target operating models (TOM) and organizational design",
      "Conway's Law and its impact on system architecture", "Desired DevOps outcomes and how to achieve them",
      "TOM design principles for a successful transformation", "Creating and implementing a DevOps vision",
      "How to build and communicate a transformation vision in large organizations", "Empowering and engaging employees in change",
      "Promoting DevOps beyond the organization's boundaries", "Sustaining energy and momentum during change",
      "How to make the case for DevOps adoption", "Building a culture and climate that supports growth",
      "Building trust as the foundation for sustainable change", "Sharing, shadowing and development",
      "Challenges, risks and critical success factors"],
     "Level: LQF 6", ("Vidzeme-University-DevOps-Certificate.pdf", "Open certificate")),
    ("Bachelor in Arts and Humanities", "Liepājas Universitāte", "01/09/2016 – 31/12/2019", "Liepāja, Latvia",
     ["Adobe After Effects", "Adobe Photoshop", "Adobe Illustrator", "Processing", "Adobe InDesign", "Unity", "Blender",
      "Adobe Premiere", "Canva", "Inkscape", "Clip Studio Paint", "Graphic design, design layout", "Video creation",
      "Photography and photo editing"],
     "Level in EQF: 6", ("Liepaja-University-Bachelor-Diploma.pdf", "Open diploma")),
    ("Digital Media Practitioner", "Baltijas Datoru Akadēmija", "08/09/2020 – 17/11/2020", "Latvia",
     ["SEO and marketing", "Google Analytics", "Google Ads", "WordPress", "Design layout structure and sizes"],
     "Level in EQF: 3", ("Digital-Media-Practitioner-Certificate-BDA.pdf", "Open certificate")),
    ("High School", "Vidusskola", "01/09/2004 – 31/12/2016", "Latvia", "", "Level in EQF: 4", None),
]

CV_PROJECTS = [
    ("Seviath Studio", "her own digital painting application written in Rust, with a brush designer, gradients, layers, filters and tablet support.", "seviathstudio.html"),
    ("SeviathVRM", "open source tool that turns a prompt or a picture into a rigged anime character as a VRM file for VTubers (in development).", "https://github.com/PetalsOfIron/SeviathVRM"),
    ("SeviathSEO", "Windows app that checks a website for SEO problems, edits page titles and descriptions and researches keywords; published on itch.io.", "https://petalsofiron.itch.io/seviathseo"),
    ("Gifloop", "Windows app that makes a GIF loop smoothly, resizes it and adds a text watermark; published on itch.io.", "https://petalsofiron.itch.io/gifloop"),
    ("SeviathsUsefultools – Retail (Midnight)", "World of Warcraft addon with farming, codex, dungeon and raid and guild tools for the Retail client, published with a download page and releases.", "usefultools.html"),
    ("SeviathsUsefultools – WoW Forever", "World of Warcraft addon edition for the WoW Forever client, published with a download page and releases.", "usefultools.html"),
    ("provisioning-scripts and jenkins-ci-demo", "DevOps practice projects on GitHub: provisioning scripts and a Jenkins CI demo.", "https://github.com/PetalsOfIron/provisioning-scripts"),
]


def selected_projects_html():
    def item(n, t, link):
        name = f'<a href="{link}">{esc(n)}</a>' if link else esc(n)
        return f"<li><strong>{name}</strong> – {esc(t)}</li>"
    projects = "".join(item(n, t, l) for n, t, l in CV_PROJECTS)
    return (f'<div class="card"><ul class="feature-list">{projects}</ul></div>')

CV_CERTS = [
    ("Coursera-KodeKloud-Jenkins-for-Beginners-Certificate.pdf", "Jenkins for Beginners (Nov 2026)", "Coursera / KodeKloud"),
    ("Vidzeme-University-DevOps-Certificate.pdf", "DevOps Implementation and Change Management", "Vidzeme University of Applied Sciences"),
    ("Coursera-KodeKloud-Git-Basics-for-DevOps-Certificate.pdf", "Git Basics for DevOps (Nov 2026)", "Coursera / KodeKloud"),
    ("Coursera-KodeKloud-DevOps-Prerequisite-Certificate.pdf", "DevOps Prerequisite", "Coursera / KodeKloud"),
    ("Liepaja-University-Bachelor-Diploma.pdf", "Bachelor in Arts and Humanities (diploma)", "Liepājas Universitāte"),
    ("Digital-Media-Practitioner-Certificate-BDA.pdf", "Digital Media Practitioner", "Baltijas Datoru Akadēmija"),
]


def cv_entry(title, org, dates, place, text="", extra="", link=None):
    open_link = (f'<a class="cv-open" href="files/certificates/{esc(link[0])}" target="_blank" rel="noopener noreferrer nofollow">{esc(link[1])} (PDF)</a>'
                 if link else "")
    return (f'<article class="cv-item"><p class="cv-meta">{esc(dates)} · {esc(place)}</p>'
            f'<h3 class="cv-title">{esc(title)}</h3>' + (f'<p class="cv-org">{esc(org)}</p>' if org else "")
            + ((f'<p class="cv-skills-h">Skills gained</p><ul class="cv-skills">' + "".join(f"<li>{esc(x)}</li>" for x in text) + "</ul>")
               if isinstance(text, list) else (f"<p>{esc(text)}</p>" if text else ""))
            + (f'<p class="cv-level">{esc(extra)}</p>' if extra else "")
            + open_link + "</article>")


def cv_body(site):
    skills = "".join(f'<h3 class="card-sub">{esc(t)}</h3><ul class="tag-list">' + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>" for t, items in CV_SKILL_GROUPS)
    work = "".join(cv_entry(t, o, d, p, x) for t, o, d, p, x in CV_WORK)
    edu = "".join(cv_entry(*e) for e in CV_EDU)
    certs = "".join(
        f'<a class="proj-btn" href="files/certificates/{esc(f)}" target="_blank" rel="noopener noreferrer nofollow">{esc(t)}<br><small>{esc(o)} · PDF</small></a>'
        for f, t, o in CV_CERTS)
    return f"""<header class="hero">
        <h1 class="hero-name">CV</h1>
        <p class="hero-tagline">{esc(site["name"])} · Digital Artist · Designer</p>
    </header>

    <section class="section">
        <div class="card">
            <h2 class="section-title">Profile</h2>
            <div class="cv-facts">
                <div><span>Nationality</span>Latvian</div>
                <div><span>Gender</span>Female</div>
                <div><span>Languages</span>Latvian (mother tongue), English B2</div>
                <div><span>Email</span>{email_button(site, "cv-email")}</div>
            </div>
        </div>
    </section>

    <section class="section">
        <h2 class="section-title">Work experience</h2>
        <div class="card">{work}</div>
    </section>

    <section class="section">
        <h2 class="section-title">Education</h2>
        <div class="card">{edu}</div>
    </section>

    <section class="section">
        <h2 class="section-title">Certificates</h2>
        <div class="card"><div class="btn-grid">{certs}</div>
        <p class="cv-level">Certificates and diplomas are shown for verification only. Copying, redistribution and use by AI systems are not permitted. All rights reserved.</p></div>
    </section>

    <section class="section">
        <h2 class="section-title">Skills</h2>
        <div class="card">
            {skills}
            <h3 class="card-sub">Interests</h3>
            <p>Digital painting, game and addon development, streaming design, 3D and photography.</p>
        </div>
    </section>

    <section class="section">
        <h2 class="section-title">Selected projects</h2>
        {selected_projects_html()}
    </section>
    {EMAIL_SCRIPT}"""


# ------------------------------------------------------------ seviathstudio

def studio_body(site):
    s = site["seviathstudio"]
    features = [
        "Brush designer: edges, wet rim, variations, tip pad, brush cards, remix and surprise brushes",
        "Gradient and textured brushes with directional hair / fur strokes",
        "Layers with blend modes, selections and vector node editing",
        "Color wheel, color profiles and filters",
        "Sub view with references and navigator",
        "Session recorder that exports your painting process to MP4",
        "Tablet support (pressure pen)",
        "Free and open source",
    ]
    li = "\n                ".join(f"<li>{esc(f)}</li>" for f in features)
    return f"""<header class="hero">
        <h1 class="hero-name">Seviathstudio</h1>
        <p class="hero-tagline">A digital painting &amp; illustration app, made by Santa Madara Neilande</p>
    </header>

    <section class="section">
        <div class="card">
            <h2 class="section-title">About</h2>
            <p>Seviathstudio is a painting and illustration studio I build myself, made for artists who want deep control
            over their brushes. Design your own brushes, paint with layers, gradients and textures, and record your
            whole session as a video.</p>
            <h3 class="card-sub">Features</h3>
            <ul class="feature-list">
                {li}
            </ul>
            <h3 class="card-sub">Download</h3>
            <p>Current version: <strong>{esc(s["version"])}</strong></p>
            <div class="btn-grid">
                <a class="proj-btn download-btn" href="{esc(s["download_url"])}" rel="noopener">&#11015; {esc(s["download_label"])}</a>
                <a class="proj-btn" href="{esc(s["source_url"])}" target="_blank" rel="noopener">Source code on GitHub</a>
            </div>
        </div>
    </section>"""


# ------------------------------------------------------------ useful tools

def cf_buttons(e):
    """One-click install through the CurseForge app (curseforge://install) plus the CurseForge page as a fallback."""
    cf = e.get("curseforge")
    if not cf: return ""
    install = f'curseforge://install?addonId={cf["project_id"]}&fileId={cf["file_id"]}'
    return (f'<a class="proj-btn download-btn" href="{esc(install)}" rel="noopener">&#11015; Install {esc(e["name"])} with CurseForge</a>\n'
            f'                    <a class="proj-btn" href="{esc(cf["page"])}" target="_blank" rel="noopener">CurseForge page</a>')


def tools_body(site):
    t = site["usefultools"]

    def card(key, text):
        e = t[key]
        return (f'''<div class="tool-card">
                <h3 class="card-sub">{esc(e["name"])}</h3>
                <p>{text}</p>
                <p>Current version: <strong>{esc(e["version"])}</strong>{(" &middot; updated " + esc(e["updated"])) if e.get("updated") else ""}</p>
                <div class="btn-grid">
{cf_buttons(e)}
                    <a class="proj-btn" href="{esc(e["download_url"])}" rel="noopener">&#11015; Download zip ({esc(e["name"])})</a>
                    <a class="proj-btn" href="{esc(e.get("releases_url", e["download_url"]))}" target="_blank" rel="noopener">What is new</a>
                    <a class="proj-btn" href="{esc(e["source_url"])}" target="_blank" rel="noopener">Source code on GitHub</a>
                </div>
            </div>''')

    retail = card("retail", "The retail edition for the current World of Warcraft (Midnight). One merged addon that "
                  "brings all the Useful Tools modules together in a single install.")
    forever = card("forever", "The edition for the WoW Forever client. Same tools, adapted to Forever, with quest "
                   "markers built from the Questie quest database.")
    return f"""<header class="hero">
        <h1 class="hero-name">SeviathsUsefultools</h1>
        <p class="hero-tagline">World of Warcraft addons made by Santa Madara Neilande</p>
    </header>

    <section class="section">
        <div class="card">
            <h2 class="section-title">About</h2>
            <p>SeviathsUsefultools is a collection of <strong>World of Warcraft addons</strong> that adds handy tools
            to the game: a farming pack, a codex, dungeon &amp; raid helpers and guild tools. They are free,
            open source and available for two versions of the game. Pick the one that matches your client.</p>
            <p>To install, download the addon, unzip it and put <strong>all the folders</strong> of the zip (<code>SeviathsUsefulTools</code>
            and the <code>SeviathsUsefulTools_...</code> data folders) into your <code>Interface/AddOns</code> folder of the matching
            game version.</p>
            {retail}
            {forever}
        </div>
    </section>"""


# --------------------------------------------------------------------- page

NAV = [("index.html", "About"), ("cv.html", "CV"), ("art.html", "Art"), ("design.html", "Design"), ("programming.html", "Programming"), ("apps.html", "Apps"), ("videos.html", "Videos"), ("contacts.html", "Contacts"), ("shops.html", "Shops")]


def layout(site, *, filename, title, description, body, keywords, extra_ld=None, og_type="website", robots="index, follow, max-image-preview:large", og_image=None, base_tag=False):
    base = site["url"].rstrip("/")
    url = f"{base}/" if filename == "index.html" else f"{base}/{filename}"
    image = og_image or f"{base}/images/seviath-logo.png"
    nav = "".join(
        (f'<a href="{f}" target="_blank" rel="noopener">{esc(n)}</a>' if f.startswith("http")
         else f'<a href="{f}?v={BUILD}"' + (' aria-current="page"' if f == filename else "") + f'>{esc(n)}</a>')
        for f, n in NAV)
    person = {
        "@type": "Person",
        "@id": f"{base}/#person",
        "name": site["name"],
        "givenName": "Santa Madara",
        "familyName": "Neilande",
        "nationality": "Latvian",
        "url": f"{base}/",
        "alternateName": ["Seviath", "Santa Neilande", "Madara Neilande", "Santa Madara"],
        "description": "Santa Madara Neilande is a graphic designer, Twitch designer and illustrator from Latvia, also known as Seviath. She designs graphics for Twitch streamers and is not a streamer herself.",
        "mainEntityOfPage": {"@id": f"{base}/#website"},
        "jobTitle": "Digital Artist, Graphic Designer & Illustrator",
        "image": image,
        "logo": f"{base}/images/seviath-logo.png",
        "sameAs": [site["linkedin"], site["github"], "https://petalsofiron.github.io/Seviath/", "https://x.com/SMadNa5", "https://www.etsy.com/shop/Seviath", "https://petalsofiron.gumroad.com/", "https://petalsofiron.itch.io/seviathseo", "https://www.youtube.com/@PetalsOfIron"],
        "knowsAbout": ["Graphic design", "Twitch design", "Illustration", "DevOps", "Learning software development"],
    }
    graph = [person, {
        "@type": "WebSite", "@id": f"{base}/#website", "url": f"{base}/",
        "name": f'{site["name"]} (Seviath) - Portfolio', "alternateName": "Seviath", "image": f"{base}/images/seviath-logo.png", "inLanguage": "en",
        "copyrightNotice": site.get("copyright", "(c) Seviath. All rights reserved."), "license": site.get("license", LICENSE_URL),
        "publisher": {"@id": f"{base}/#person"}}]
    if filename not in ("index.html", "404.html"):
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": site["name"], "item": f"{base}/"},
            {"@type": "ListItem", "position": 2, "name": dict(NAV).get(filename, title if filename.startswith(("work/", "video/")) else filename), "item": url}]})
    if extra_ld:
        graph.extend(extra_ld if isinstance(extra_ld, list) else [extra_ld])
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=2)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
{'<base href="' + base + '/">' if base_tag else ""}
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="keywords" content="{esc(keywords)}">
<meta name="author" content="{esc(site["name"])}">
<meta name="copyright" content="{esc(site.get("copyright", "(c) Seviath. All rights reserved."))}">
<meta name="rights" content="{esc(site.get("copyright", "(c) Seviath. All rights reserved."))}">
<meta name="dcterms.rightsHolder" content="Seviath">
<meta name="dcterms.license" content="{esc(site.get("license", LICENSE_URL))}">
<link rel="license" href="license.html">
<meta name="robots" content="{robots}">
<meta name="theme-color" content="#12081a">
<meta name="google-site-verification" content="-VESzpDQaNiR5GDgM3UvPcG7iRlC5MFL0xVJqkBSi84">
<link rel="canonical" href="{esc(url)}">
<link rel="icon" href="{base}/favicon.ico" sizes="48x48">
<link rel="icon" type="image/png" sizes="48x48" href="{base}/favicon-48.png">
<link rel="icon" type="image/png" sizes="96x96" href="{base}/favicon-96.png">
<link rel="icon" type="image/png" sizes="192x192" href="{base}/favicon-192.png">
<link rel="apple-touch-icon" sizes="180x180" href="{base}/apple-touch-icon.png">
<meta name="msapplication-TileImage" content="{base}/favicon-192.png">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{esc(site["name"])}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:image" content="{esc(image)}">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{esc(image)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,wght@0,600;0,900;1,500&family=Playfair+Display:wght@600;800&family=Space+Grotesk:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="style.css?v={CSS_VERSION}">
<script type="application/ld+json">
{ld}
</script>
<script data-goatcounter="https://sevaith.goatcounter.com/count" async src="count.js"></script>
<script defer src="track.js"></script>
<script defer src="lang.js?v={LANG_VERSION}"></script>
</head>
<body>

    <nav class="nav" aria-label="Main">{nav}<span class="lang" role="group" aria-label="Language"><button type="button" data-lang="en" aria-pressed="true">EN</button><button type="button" data-lang="lv" aria-pressed="false">LV</button></span></nav>

    <main>
    {body}
    </main>

    <footer class="footer">&copy; Seviath &ndash; {esc(site["name"])}. All rights reserved. &middot; <a href="contacts.html?v={BUILD}">Contacts</a> &middot; <a href="license.html?v={BUILD}">License</a></footer>

</body>
</html>
"""


CSS = """
:root {
    --ink: #f3ecf9;
    --burgundy: #c9a6e8;
    --burgundy-dark: #e0c9f3;
    --gold: #cfc3dc;
    --cream: #f3ebe4;
    --blush: #12081a;
    --btn-bg: #2a1538;
    --btn-text: #f3ecf9;
    --panel: rgba(18, 8, 26, 0.82);
}

* { box-sizing: border-box; }

body {
    margin: 0;
    color: var(--ink);
    font-family: 'Space Grotesk', sans-serif;
    min-height: 100vh;
    background-color: var(--blush);
    position: relative;
}

/* The banner covers the whole page and stays put while content scrolls over it. */
body::before {
    content: "";
    position: fixed;
    inset: 52px 0 0 0; /* starts right under the slim bar so the logo is not cut */
    background-image:
        linear-gradient(to bottom, rgba(18, 8, 26, 0.1) 0%, rgba(18, 8, 26, 0.3) 100%),
        url('images/seviath-banner.jpg');
    background-size: 100% 100%, cover;
    background-position: center, center;
    background-repeat: no-repeat;
    background-color: #12081a;
    z-index: -1;
}

a { color: var(--burgundy); }

/* slim top bar with the navigation inside */
.nav {
    position: sticky;
    top: 0;
    z-index: 10;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: center;
    gap: 8px;
    padding: 10px 6vw;
    background: var(--panel);
    border-bottom: 2px solid var(--burgundy);
    backdrop-filter: blur(6px);
    -webkit-backdrop-filter: blur(6px);
}
.nav a {
    color: var(--burgundy-dark);
    text-decoration: none;
    font-weight: 600;
    padding: 6px 16px;
    border-radius: 999px;
    border: 1px solid var(--burgundy);
    transition: background 0.15s ease, color 0.15s ease;
}
.lang { display: inline-flex; margin-left: 28px; border: 1px solid var(--burgundy); border-radius: 999px; overflow: hidden; }
.lang button { background: transparent; color: var(--burgundy-dark); font: inherit; font-weight: 600; font-size: 0.9em; padding: 6px 12px; border: 0; cursor: pointer; }
.lang button[aria-pressed="true"] { background: var(--burgundy); color: #12081a; }
.lang button:hover { background: var(--burgundy); color: #12081a; }
.nav a:hover { background: var(--burgundy); color: #12081a; }
.nav a[aria-current="page"] { background: var(--burgundy); color: #12081a; }

/* Fraunces draws Latvian macrons on the wrong letters, so Latvian headings use Playfair Display */
html[lang="lv"] .hero-name, html[lang="lv"] .hero-tagline, html[lang="lv"] .section-title, html[lang="lv"] .card-sub,
html[lang="lv"] .c-title, html[lang="lv"] .gallery-title, html[lang="lv"] .cv-title, html[lang="lv"] h1, html[lang="lv"] h2, html[lang="lv"] h3 {
    font-family: 'Playfair Display', 'Fraunces', serif;
}

/* content blocks float over the banner as cream panels */
.hero, .section {
    max-width: 1100px;
    margin: 28px auto 0;
    padding: 32px;
    border-radius: 16px;
    background: var(--panel);
    border: 1px solid rgba(201, 166, 232, 0.4);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
}

.hero { text-align: center; }
/* leave the banner's logo visible above the first panel on big screens */
main > .hero:first-child { margin-top: 14vh; }

.hero-name {
    font-family: 'Fraunces', serif;
    font-weight: 900;
    font-size: clamp(40px, 7vw, 88px);
    margin: 0;
    letter-spacing: -0.01em;
    color: var(--burgundy);
}

.hero-tagline {
    font-family: 'Fraunces', serif;
    font-style: italic;
    font-weight: 500;
    font-size: clamp(18px, 2.4vw, 26px);
    margin: 14px auto 0;
    max-width: 40ch;
    color: var(--ink);
}

.section-title {
    font-family: 'Fraunces', serif;
    font-weight: 600;
    font-size: clamp(24px, 3vw, 34px);
    margin: 0 0 24px;
    color: var(--burgundy-dark);
}

.btn-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
    gap: 16px;
}
.btn-grid + .btn-grid { margin-top: 16px; }

.work-img { display: block; max-width: 100%; max-height: calc(100vh - 150px); width: auto; height: auto; object-fit: contain; margin: 0 auto 18px; border-radius: 10px; }
.proj-btn {
    background: var(--btn-bg);
    color: var(--btn-text);
    font-family: 'Space Grotesk', sans-serif;
    font-weight: 600;
    font-size: 15px;
    text-align: center;
    text-decoration: none;
    padding: 22px 18px;
    border-radius: 10px;
    border: 1px solid var(--burgundy);
    transition: transform 0.15s ease, box-shadow 0.15s ease, background 0.15s ease;
    box-shadow: 0 2px 0 rgba(0, 0, 0, 0.5);
    overflow-wrap: anywhere;
}

.proj-btn:hover {
    background: var(--burgundy);
    color: #12081a;
    transform: translateY(-3px);
    box-shadow: 0 6px 14px rgba(0, 0, 0, 0.5);
}

.download-btn { font-size: 18px; }
button.proj-btn { cursor: pointer; font-family: inherit; }
.notice { border: 1px solid var(--burgundy); border-radius: 10px; padding: 14px 18px; margin: 0 0 24px; background: rgba(201, 166, 232, 0.08); }
.c-section { border: 1px solid rgba(201, 166, 232, 0.4); border-radius: 12px; padding: 14px 18px; margin: 0 0 14px; }
.c-title { font-family: 'Fraunces', serif; font-size: 20px; margin: 0 0 4px; color: var(--burgundy-dark); }
.c-intro { margin: 0 0 12px; opacity: .8; }
.c-options { margin-top: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 8px 18px; margin-top: 14px; }
.opt { display: flex; gap: 10px; align-items: flex-start; cursor: pointer; }
.opt input { margin-top: 4px; accent-color: var(--burgundy); }
.f-row { margin: 0 0 16px; display: flex; flex-direction: column; gap: 6px; }
.f-row label { font-weight: 600; }
.f-row input, .f-row textarea, .f-row select { background: rgba(0, 0, 0, 0.45); color: var(--ink); border: 1px solid rgba(201, 166, 232, 0.4); border-radius: 8px; padding: 10px 12px; font: inherit; }
.f-row input:focus, .f-row textarea:focus, .f-row select:focus { outline: 2px solid var(--burgundy); }
.form-error { color: #ff8a8a; margin: 4px 0 12px; }
.form-ok { color: var(--burgundy-dark); font-weight: 600; margin: 12px 0 0; }
.hp { position: absolute; left: -9999px; width: 1px; height: 1px; overflow: hidden; }
.agree { margin: 6px 0 4px; }
.h-captcha { margin: 14px 0; }
.cv-email { background: none; border: 1px solid var(--burgundy); color: var(--burgundy); border-radius: 8px; padding: 6px 14px; font: inherit; font-weight: 600; cursor: pointer; }
.cv-email:hover { background: var(--burgundy); color: #12081a; }

/* a card lives inside a section panel, so it adds no second box */
.about-logo { float: right; width: 180px; height: 180px; margin: 0 0 12px 18px; border-radius: 18px; }
@media (max-width: 560px) { .about-logo { width: 120px; height: 120px; margin-left: 12px; } }
.card {
    max-width: 760px;
    margin: 0 auto;
    line-height: 1.6;
}
.card .section-title { margin-bottom: 12px; }
.card-sub {
    font-family: 'Fraunces', serif;
    font-size: 20px;
    margin: 28px 0 12px;
    color: var(--burgundy-dark);
}
.tag-list {
    list-style: none;
    padding: 0;
    margin: 0;
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}
.tag-list li {
    padding: 6px 14px;
    border-radius: 999px;
    background: rgba(201, 166, 232, 0.12);
    border: 1px solid rgba(201, 166, 232, 0.4);
    color: var(--burgundy-dark);
}
code { background: rgba(201, 166, 232, 0.12); padding: 1px 6px; border-radius: 4px; }
.tool-card { margin-top: 8px; }
.gallery-title { font-family: 'Fraunces', serif; font-size: 22px; margin: 32px 0 14px; color: var(--burgundy-dark); }
.gallery-sub { font-family: 'Space Grotesk', sans-serif; font-size: 13px; letter-spacing: .08em; text-transform: uppercase; margin: 18px 0 8px; color: var(--burgundy); opacity: .8; }
.section-intro { margin: -12px 0 20px; line-height: 1.5; }
.feature-list { padding-left: 20px; margin: 0; }
.feature-list li { margin-bottom: 6px; }
.cv-item { padding: 0 0 18px; margin: 0 0 18px; border-bottom: 1px solid rgba(201, 166, 232, 0.2); }
.cv-item:last-child { border-bottom: 0; margin-bottom: 0; padding-bottom: 0; }
.cv-meta { font-size: 13px; letter-spacing: .04em; text-transform: uppercase; color: var(--burgundy); margin: 0 0 4px; }
.cv-title { font-family: 'Fraunces', serif; font-size: 19px; margin: 0 0 2px; color: var(--burgundy-dark); }
.cv-org { font-weight: 600; margin: 0 0 8px; opacity: .8; }
.cv-skills-h { font-weight: 700; margin: 4px 0 6px; }
.cv-skills { columns: 2 280px; column-gap: 28px; margin: 0 0 8px; padding-left: 20px; }
.cv-skills li { margin-bottom: 4px; break-inside: avoid; }
.cv-level { font-style: italic; opacity: .75; margin: 6px 0 0; }
.cv-open { display: inline-block; margin-top: 8px; font-weight: 600; }
.cv-facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin-top: 16px; }
.cv-facts span { display: block; font-size: 12px; letter-spacing: .08em; text-transform: uppercase; color: var(--burgundy); }

.video-frame { position: relative; width: 100%; aspect-ratio: 16 / 9; margin: 12px 0; }
.video-frame iframe { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; border-radius: 12px; }
.listing-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 16px; margin: 18px 0 8px; }
.listing { display: flex; flex-direction: column; gap: 6px; padding: 12px; border: 1px solid rgba(201, 166, 232, 0.35); border-radius: 12px; background: rgba(18, 8, 26, 0.55); }
.listing-img { display: block; aspect-ratio: 4 / 3; overflow: hidden; border-radius: 8px; background: #12081a; }
.listing-img img { width: 100%; height: 100%; object-fit: contain; display: block; }
.listing-title { margin: 6px 0 0; font-size: 1rem; }
.listing-desc, .listing-license { margin: 0; font-size: 0.85rem; opacity: .85; }
.listing-license { opacity: .65; font-size: 0.78rem; }
.listing-price { margin: 4px 0; font-weight: 700; color: #c9a6e8; }
.listing-btn { margin-top: auto; text-align: center; }
.card-by { margin: 0 0 12px; font-size: 0.9rem; opacity: .75; letter-spacing: .02em; }
.footer {
    max-width: 1100px;
    margin: 28px auto 28px;
    padding: 14px;
    border-radius: 12px;
    background: var(--panel);
    text-align: center;
    color: var(--ink);
    font-size: 14px;
}

.empty-note {
    opacity: 0.7;
    font-size: 14px;
    font-style: italic;
}

@media (max-width: 760px) {
    body::before { inset: 0; }
    main > .hero:first-child { margin-top: 16px; }
    .hero, .section { margin: 16px 12px 0; padding: 22px; }
    .footer { margin: 16px 12px 16px; }
}
"""

LANG_FILE = ROOT / "data" / "lang_lv.json"
LANG_JS = r"""(function(){
var D=__DICT__;
var VAT=/^(.*?) incl\. VAT$/;
var store=new WeakMap(), attrStore=new WeakMap();
var LC={}; Object.keys(D).forEach(function(k){ if(k.length<60) LC[k.toLowerCase()]=D[k]; });
var ATTRS=["placeholder","title","aria-label"];
function norm(t){return t.replace(/\s+/g," ").trim();}
function tr(t){
  var k=norm(t); if(!k) return null;
  if(Object.prototype.hasOwnProperty.call(D,k)) return D[k];
  var m=VAT.exec(k); if(m) return m[1]+" ar PVN";
  var pm=/^(.*?)\s*\((completed (\d\d\/\d\d\/\d{4})|in progress|Nov 2026)\)$/.exec(k);
  if(pm){ var base=LC[pm[1].toLowerCase()]; if(base!==undefined){ var st=pm[2]==="in progress"?"procesā":pm[2]==="Nov 2026"?"2026. gada novembris":"pabeigts "+pm[3]; return base+" ("+st+")"; } }
  if(/^\d\d\/\d\d\/\d{4}/.test(k) && /(present|Latvia|Remote)/.test(k)){
    return k.replace(/present/,"pašlaik").replace(/Remote, Latvia/,"attālināti, Latvija").replace(/Latvia/,"Latvija");
  }
  if(k.indexOf(", ")>0){
    var parts=[],depth=0,cur="";
    for(var i=0;i<k.length;i++){var c=k[i];
      if(c==="(")depth++; if(c===")")depth--;
      if(c===","&&depth===0&&k[i+1]===" "){parts.push(cur);cur="";i++;} else cur+=c;}
    parts.push(cur);
    var hit=false, out=parts.map(function(p){
      var dot=/\.$/.test(p)?".":""; var pp=dot?p.slice(0,-1):p;
      if(pp.toLowerCase()==="illustrator") return p;
      var r=LC[pp.toLowerCase()];
      if(r===undefined) return p;
      hit=true; p=pp;
      return (p.charAt(0)===p.charAt(0).toLowerCase()&&p.charAt(0)!==p.charAt(0).toUpperCase())? (r.charAt(0).toLowerCase()+r.slice(1)+dot) : r+dot;
    });
    if(hit) return out.join(", ");
  }
  return null;
}
function doNode(n,lv){
  if(!lv){ if(store.has(n)){ n.data=store.get(n); store.delete(n);} return; }
  if(store.has(n)) return;
  var r=tr(n.data); if(r===null) return;
  var lead=n.data.match(/^\s*/)[0], trail=n.data.match(/\s*$/)[0];
  if(/^[,.;:!?]/.test(r)) lead=""; store.set(n,n.data); n.data=lead+r+trail;
}
function doAttrs(el,lv){
  ATTRS.forEach(function(a){
    if(!el.hasAttribute||!el.hasAttribute(a)) return;
    var m=attrStore.get(el)||{}; 
    if(!lv){ if(m[a]!==undefined){ el.setAttribute(a,m[a]); delete m[a]; } return; }
    if(m[a]!==undefined) return;
    var r=tr(el.getAttribute(a)); if(r===null) return;
    m[a]=el.getAttribute(a); attrStore.set(el,m); el.setAttribute(a,r);
  });
}
function walk(root,lv){
  var w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,{acceptNode:function(n){
    var p=n.parentNode&&n.parentNode.nodeName; return (p==="SCRIPT"||p==="STYLE"||p==="NOSCRIPT")?NodeFilter.FILTER_REJECT:NodeFilter.FILTER_ACCEPT;}});
  var list=[],n; while((n=w.nextNode())) list.push(n);
  list.forEach(function(t){doNode(t,lv);});
  if(root.querySelectorAll){ root.querySelectorAll("[placeholder],[title],[aria-label]").forEach(function(e){doAttrs(e,lv);}); }
}
var cur="en", busy=false;
function setLang(l,save){
  cur=l; busy=true;
  document.documentElement.lang=l;
  walk(document.body,l==="lv");
  var tb=document.querySelectorAll(".lang button");
  tb.forEach(function(b){b.setAttribute("aria-pressed",b.getAttribute("data-lang")===l?"true":"false");});
  busy=false;
  if(save){ try{localStorage.setItem("lang",l);}catch(e){} }
}
function init(){
  var l="en";
  try{ var q=new URLSearchParams(location.search).get("lang"); if(q==="lv"||q==="en"){l=q;localStorage.setItem("lang",q);} else { var s=localStorage.getItem("lang"); if(s==="lv"||s==="en") l=s; else if((navigator.language||"").toLowerCase().indexOf("lv")===0) l="lv"; } }catch(e){}
  document.querySelectorAll(".lang button").forEach(function(b){ b.addEventListener("click",function(){ setLang(b.getAttribute("data-lang"),true); }); });
  if(l==="lv") setLang("lv",false);
  new MutationObserver(function(ms){
    if(busy||cur!=="lv") return; busy=true;
    ms.forEach(function(m){ m.addedNodes.forEach(function(n){ if(n.nodeType===3) doNode(n,true); else if(n.nodeType===1) walk(n,true); }); });
    busy=false;
  }).observe(document.body,{childList:true,subtree:true});
}
if(document.readyState==="loading") document.addEventListener("DOMContentLoaded",init); else init();
})();
"""
OVERRIDES_FILE = ROOT / "data" / "text_overrides.json"


def load_overrides():
    """English text edits made in the local editor: {original text: new text}, applied to the visible page text."""
    if not OVERRIDES_FILE.exists():
        return {}
    d = json.loads(OVERRIDES_FILE.read_text(encoding="utf-8"))
    return {k: v for k, v in d.items() if isinstance(k, str) and isinstance(v, str) and k.strip() and k != v}


def _norm(t):
    return re.sub(r"\s+", " ", t).strip()


def apply_overrides(page_html, overrides):
    """Replace visible text (not tags, scripts, styles or <head>) with the edited English text."""
    if not overrides:
        return page_html
    items = sorted(((_norm(k), v) for k, v in overrides.items()), key=lambda kv: -len(kv[0]))
    body_at = page_html.find("<body")
    if body_at < 0:
        return page_html
    exact = {_norm(k): v for k, v in overrides.items()}

    def head_attr(m):  # page title and meta descriptions: replaced only when the whole text matches
        new = exact.get(_norm(html.unescape(m.group(2))))
        return m.group(1) + html.escape(new, quote=True) + m.group(3) if new else m.group(0)

    head = page_html[:body_at]
    head = re.sub(r'(<meta (?:name|property)="(?:description|og:description|twitter:description|og:title|twitter:title)" content=")([^"]*)(")', head_attr, head)
    head = re.sub(r"(<title>)([^<]*)(</title>)", head_attr, head)
    page_html = head + page_html[body_at:]
    body_at = len(head)
    parts = re.split(r"(<[^>]+>)", page_html[body_at:])
    skip = 0
    for i, part in enumerate(parts):
        if part.startswith("<"):
            m = re.match(r"</?\s*(script|style)", part, re.I)
            if m:
                skip += -1 if part.startswith("</") else 1
            continue
        if skip or not part.strip():
            continue
        text = html.unescape(part)
        new = text
        for old, rep_text in items:
            if _norm(new) == old:
                lead = new[:len(new) - len(new.lstrip())]
                trail = new[len(new.rstrip()):]
                new = lead + rep_text + trail
                continue
            pat = (r"(?<!\w)" if old[0].isalnum() else "") + re.escape(old) + (r"(?!\w)" if old[-1].isalnum() else "")
            new = re.sub(pat, lambda _m, r=rep_text: r, new)
        if new != text:
            parts[i] = html.escape(new, quote=False)
    return page_html[:body_at] + "".join(parts)


def build_lang_js():
    d = json.loads(LANG_FILE.read_text(encoding="utf-8")) if LANG_FILE.exists() else {}
    for old, new in load_overrides().items():  # an edited English text keeps the Latvian translation of the original
        if old in d and new not in d:
            d[new] = d[old]
    # lang.js looks texts up with collapsed whitespace, so keys with double spaces would never match
    d = {re.sub(r"\s+", " ", k).strip(): v for k, v in d.items()}
    return LANG_JS.replace("__DICT__", json.dumps(d, ensure_ascii=False))
LANG_VERSION = hashlib.md5((build_lang_js() if LANG_FILE.exists() else "").encode("utf-8")).hexdigest()[:8]

CSS_VERSION = hashlib.md5(CSS.encode("utf-8")).hexdigest()[:8]
# Changes whenever the generator or data change. Page links carry it so a browser that cached an
# older copy of a page (GitHub Pages allows 10 minutes) fetches the fresh one after a deploy.
BUILD = hashlib.md5(b"".join(p.read_bytes() for p in (Path(__file__), SITE_FILE, *[f for _, f in WORK_FILES]))).hexdigest()[:8]


OVERRIDES = load_overrides()


def main():
    site = load(SITE_FILE)
    site["email"] = base64.b64decode(site.pop("email_b64")).decode("utf-8")[::-1]
    if site.get("form_key") and ("commissions.html", "Commissions") not in NAV:
        NAV.append(("commissions.html", "Commissions"))
    projects = load_works()
    name = site["name"]
    base = site["url"].rstrip("/")
    s = site["seviathstudio"]

    port_body, port_lds = portfolio_body(site, projects)
    design_body, design_lds = section_page(site, projects, "design")
    prog_body, prog_lds = section_page(site, projects, "programming")
    art_body, art_lds = section_page(site, projects, "illustration")
    pages = {
        "index.html": layout(
            site, filename="index.html",
            title=f"Seviath is {name} - Graphic Designer, Twitch Designer & Illustrator",
            description=(f"Seviath is {name}, a graphic designer, Twitch designer and illustrator from Latvia. Official portfolio: graphic design, Twitch design (logos, banners, overlays), "
                         "character illustration and software projects. Designs graphics for Twitch streamers, is not a streamer herself. Also learning DevOps."),
            keywords=(f"{name}, {name} portfolio, {name} designer, {name} illustrator, Seviath, Santa Neilande, Madara Neilande, portfolio, graphic designer, twitch design, "
                      "twitch logo, twitch banner, twitch overlay, stream design, illustrator, character design, "
                      "fantasy illustration, Unity, brochure design, poster design, logo design, "
                      "DevOps, Latvia"),
            body=port_body,
            extra_ld=[{"@type": "CollectionPage", "name": f"{name} - Portfolio", "url": f"{base}/",
                       "about": {"@id": f"{base}/#person"},
                       "primaryImageOfPage": {"@type": "ImageObject", "contentUrl": f"{base}/images/seviath-logo.png",
                                              "url": f"{base}/images/seviath-logo.png", "name": "Seviath logo"}}] + port_lds),
        "design.html": layout(
            site, filename="design.html",
            title=f"Design - {name} (Seviath) | Logos, banners, Twitch design, brand kits",
            description=f"Graphic design and Twitch design by {name} (Seviath): logos, banners, panels, stream screens, brochures, business cards, posters and brand kits.",
            keywords=f"{name}, Seviath, graphic design, twitch design, logo design, banner design, twitch panels, brand kit, brochure design, poster design",
            body=design_body,
            extra_ld=[{"@type": "CollectionPage", "name": f"Design - {name}", "url": f"{base}/design.html",
                       "about": {"@id": f"{base}/#person"}}] + design_lds),
        "programming.html": layout(
            site, filename="programming.html",
            title=f"Programming - {name} (Seviath) | Apps, addons and DevOps projects",
            description=f"Software and DevOps projects by {name} (Seviath): World of Warcraft addons, a digital painting app, provisioning scripts and CI demos on GitHub.",
            keywords=f"{name}, Seviath, programming, DevOps, WoW addon, Python, GitHub, Jenkins",
            body=prog_body,
            extra_ld=[{"@type": "CollectionPage", "name": f"Programming - {name}", "url": f"{base}/programming.html",
                       "about": {"@id": f"{base}/#person"}}] + prog_lds),
        "art.html": layout(
            site, filename="art.html",
            title=f"Art - {name} (Seviath) | Illustration and character design",
            description=f"Digital illustration and character design by {name} (Seviath): elves, pirates, warriors and fantasy portraits.",
            keywords=f"{name}, Seviath, illustration, character design, fantasy art, digital painting, elf, pirate",
            body=art_body,
            extra_ld=[{"@type": "CollectionPage", "name": f"Art - {name}", "url": f"{base}/art.html",
                       "about": {"@id": f"{base}/#person"}}] + art_lds),
        "contacts.html": layout(
            site, filename="contacts.html", robots="noindex, nofollow",
            title=f"Contacts - {name} (Seviath) | Designer & Illustrator",
            description=(f"Contact {name} (Seviath) - graphic designer, Twitch designer and illustrator. "
                         "Get in touch through LinkedIn or X."),
            keywords=f"{name}, contact, hire designer, twitch designer, illustrator, LinkedIn, email",
            body=contacts_body(site),
            extra_ld={"@type": "ContactPage", "name": f"Contacts - {name}", "url": f"{base}/contacts.html",
                      "about": {"@id": f"{base}/#person"}}),
        "license.html": layout(
            site, filename="license.html",
            title=f"License - {name} (Seviath)",
            description="Seviath license for all products: use for streaming, business and client work, no reselling or redistribution.",
            keywords="Seviath license, usage rights, commercial use, streaming",
            body=license_body(site)),
        "videos.html": layout(
            site, filename="videos.html",
            title=f"Videos - {name} (Seviath) | Animation, 3D and game projects",
            description="Videos by Seviath: animation, 3D Unity projects, environments and game scenes.",
            keywords="Seviath videos, 3D Unity, game environment, 3D dragon, glass city",
            body=videos_body(site, [p for p in projects if p.get("type") == "video"]),
            extra_ld={"@type": "CollectionPage", "name": f"Videos - {name} (Seviath)", "url": f"{base}/videos.html",
                      "about": {"@id": f"{base}/#person"},
                      "hasPart": [video_thing(site, v) for v in projects if v.get("type") == "video"]}),
        "shops.html": layout(
            site, filename="shops.html",
            title=f"Shops - {name} (Seviath) | Gumroad and Etsy",
            description=(f"Seviath shops by {name}: exclusive dark fantasy art, logos, banners, wallpapers and brand kits on Gumroad and Etsy. "
                         "Digital downloads, each sold once."),
            keywords=f"Seviath, Seviath shop, Seviath Gumroad, Seviath Etsy, PetalsOfIron, {name}, dark fantasy art, exclusive banners, logos, digital download",
            body=shops_body(site),
            extra_ld={"@type": "CollectionPage", "name": f"Shops - {name} (Seviath)", "url": f"{base}/shops.html",
                      "about": {"@id": f"{base}/#person"},
                      "mainEntity": {"@type": "ItemList", "itemListElement": [
                          {"@type": "ListItem", "position": 1, "name": "Seviath on Gumroad", "description": "Exclusive logo packs, banners and wallpapers, Twitch panels, overlays and stream screens, VRoid Studio assets and models, and Clip Studio Paint gouache brushes.", "url": "https://petalsofiron.gumroad.com/"},
                          {"@type": "ListItem", "position": 2, "name": "Seviath on Etsy", "description": "Hand-drawn fantasy illustrations, exclusive gothic logos and emblems, floral channel banners, stream offline screens and Clip Studio Paint brushes.", "url": "https://www.etsy.com/shop/Seviath"}]}}),
        "apps.html": layout(
            site, filename="apps.html",
            title=f"Apps by {name} (Seviath) - Seviathstudio, SeviathVRM, SeviathSEO, Gifloop, SeviathsUsefultools",
            description=(f"Free apps by {name} (Seviath): the Seviathstudio digital painting app, the SeviathVRM VRM character maker, the SeviathSEO website checker, the Gifloop GIF loop maker and the "
                         "SeviathsUsefultools World of Warcraft addons."),
            keywords=f"Seviath apps, Seviathstudio, SeviathVRM, SeviathSEO, Gifloop, SeviathsUsefultools, {name}, free apps, GIF loop maker, itch.io",
            body=apps_body(site),
            extra_ld={"@type": "CollectionPage", "name": f"Apps by {name} (Seviath)", "url": f"{base}/apps.html",
                      "about": {"@id": f"{base}/#person"},
                      "mainEntity": {"@type": "ItemList", "itemListElement": [
                          {"@type": "ListItem", "position": 1, "name": "Seviathstudio", "url": f"{base}/seviathstudio.html"},
                          {"@type": "ListItem", "position": 2, "name": "SeviathVRM", "url": "https://github.com/PetalsOfIron/SeviathVRM"},
                          {"@type": "ListItem", "position": 3, "name": "SeviathSEO", "url": ITCH_SEO_URL},
                          {"@type": "ListItem", "position": 4, "name": "Gifloop", "url": ITCH_GIFLOOP_URL},
                          {"@type": "ListItem", "position": 5, "name": "SeviathsUsefultools", "url": f"{base}/usefultools.html"}]}}),
        **commission_pages(site, name, base),
        "cv.html": layout(
            site, filename="cv.html",
            title=f"CV - {name} (Seviath) | Digital Artist & Designer",
            description=(f"Curriculum vitae of {name}: work experience, education, skills and certificates "
                         "of a digital artist and designer from Latvia."),
            keywords=f"{name}, CV, resume, digital artist, designer, work experience, education, certificates, Latvia",
            body=cv_body(site),
            extra_ld={"@type": "ProfilePage", "name": f"CV - {name}", "url": f"{base}/cv.html",
                      "about": {"@id": f"{base}/#person"}}),
        "usefultools.html": layout(
            site, filename="usefultools.html",
            title=f"SeviathsUsefultools - WoW addons for Retail & WoW Forever by {name} (Seviath)",
            description=(f"SeviathsUsefultools by {name} (Seviath): free World of Warcraft addons with farming, codex, dungeon & raid "
                         "and guild tools. Download the Retail (Midnight) or WoW Forever edition."),
            keywords=(f"SeviathsUsefultools, Seviaths Useful Tools, WoW addon, World of Warcraft addon, WoW Forever, "
                      f"retail addon, Midnight, {name}, download"),
            body=tools_body(site),
            extra_ld=[{"@type": "SoftwareApplication", "name": f'SeviathsUsefultools - {k["name"]}',
                       "alternateName": "Seviaths Useful Tools", "applicationCategory": "GameApplication",
                       "operatingSystem": "Windows, macOS", "url": f"{base}/usefultools.html",
                       "downloadUrl": k["download_url"], "softwareVersion": k["version"],
                       "codeRepository": k["source_url"], "license": "https://www.gnu.org/licenses/gpl-3.0.html",
                       "author": {"@id": f"{base}/#person"},
                       "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}}
                      for k in (site["usefultools"]["retail"], site["usefultools"]["forever"])]),
        "seviathstudio.html": layout(
            site, filename="seviathstudio.html",
            title=f"Seviathstudio - free digital painting app by {name} (Seviath)",
            description=(f"Seviathstudio by {name} (Seviath) is a free, open source digital painting and illustration app with a brush "
                         "designer, layers, gradient brushes, filters and a session recorder. Download it here."),
            keywords=(f"Seviathstudio, {name}, digital painting app, illustration software, brush designer, "
                      "free painting software, open source, download"),
            body=studio_body(site),
            extra_ld={"@type": "SoftwareApplication", "name": "Seviathstudio",
                      "alternateName": "Seviath Studio", "codeRepository": s["source_url"],
                      "license": "https://www.gnu.org/licenses/gpl-3.0.html",
                      "applicationCategory": "MultimediaApplication", "operatingSystem": "Windows",
                      "url": f"{base}/seviathstudio.html", "downloadUrl": s["download_url"],
                      "author": {"@id": f"{base}/#person"},
                      "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}}),
        # friendly page for old or mistyped links (GitHub Pages shows 404.html for missing files)
        "404.html": layout(
            site, filename="404.html", title=f"Page not found - {name}",
            description="This page or file has moved. Go back to the portfolio.", keywords=name,
            body='''<header class="hero">
        <h1 class="hero-name">404</h1>
        <p class="hero-tagline">That file has moved or no longer exists.</p>
    </header>
    <section class="section">
        <div class="card">
            <p>If you followed an old link or an old copy of this page is still saved in your browser, press
            <strong>Ctrl + F5</strong> to reload it, or go back to the portfolio and open the file again.</p>
            <div class="btn-grid"><a class="proj-btn" href="index.html">Back to the portfolio</a></div>
        </div>
    </section>'''),
        # old URL kept alive, points search engines to the new home
        "portfolio.html": f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>Portfolio - {esc(name)}</title>
<link rel="canonical" href="{esc(base)}/"><meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url=index.html"></head>
<body><a href="index.html">Portfolio</a></body></html>
""",
    }
    vids = [v for v in projects if v.get("type") == "video"]
    (ROOT / "video").mkdir(exist_ok=True)
    for old_page in (ROOT / "video").glob("*.html"):
        old_page.unlink()
    for v in vids:
        vp = video_thing(site, v)
        vp["url"] = f'{base}/video/{video_slug(v)}.html'
        pages[f'video/{video_slug(v)}.html'] = layout(
            site, filename=f'video/{video_slug(v)}.html', base_tag=True,
            og_image=f'https://i.ytimg.com/vi/{yt_id(v["href"])}/hqdefault.jpg',
            title=f'{v["title"]} - {name} (Seviath) | Video',
            description=v.get("description") or f'{v["title"]} - a video by {name} (Seviath).',
            keywords=f'{v["title"]}, Seviath, video, {name}',
            body=video_page_body(site, v), og_type="video.other", extra_ld=vp)
    vids = [v for v in projects if v.get("type") == "video"]
    (ROOT / "video").mkdir(exist_ok=True)
    for old_page in (ROOT / "video").glob("*.html"):
        old_page.unlink()
    for v in vids:
        vp = video_thing(site, v)
        vp["url"] = f'{base}/video/{video_slug(v)}.html'
        pages[f'video/{video_slug(v)}.html'] = layout(
            site, filename=f'video/{video_slug(v)}.html', base_tag=True,
            og_image=f'https://i.ytimg.com/vi/{yt_id(v["href"])}/hqdefault.jpg',
            title=f'{v["title"]} - {name} (Seviath) | Video',
            description=v.get("description") or f'{v["title"]} - a video by {name} (Seviath).',
            keywords=f'{v["title"]}, Seviath, video, {name}',
            body=video_page_body(site, v), og_type="video.other", extra_ld=vp)
    (ROOT / "work").mkdir(exist_ok=True)
    for old_page in (ROOT / "work").glob("*.html"):
        old_page.unlink()
    for href, w in WORK_PAGES.items():
        pages[f'work/{w["slug"]}.html'] = layout(
            site, filename=f'work/{w["slug"]}.html', base_tag=True,
            og_image=abs_url(site, (lambda pv: pv if (ROOT / pv).exists() else href)("images/previews/" + Path(href).stem + ".png") if href.lower().endswith(".gif") else href),   # a GIF is too big and still for link cards: use its still preview picture
            title=f'{w["title"]} - {name} (Seviath)',
            description=(w["description"] + " Showcase preview, all rights reserved.") if w.get("description") else f'{w["title"]} by {name} (Seviath), from the {w["back_label"]} section of the portfolio. Showcase preview, all rights reserved.',
            keywords=f'{w["title"]}, Seviath, {w["back_label"].lower()}, {name}',
            body=work_page_body(site, href, w),
            extra_ld={"@type": "ImageObject", "name": w["title"], "contentUrl": abs_url(site, href),
                      "creator": {"@id": f"{base}/#person"}, "creditText": "Seviath",
                      "copyrightNotice": site.get("copyright", "(c) Seviath. All rights reserved."),
                      "license": site.get("license", LICENSE_URL)})
    for fname, content in pages.items():
        (ROOT / fname).write_text(apply_overrides(content, OVERRIDES) if fname.endswith(".html") else content, encoding="utf-8")
        if not fname.startswith(("work/", "video/")):
            print(f"Generated: {fname}")
    print(f"Generated: {len(WORK_PAGES)} work pages")

    urls = [f"{base}/", f"{base}/design.html", f"{base}/programming.html", f"{base}/art.html", f"{base}/cv.html", f"{base}/shops.html", f"{base}/apps.html", f"{base}/license.html", f"{base}/videos.html", f"{base}/seviathstudio.html", f"{base}/usefultools.html"]
    # image entries help Google Images find the illustrations and designs
    img_xml = "".join(
        f"    <image:image><image:loc>{esc(abs_url(site, p['href']))}</image:loc>"
        f"<image:title>{esc(p['title'])}</image:title></image:image>\n"
        for p in [q for q in projects if not q.get("href", "").startswith("http")]
        + [{"title": a["label"] + " - Twitch design", "href": a["href"]} for a in twitch_assets()]
        + [{"title": a["label"], "href": a["href"]} for a in design_assets() if a["href"].lower().endswith((".png", ".jpg", ".jpeg", ".webp"))])
    urls += [f'{base}/work/{w["slug"]}.html' for w in WORK_PAGES.values()]
    urls += [f'{base}/video/{video_slug(v)}.html' for v in vids]
    urls += [f'{base}/video/{video_slug(v)}.html' for v in vids]
    entries = "".join(
        f"  <url>\n    <loc>{esc(u)}</loc>\n    <lastmod>{datetime.date.today().isoformat()}</lastmod>\n{img_xml if u == f'{base}/design.html' else ''}  </url>\n" for u in urls)
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
               'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n' + entries + "</urlset>\n")
    (ROOT / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    ai_bots = ["GPTBot", "ChatGPT-User", "OAI-SearchBot", "ClaudeBot", "Claude-Web", "anthropic-ai", "CCBot", "Google-Extended",
               "PerplexityBot", "Perplexity-User", "Bytespider", "Applebot-Extended", "Amazonbot", "cohere-ai", "Meta-ExternalAgent",
               "Meta-ExternalFetcher", "FacebookBot", "Diffbot", "ImagesiftBot", "Omgilibot", "YouBot", "DuckAssistBot", "MistralAI-User",
               "PetalBot", "Timpibot", "AI2Bot", "Ai2Bot-Dolma", "Webzio"]
    ai_rules = "".join(f"User-agent: {b}\nDisallow: /files/\n\n" for b in ai_bots)
    robots = (f"{ai_rules}User-agent: *\nAllow: /\nDisallow: /contacts.html\nDisallow: /commissions.html\nDisallow: /files/certificates/\n\n"
              f"Sitemap: {base}/sitemap.xml\n")
    (ROOT / "robots.txt").write_text(robots, encoding="utf-8")
    (ROOT / "style.css").write_text(CSS, encoding="utf-8")
    (ROOT / "lang.js").write_text(build_lang_js(), encoding="utf-8", newline="\n")
    print("Generated: sitemap.xml, robots.txt, style.css")

    # coverage check: every picture under images/ must be linked on some page
    from urllib.parse import unquote
    pages_text = unquote("".join((ROOT / f).read_text(encoding="utf-8") for f in pages))
    unlinked = [str(q.relative_to(ROOT)).replace("\\", "/") for q in (ROOT / "images").rglob("*")
                if q.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".webp")
                and str(q.relative_to(ROOT)).replace("\\", "/") not in pages_text and q.name != "seviath-banner.jpg"]
    if unlinked:
        print(f"WARNING: {len(unlinked)} images are not linked on any page, add them to a data/*.json file:")
        for q in unlinked[:20]:
            print("   ", q)


if __name__ == "__main__":
    main()
