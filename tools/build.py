"""Build the generated parts of the site from content/writing.json.

    python3 tools/build.py                                          rebuild everything
    python3 tools/build.py new-post <slug> "Title" [report|essay]   start a post (default: essay)

Entries of type "project" have an "href" (repo or page) instead of a slug and are not hosted here.

It writes:
  - blog/index.html (the Blog tab: every post, reports and essays, newest first)
  - the "Recent" list on the homepage, between the build:recent markers
  - the view count at the end of every page of a hosted post (assets/views.js does the counting)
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
    return f'<nav class="site-nav"><a class="brand" href="/">Hao Chen</a><div class="tabs">{links}</div></nav>'


VIEWS_JS = '<script type="module" src="/assets/views.js"></script>'


def shell(title, description, active, body, script=""):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&family=IBM+Plex+Sans:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/site.css">
</head>
<body>
<div class="page">
  {nav(active)}
{body}
</div>{script}
{VIEWS_JS}
</body>
</html>
"""


# ---------------------------------------------------------------- rows

def url(p):
    """Posts hosted here live at /blog/<slug>/; project entries point at href (repo or page)."""
    return p["href"] if p.get("href") else f"/blog/{p['slug']}/"


def repo(p):
    """owner/name of a project's GitHub repo, from its href or links."""
    for href in [p.get("href", "")] + [l["href"] for l in p.get("links", [])]:
        m = re.match(r"https://github\.com/([\w.-]+/[\w.-]+)", href)
        if m:
            return m[1]
    return None


def row(d, p, on_blog=True):
    types = {t["id"]: t["name"] for t in d["types"]}
    tags = "".join(
        f'<button type="button" class="tag" data-tag="{e(t)}">{e(t)}</button>'
        for t in p.get("tags", [])
    ) if on_blog else ""
    # Posts hosted here show views, projects show GitHub stars; assets/views.js fills both in.
    views = ""
    if on_blog and p.get("slug"):
        views = f'<span class="views" data-views="/blog/{p["slug"]}" hidden></span>'
    elif on_blog and p["type"] == "project" and repo(p):
        views = f'<span class="views" data-stars="{e(repo(p))}" hidden></span>'
    links = ([{"label": "中文", "href": url(p) + p["zh"]}] if p.get("zh") else []) + p.get("links", [])
    extra = "".join(f' <a class="extra" href="{e(l["href"])}">{e(l["label"])}</a>' for l in links)
    desc = f"\n          <p>{e(p.get('desc', ''))}{extra}</p>" if p.get("desc") or extra else ""
    return f"""      <li class="row" data-type="{p['type']}" data-tags="{e('|'.join(p.get('tags', [])))}">
        <span class="row-date">{p['date']}</span>
        <div><a class="row-title" href="{e(url(p))}">{e(p['title'])}</a><span class="kind">{types[p['type']]}</span>{tags}{views}{desc}</div>
      </li>"""


def newest(d):
    return sorted(d["posts"], key=lambda p: p["date"], reverse=True)


# ---------------------------------------------------------------- pages

FILTER_JS = """
<script>
(function () {
  // One type and one tag at a time; each chip's count is what you would see if you clicked it.
  var type = 'all', tag = 'all';
  var rows = Array.prototype.slice.call(document.querySelectorAll('.rows .row'));
  var typeChips = document.querySelectorAll('.filters [data-type]');
  var tagChips = document.querySelectorAll('.filters [data-filter-tag]');
  function match(r, ty, tg) {
    return (ty === 'all' || r.dataset.type === ty) && (tg === 'all' || r.dataset.tags.split('|').indexOf(tg) >= 0);
  }
  function count(ty, tg) { return rows.filter(function (r) { return match(r, ty, tg); }).length; }
  function apply() {
    typeChips.forEach(function (c) {
      c.setAttribute('aria-pressed', c.dataset.type === type);
      c.querySelector('span').textContent = count(c.dataset.type, tag);
    });
    tagChips.forEach(function (c) {
      var n = count(type, c.dataset.filterTag);
      c.setAttribute('aria-pressed', c.dataset.filterTag === tag);
      c.querySelector('span').textContent = n;
      c.disabled = n === 0 && c.dataset.filterTag !== tag;
    });
    rows.forEach(function (r) { r.hidden = !match(r, type, tag); });
  }
  typeChips.forEach(function (c) { c.addEventListener('click', function () { type = c.dataset.type; apply(); }); });
  tagChips.forEach(function (c) { c.addEventListener('click', function () { tag = c.dataset.filterTag; apply(); }); });
  document.querySelectorAll('.rows .tag').forEach(function (b) {
    b.addEventListener('click', function () { tag = tag === b.dataset.tag ? 'all' : b.dataset.tag; apply(); });
  });
})();
</script>"""


