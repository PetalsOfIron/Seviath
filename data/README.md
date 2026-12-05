# How to add a new work

Every section of the site has its own file in this folder. Add your new work as one more
entry at the end of the list. You never need to edit generate.py or any .html file.

| File | Page | What goes in it |
|---|---|---|
| `design.json` | Design | logos, banners, Twitch design, brand kits, posters |
| `art.json` | Art | illustrations, character design, wallpapers |
| `programming.json` | Programming | apps, addons, GitHub projects |
| `videos.json` | Videos | YouTube videos |

## One entry

```json
{
 "title": "Rose Logo",
 "group": "Logos",
 "type": "image",
 "href": "images/design/Otherdesigns/logo/Rose.png"
}
```

- `title` - the name shown on the button.
- `href` - the picture path (inside `images/`) or a web link.
- `type` - `image` (default) or `video` (for YouTube links).
- `group` - optional sub-heading on the page (for example `Banners`, `Logos`, `Wallpapers`).
- `images` - optional: instead of `href` give a list of pictures, each becomes its own work ("Title 1", "Title 2").
- `copyright` / `license` - optional. If missing, the site default is used: (c) Seviath, license at https://seviath.art/license.html.

## What happens automatically

- The license is attached to every work: the button tooltip names the license page and the page data
  (structured data) lists the license for every picture.
- Run `python publish_seviath.py "message"` (in SeviathTools): it builds the site, writes the rights
  metadata (XMP, license link) into every new picture and pushes. Only pictures that do not have it yet are changed.
- `python generate.py` prints a warning if any picture under `images/` is not linked on some page.

## Rules

- Showcase pictures must be watermarked (PREVIEW tiles and the name in all four corners). Never put the unwatermarked original in `images/`.
- Keep the names the way the work is known as. Use an artist name only: Seviath.
- Do not put personal data (real address, email, ID) into titles or pictures.

## Work pages

Every picture in these files also gets its own page, `work/<name>.html`, built automatically
(site icon, title, license line, back link). The buttons on Design, Art and the other pages open that page.
You do not need to create it: add the entry, run the publish script.

## Work descriptions

Every work page shows a short description. Write it in `data/descriptions.json` as `"images/path.png": "text"`,
or put a `"description"` field in the entry itself (that one wins). It also becomes the page's meta description.
