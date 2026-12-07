"""Build the generated parts of the site from content/writing.json.

    python3 tools/build.py                                          rebuild everything
    python3 tools/build.py new-post <slug> "Title" [report|essay]   start a post (default: essay)

Entries of type "project" have an "href" (repo or page) instead of a slug and are not hosted here.

It writes:
  - blog/index.html (the Blog tab: every post, reports and essays, newest first)
  - the "Recent Writing" list on the homepage, between the build:recent markers
  - redirect pages for every old address listed under moved_from / moved_indexes
"""
import datetime
import html
import json
import pathlib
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
    desc = f"\n          <p>{e(p.get('desc', ''))}{extra}</p>" if p.get("desc") or extra else ""
    return f"""      <li class="row" data-type="{p['type']}" data-tags="{e('|'.join(p.get('tags', [])))}">
        <span class="row-date">{p['date']}</span>
        <div><a class="row-title" href="{e(url(p))}">{e(p['title'])}</a><span class="kind">{types[p['type']]}</span>{tags}{desc}</div>
      </li>"""


def newest(d):
    return sorted(d["posts"], key=lambda p: p["date"], reverse=True)


# ---------------------------------------------------------------- pages

FILTER_JS = """
<script>
(function () {
  var type = 'all', tag = '';
  var typeButtons = document.querySelectorAll('.filters [data-type]');
  var tagChip = document.querySelector('.filters .active-tag');
  function apply() {
    typeButtons.forEach(function (x) { x.setAttribute('aria-pressed', x.dataset.type === type); });
    tagChip.hidden = !tag;
    tagChip.querySelector('span').textContent = tag;
    document.querySelectorAll('.rows .row').forEach(function (r) {
      r.hidden = (type !== 'all' && r.dataset.type !== type) || (tag && r.dataset.tags.split('|').indexOf(tag) < 0);
    });
  }
  typeButtons.forEach(function (b) { b.addEventListener('click', function () { type = b.dataset.type; apply(); }); });
  document.querySelectorAll('.rows .tag').forEach(function (b) {
    b.addEventListener('click', function () { tag = tag === b.dataset.tag ? '' : b.dataset.tag; apply(); });
  });
  tagChip.addEventListener('click', function () { tag = ''; apply(); });
})();
</script>"""


def build_blog(d):
    posts = newest(d)
    present = [t for t in d["types"] if any(p["type"] == t["id"] for p in posts)]
    buttons = []
    if len(present) > 1:
        buttons = [f'<button type="button" data-type="all" aria-pressed="true">All <span>{len(posts)}</span></button>']
        buttons += [
            f'<button type="button" data-type="{t["id"]}" aria-pressed="false">{t["plural"]} '
            f'<span>{sum(p["type"] == t["id"] for p in posts)}</span></button>'
            for t in present
        ]
    buttons.append('<button type="button" class="active-tag" hidden title="Clear tag filter"><span></span> ×</button>')
    filters = f'\n    <div class="filters">{"".join(buttons)}</div>'
    script = FILTER_JS
    rows = "\n".join(row(d, p) for p in posts)
    body = f"""  <header class="page-head">
    <h1>Blog</h1>
    <p class="meta"><b>Reports</b> are experiments: a question, a setup, and what came out of it. <b>Essays</b> are analysis, opinions and reading notes. <b>Projects</b> are code. Click a tag to filter. Earlier writing is on <a href="https://www.zhihu.com/column/c_1768575645033091072">Zhihu</a> and <a href="https://www.xiaohongshu.com/user/profile/63be14260000000026005049">Xiaohongshu</a>.</p>{filters}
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
    rows = "\n".join(row(d, p, tag_buttons=False) for p in newest(d)[:5])
    block = f"""
    <ol class="rows">
{rows}
    </ol>
    <p class="more"><a href="/blog/">All posts →</a></p>
    """
    home.write_text(s[:a] + block + s[b:], encoding="utf-8")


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
    print("redirect pages:", build_redirects(d))


if __name__ == "__main__":
    main()
