#!/usr/bin/env python3
"""
Sync the Gumroad listings in data/shops.json with the live Gumroad shop.

  GUMROAD_TOKEN=... python tools/sync_gumroad.py     real run (token from the environment only)
  python tools/sync_gumroad.py --dry-run             test with mock products, writes nothing, needs no token

Rules
- Only the "gumroad" list is touched. The "etsy" list is never read or changed.
- Only published products. Products listed in data/shops_exclude.json, and VRoid products, are skipped.
- A listing that already exists (matched by its link) keeps your own title, description, license and image;
  only its price and link are refreshed from the live product.
- A new product is added with a short plain-text description, the default license line and no image
  (add a watermarked image yourself: images/shops/gumroad/<name>.jpg and put the path in "image").
- A listing whose product is no longer published or no longer exists is removed.
- If the API fails, returns no products, or would remove more than half of the listings, nothing is changed
  (use --force to override the last check).
- The token is read from the environment only and is never printed.
"""
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHOPS = ROOT / "data" / "shops.json"
EXCLUDE = ROOT / "data" / "shops_exclude.json"
API = "https://api.gumroad.com/v2/products"
DEFAULT_LICENSE = "Exclusive: sold once. Personal and commercial use, no resale or redistribution."
MAX_DESC = 140

MOCK = [
    {"name": "Mock Rose Banner", "published": True, "price": 500, "currency": "eur",
     "short_url": "https://petalsofiron.gumroad.com/l/mockrose",
     "description": "<p>A dark rose banner with a crescent moon. Includes PNG files.</p>"},
    {"name": "Mock VRoid Outfit", "published": True, "price": 300, "currency": "eur",
     "short_url": "https://petalsofiron.gumroad.com/l/mockvroid", "description": "<p>VRoid Studio outfit.</p>"},
    {"name": "Mock Draft Product", "published": False, "price": 100, "currency": "eur",
     "short_url": "https://petalsofiron.gumroad.com/l/mockdraft", "description": "<p>Not published.</p>"},
]


def slug(url):
    return url.rstrip("/").rsplit("/", 1)[-1].lower() if url else ""


def plain(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def short(text):
    text = plain(text)
    m = re.match(r"(.+?[.!?])(\s|$)", text)
    first = m.group(1) if m else text
    if len(first) > MAX_DESC:
        first = first[:MAX_DESC].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    return first


def price(p):
    cents = p.get("price")
    if isinstance(cents, (int, float)) and str(p.get("currency", "")).lower() == "eur":
        return f"€{cents / 100:.2f}"
    return p.get("formatted_price") or (f"{cents / 100:.2f} {str(p.get('currency', '')).upper()}".strip() if cents is not None else "")


def get_image(p, s, dry):
    """Download the product cover from Gumroad as a 600px jpg. Returns the repo path or ''."""
    u = p.get("preview_url") or p.get("thumbnail_url") or ""
    if not u or dry:
        return ""
    try:
        from PIL import Image
        import io
        raw = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "seviath-site-sync"}), timeout=30).read()
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        im.thumbnail((600, 600))
        rel = f"images/shops/gumroad/{s}.jpg"
        (ROOT / "images" / "shops" / "gumroad").mkdir(parents=True, exist_ok=True)
        im.save(ROOT / rel, quality=85)
        return rel
    except Exception as e:
        print(f"  (no image for {s}: {type(e).__name__})")
        return ""


LANG = ROOT / "data" / "lang_lv.json"
GLOSSARY = [("reklāmkarogus", "bannerus"), ("reklāmkarogu", "banneru"), ("reklāmkarogi", "banneri"), ("reklāmkarogs", "banneris"),
            ("reklāmkarog", "banner"), ("tapetes", "ekrāna banneri"), ("tapete", "ekrāna banneris")]


def translate_lv(text):
    """English -> Latvian with Google Translate (public text only). Returns '' on any failure."""
    url = "https://translate.googleapis.com/translate_a/single?" + urllib.parse.urlencode(
        {"client": "gtx", "sl": "en", "tl": "lv", "dt": "t", "q": text})
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.load(r)
        out = "".join(part[0] for part in data[0] if part and part[0]).strip()
    except Exception as e:
        print(f"  (translation failed: {type(e).__name__})")
        return ""
    for a, b in GLOSSARY:
        out = out.replace(a, b)
    return out