def build_blog(d):
    posts = newest(d)
    present = [t for t in d["types"] if any(p["type"] == t["id"] for p in posts)]
    def chip(attr, value, label, n, pressed=False):
        return (f'<button type="button" {attr}="{e(value)}" aria-pressed="{str(pressed).lower()}">'
                f'{e(label)} <span>{n}</span></button>')

    type_row = [chip("data-type", "all", "All", len(posts), True)]
    type_row += [chip("data-type", t["id"], t["plural"], sum(p["type"] == t["id"] for p in posts)) for t in present]
    # Tags: most used first, then alphabetical.
    counts = {}
    for p in posts:
        for t in p.get("tags", []):
            counts[t] = counts.get(t, 0) + 1
    tag_row = [chip("data-filter-tag", "all", "All topics", len(posts), True)]
    tag_row += [chip("data-filter-tag", t, t, n) for t, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]
    filters = (f'\n    <div class="filters" aria-label="Filter by type">{"".join(type_row)}</div>'
               f'\n    <div class="filters tags" aria-label="Filter by topic">{"".join(tag_row)}</div>')
    script = FILTER_JS
    rows = "\n".join(row(d, p) for p in posts)
    body = f"""  <header class="page-head">
    <h1>Blog</h1>{filters}
  </header>
  <section class="plain">
    <ol class="rows">
{rows}
    </ol>
  </section>"""
    (ROOT / "blog").mkdir(exist_ok=True)
    (ROOT / "blog" / "index.html").write_text(
        shell("Blog · Hao Chen", "Reports and essays by Hao Chen.", "Blog", body, script), encoding="utf-8"
    )


def build_home(d):
    start, end = "<!-- build:recent -->", "<!-- /build:recent -->"
    home = ROOT / "index.html"
    s = home.read_text(encoding="utf-8")
    a, b = s.index(start) + len(start), s.index(end)
    rows = "\n".join(row(d, p, on_blog=False) for p in newest(d)[:5])
    block = f"""
    <ol class="rows">
{rows}
    </ol>
    <p class="more"><a href="/blog/">All posts →</a></p>
    """
    home.write_text(s[:a] + block + s[b:], encoding="utf-8")


# ---------------------------------------------------------------- view counts on posts

START, END = "<!-- build:views -->", "<!-- /build:views -->"


def build_views(d):
    """Add the view count to the end of every page of a hosted post."""
    n = 0
    for p in d["posts"]:
        if not p.get("slug"):
            continue
        root = ROOT / "blog" / p["slug"]
        for f in root.rglob("*.html"):
            s = f.read_bytes().decode("utf-8")
            if START in s:
                s = s[:s.index(START)] + s[s.index(END) + len(END):]
            # A page that only offers the choice of language is not a read.
            if not (f == root / "index.html" and (root / "en" / "index.html").exists()):
                zh = "zh" in f.relative_to(root).as_posix()
                script = "" if VIEWS_JS in s else VIEWS_JS
                block = (f'{START}<p data-count="page_pv" lang="{"zh" if zh else "en"}" hidden style="margin:32px 0 40px;'
                         f'text-align:center;font-size:13px;opacity:.55"></p>{script}{END}')
                i = s.rindex("</body>")
                s = s[:i] + block + s[i:]
                n += 1
            f.write_bytes(s.encode("utf-8"))
    return n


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
      <p class="meta">{date}</p>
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
    out.write_text(shell(f"{title} · Hao Chen", title, "Blog", POST_TEMPLATE.format(date=date, title=e(title))), encoding="utf-8")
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
    print("post pages with view counts:", build_views(d))
    print("redirect pages:", build_redirects(d))


if __name__ == "__main__":
    main()
