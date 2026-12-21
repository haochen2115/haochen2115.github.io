"""Build the generated parts of the site from content/writing.json.

    python3 tools/build.py                                          rebuild everything
    python3 tools/build.py new-post <slug> "Title" [report|essay]   start a post (default: essay)

Entries of type "project" have an "href" (repo or page) instead of a slug and are not hosted here.

It writes:
  - blog/index.html (the Blog tab: every post, reports and essays, newest first)
  - the "Recent" log on the homepage, between the build:recent markers
  - redirect pages for every old address listed under moved_from / moved_indexes
"""
import datetime
import html
import json
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://haochen2115.github.io"
DATA = ROOT / "content" / "writing.json"
PROTECTED = {"blog", "assets", "tools", "content", ".git"}
e = html.escape


def load():
    return json.loads(DATA.read_text(encoding="utf-8"))


def save(d):
    DATA.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- page shell

def nav(active):
    current = ' aria-current="page"'
    links = "".join(
        f'<a href="{href}"{current if name == active else ""}>{name}</a>'
        for name, href in (("Home", "/"), ("Blog", "/blog/"))
    )
    return ('<nav class="top" aria-label="Site"><div class="wrap">'
            '<a class="brand" href="/"><b>hao@chen</b><span>:~$</span> Hao Chen</a>'
            f'<div class="tabs">{links}</div></div></nav>')


def status(path, home):
    return f"""<div class="status" aria-hidden="true">
  <span class="mode">NORMAL</span>
  <span class="seg path">{path}</span>
  <span class="seg">§<b id="st-sec" data-home="{home}">{home}</b></span>
  <span class="grow"></span>
  <span class="seg hint">1–9 jump · e expand/collapse</span>
  <span class="seg" id="st-pct">0%</span>
</div>"""


def shell(title, description, active, body, path="~/hao-chen/blog/", home="blog"):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<meta name="theme-color" content="#080b09">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:ital,wght@0,400;0,500;0,700;0,800;1,400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/site.css">
<script>document.documentElement.classList.add("js");</script>
</head>
<body>
<div class="crt" aria-hidden="true"></div>

{nav(active)}

<main class="wrap">
{body}
</main>

{status(path, home)}

<script src="/assets/site.js"></script>
</body>
</html>
"""


# ---------------------------------------------------------------- rows

def url(p):
    """Posts hosted here live at /blog/<slug>/; project entries point at href (repo or page)."""
    return p["href"] if p.get("href") else f"/blog/{p['slug']}/"


def row(d, p, tag_buttons=True):
    types = {t["id"]: t["name"] for t in d["types"]}
    tags = "".join(
        f'<button type="button" class="tag" data-tag="{e(t)}">{e(t)}</button>' if tag_buttons
        else f'<span class="tag">{e(t)}</span>'
        for t in p.get("tags", [])
    )
    links = ([{"label": "中文", "href": url(p) + p["zh"]}] if p.get("zh") else []) + p.get("links", [])
    extra = "".join(f' <a class="extra" href="{e(l["href"])}">{e(l["label"])}</a>' for l in links)
    desc = f"\n            <p>{e(p.get('desc', ''))}{extra}</p>" if p.get("desc") or extra else ""
    return f"""        <li class="row" data-type="{p['type']}" data-tags="{e('|'.join(p.get('tags', [])))}">
          <span class="row-date">{p['date']}</span>
          <div><a class="row-title" href="{e(url(p))}">{e(p['title'])}</a><span class="kind">{types[p['type']]}</span><span class="tags">{tags}</span>{desc}</div>
        </li>"""


def newest(d):
    return sorted(d["posts"], key=lambda p: p["date"], reverse=True)


def chip(attr, value, label, n, pressed=False):
    return (f'<button type="button" {attr}="{e(value)}" aria-pressed="{str(pressed).lower()}">'
            f'{e(label)}<span>{n}</span></button>')


def tag_counts(posts):
    """Tags of these posts, most used first, then alphabetical."""
    counts = {}
    for p in posts:
        for t in p.get("tags", []):
            counts[t] = counts.get(t, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))


def tag_filter(posts):
    chips = [chip("data-filter-tag", "all", "*", len(posts), True)]
    chips += [chip("data-filter-tag", t, t, n) for t, n in tag_counts(posts)]
    return f'<div class="grep" role="group" aria-label="Filter by topic"><span>grep --tag</span>{"".join(chips)}</div>'


def log(idx, sid, title, cmd, n, noun, inner):
    return f"""  <details class="log" id="{sid}" open>
    <summary><span class="caret">▾</span><span class="idx">{idx}</span><h2>{title}</h2><span class="cmd">{e(cmd)}</span><span class="count" data-noun="{noun}">{n} {noun}</span></summary>
    <div class="log-body" data-filterable>
{inner}
    </div>
  </details>"""


# ---------------------------------------------------------------- pages

def build_blog(d):
    posts = newest(d)
    present = [t for t in d["types"] if any(p["type"] == t["id"] for p in posts)]
    type_chips = [chip("data-type", "all", "*", len(posts), True)]
    type_chips += [chip("data-type", t["id"], t["plural"], sum(p["type"] == t["id"] for p in posts)) for t in present]
    filters = (f'      <div class="grep" role="group" aria-label="Filter by type"><span>ls --type</span>{"".join(type_chips)}</div>\n'
               f'      {tag_filter(posts)}')
    rows = "\n".join(row(d, p) for p in posts)
    kinds = ", ".join(t["plural"].lower() for t in present)
    body = f"""  <header class="page-head">
    <div class="prompt"><b>$</b> cd ~/blog</div>
    <h1>Blog</h1>
    <p class="sub">{len(posts)} entries: {kinds}.</p>
  </header>