def add_translations(listings):
    """Add a Latvian translation to data/lang_lv.json for every description that has none. Never overwrites."""
    d = json.loads(LANG.read_text(encoding="utf-8")) if LANG.exists() else {}
    have = {" ".join(k.split()) for k in d}
    added = []
    for it in listings:
        t = " ".join((it.get("description") or "").split())
        if not t or t in have:
            continue
        lv = translate_lv(t)
        if lv:
            d[t] = lv
            have.add(t)
            added.append(t)
    if added:
        LANG.write_text(json.dumps(d, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")
        print(f"lang_lv.json: {len(added)} new Latvian descriptions")
    return added


def fetch_page(token, key):
    q = {"access_token": token}
    if key:
        q["page_key"] = key
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "seviath-site-sync"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Gumroad API error: HTTP {e.code}. Nothing changed.")  # no URL in the message: it holds the token
    except Exception as e:
        sys.exit(f"Gumroad API request failed ({type(e).__name__}). Nothing changed.")
    if not data.get("success"):
        sys.exit("Gumroad API did not return success. Nothing changed.")
    return data


def fetch(token):
    """All products, following next_page_key until there are no more pages."""
    seen, out, key = set(), [], None
    for _ in range(40):
        data = fetch_page(token, key)
        new = [p for p in data.get("products", []) if p.get("id") not in seen]
        for p in new:
            seen.add(p.get("id"))
        out += new
        key = data.get("next_page_key")
        if not key or not new:
            break
    return out


def main():
    dry = "--dry-run" in sys.argv
    if dry:
        products = MOCK
    else:
        token = os.environ.get("GUMROAD_TOKEN", "").strip()
        if not token:
            sys.exit("GUMROAD_TOKEN is not set. Nothing changed.")
        products = fetch(token)

    cfg = json.loads(EXCLUDE.read_text(encoding="utf-8")) if EXCLUDE.exists() else {}
    skip_slugs = {s.lower() for s in cfg.get("slugs", [])}
    skip_words = [w.lower() for w in cfg.get("title_contains", [])] + ["vroid"]

    live = []
    for p in products:
        if not p.get("published"):
            continue
        s = slug(p.get("short_url") or p.get("url") or "")
        name = p.get("name", "")
        if not s or s in skip_slugs or any(w in name.lower() for w in skip_words):
            continue
        aliases = {s} | {slug(p.get(k) or "") for k in ("custom_permalink", "permalink", "url", "short_url")} - {""}
        live.append((s, p, aliases))
    if not live:
        sys.exit("No published products came back. Nothing changed.")

    data = json.loads(SHOPS.read_text(encoding="utf-8"))
    old = {slug(x["url"]): x for x in data.get("gumroad", [])}
    out, seen_titles, added, removed, repriced = [], set(), [], [], []
    matched = set()
    for s, p, aliases in live:
        url = (p.get("short_url") or p.get("url"))
        match = next((k for k in old if k in aliases), None)
        if match:
            s = match
            matched.add(match)
            item = dict(old[match])
            new_price = price(p) or item.get("price", "")
            if new_price != item.get("price"):
                repriced.append(f'{item["title"]}: {item.get("price")} -> {new_price}')
            item["price"], item["url"] = new_price, url
            if not item.get("image"):
                item["image"] = get_image(p, s, dry)
        else:
            item = {"title": p["name"], "price": price(p), "description": short(p.get("description")),
                    "license": DEFAULT_LICENSE, "url": url, "image": get_image(p, s, dry)}
            added.append(p["name"])
        key = item["title"].strip().lower()
        if key in seen_titles:
            continue  # no duplicates
        seen_titles.add(key)
        out.append(item)
    kept = matched
    removed = [x["title"] for k, x in old.items() if k not in kept]
    if old and len(removed) > max(3, len(old) // 2) and "--force" not in sys.argv and not dry:
        print("  usable:", ", ".join(sorted(a for _, _, al in live for a in list(al)[:1])))
        print(f"API returned {len(products)} products, {len(live)} usable.")
        sys.exit(f"Refusing to remove {len(removed)} of {len(old)} listings at once (looks wrong). "
                 "Nothing changed. Run with --force if this is really intended.")

    print(f"Gumroad: {len(out)} listings ({len(added)} new, {len(removed)} removed, {len(repriced)} price changes)")
    for t in added:
        print("  + new:", t)
    for t in removed:
        print("  - removed:", t)
    for t in repriced:
        print("  ~ price:", t)
    if dry:
        print("Dry run: nothing written.")
        return
    data["gumroad"] = out
    add_translations(out)
    text = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
    if text != SHOPS.read_text(encoding="utf-8"):
        SHOPS.write_text(text, encoding="utf-8", newline="\n")
        print("data/shops.json updated.")
    else:
        print("No changes.")


if __name__ == "__main__":
    main()