{log("01", "posts", "Posts", "ls -t ./blog", len(posts), "entries", filters + chr(10) + '      <ol class="rows">' + chr(10) + rows + chr(10) + "      </ol>")}"""
    (ROOT / "blog").mkdir(exist_ok=True)
    (ROOT / "blog" / "index.html").write_text(
        shell("Blog · Hao Chen", "Reports and essays by Hao Chen.", "Blog", body), encoding="utf-8"
    )


def build_home(d):
    start, end = "<!-- build:recent -->", "<!-- /build:recent -->"
    home = ROOT / "index.html"
    s = home.read_text(encoding="utf-8")
    a, b = s.index(start) + len(start), s.index(end)
    recent = newest(d)[:5]
    rows = "\n".join(row(d, p) for p in recent)
    inner = (f"      {tag_filter(recent)}\n      <ol class=\"rows\">\n{rows}\n      </ol>\n"
             f'      <p class="more"><a href="/blog/">All posts →</a></p>')
    block = "\n" + log("02", "recent", "Recent", f"tail -n {len(recent)} recent.log", len(recent), "entries", inner) + "\n  "
    s = s[:a] + block + s[b:]
    # The agent trace's static fallback for the newest entry (site.js refreshes it too).
    s = re.sub(r'(<span data-fill="latest">)[^<]*(</span>)',
               lambda m: m.group(1) + e(f"{recent[0]['date']} {recent[0]['title']}") + m.group(2), s)
    home.write_text(s, encoding="utf-8")


# ---------------------------------------------------------------- redirects

def stub(old_prefix, new_prefix):
    target = SITE + new_prefix
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved</title>'
        '<meta name="robots" content="noindex">'
        f"<script>(function(){{var o='{old_prefix}',n='{new_prefix}',p=location.pathname;"
        "location.replace(n+(p.indexOf(o)===0?p.slice(o.length):'')+location.search+location.hash);})();</script>"
        f'<noscript><meta http-equiv="refresh" content="0; url={target}"></noscript>'
        f'<link rel="canonical" href="{target}"></head>'
        f'<body><p>This page moved to <a href="{target}">{target}</a>.</p></body></html>\n'
    )


def build_redirects(d):
    olds = [o for p in d["posts"] for o in p.get("moved_from", [])] + list(d["moved_indexes"])
    roots = {o.strip("/").split("/")[0] for o in olds}
    assert not roots & PROTECTED, roots & PROTECTED
    for name in roots:
        shutil.rmtree(ROOT / name, ignore_errors=True)

    def write(rel, text):
        f = ROOT / rel.lstrip("/")
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")

    n = 0
    for p in d["posts"]:
        if not p.get("slug"):
            continue  # project entries link out; nothing hosted here
        src = ROOT / "blog" / p["slug"]
        pages = [f.relative_to(src).as_posix() for f in src.rglob("*.html")]
        for old in p.get("moved_from", []):
            for rel in pages:
                write(old + rel, stub(old, url(p))); n += 1
            for keep in p.get("keep_files", []):
                dst = ROOT / (old + keep).lstrip("/")
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(src / keep, dst)
    for old, new in d["moved_indexes"].items():
        write(old + "index.html", stub(old, new)); n += 1
    return n


# ---------------------------------------------------------------- new post

POST_TEMPLATE = """  <article class="post">
    <header class="page-head">
      <div class="prompt">{date}</div>
      <h1>{title}</h1>
    </header>
    <p>Write here.</p>
  </article>"""


def new_post(slug, title, kind):
    d = load()
    if kind not in {t["id"] for t in d["types"]}:
        sys.exit(f"unknown type {kind}")
    if any(p["slug"] == slug for p in d["posts"]):
        sys.exit(f"post {slug} already exists")
    date = datetime.date.today().isoformat()
    out = ROOT / "blog" / slug / "index.html"
    out.parent.mkdir(parents=True, exist_ok=False)
    out.write_text(shell(f"{title} · Hao Chen", title, "Blog", POST_TEMPLATE.format(date=date, title=e(title)),
                         path=f"~/hao-chen/blog/{slug}/", home=slug), encoding="utf-8")
    d["posts"].insert(0, {"slug": slug, "date": date, "type": kind, "title": title, "desc": "", "tags": []})
    save(d)
    print(f"created {out.relative_to(ROOT)}; fill in desc (and tags, links) in content/writing.json, then run build")


def main():
    if len(sys.argv) >= 4 and sys.argv[1] == "new-post":
        new_post(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "essay")
        return
    d = load()
    build_blog(d)
    build_home(d)
    print("redirect pages:", build_redirects(d))


if __name__ == "__main__":
    main()
