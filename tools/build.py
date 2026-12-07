"""Build the generated parts of the site from content/writing.json.

    python3 tools/build.py                         rebuild everything
    python3 tools/build.py new-post <slug> "Title"  start a blog post from the template

It writes:
  - reports/index.html and blog/index.html (the Reports and Blog tabs)
  - the "Recent writing" list on the homepage, between the build:recent markers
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
e = html.escape


def load():
    return json.loads(DATA.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- page shell

def nav(active):
    items = [("Home", "/"), ("Reports", "/reports/"), ("Blog", "/blog/")]
    current = ' aria-current="page"'
    links = "".join(
        f'<a href="{href}"{current if name == active else ""}>{name}</a>'
        for name, href in items
    )
    return f'<nav class="site-nav"><a class="brand" href="/">Hao Chen</a><div class="tabs">{links}</div></nav>'


def shell(title, description, active, body):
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
</div>
</body>
</html>
"""


# ---------------------------------------------------------------- items

def report_url(r):
    return f"/reports/{r['slug']}/"


def post_url(p):
    return f"/blog/{p['slug']}/"


def all_items(d):
    items = [dict(r, kind="Report", url=report_url(r)) for r in d["reports"]]
    items += [dict(p, kind="Blog", url=post_url(p)) for p in d["posts"]]
    return sorted(items, key=lambda x: x["date"], reverse=True)


def report_card(r):
    links = f'<a href="{report_url(r)}">Report</a>'
    if r.get("zh"):
        links += f'<a href="{report_url(r)}{r["zh"]}">中文</a>'
    return f"""          <article class="card">
            <div class="card-head"><h3><a href="{report_url(r)}">{e(r['title'])}</a></h3><span class="year">{r['date'][:7]}</span></div>
            <p>{e(r['desc'])}</p>
            <div class="card-links">{links}</div>
          </article>"""


def row(item, show_kind):
    kind = f'<span class="kind">{item["kind"]}</span>' if show_kind else ""
    return f"""      <li class="row">
        <span class="row-date">{item['date']}</span>
        <div><a class="row-title" href="{item['url']}">{e(item['title'])}</a>{kind}
          <p>{e(item['desc'])}</p></div>
      </li>"""


# ---------------------------------------------------------------- pages

def build_reports(d):
    sections = []
    for t in d["topics"]:
        rs = [r for r in d["reports"] if r["topic"] == t["id"]]
        if not rs:
            continue
        rs.sort(key=lambda r: r["date"], reverse=True)
        cards = "\n".join(report_card(r) for r in rs)
        sections.append(f"""  <section id="{t['id']}">
    <h2>{e(t['name'])}</h2>
    <div class="cards">
{cards}
    </div>
  </section>""")
    body = f"""  <header class="page-head">
    <h1>Reports</h1>
    <p class="meta">Experiment reports: a question, an experiment, and what came out of it. Most have an English and a 中文 version.</p>
  </header>
{chr(10).join(sections)}"""
    out = ROOT / "reports" / "index.html"
    out.write_text(shell("Reports · Hao Chen", "Experiment reports by Hao Chen.", "Reports", body), encoding="utf-8")


def build_blog(d):
    posts = sorted(d["posts"], key=lambda p: p["date"], reverse=True)
    if posts:
        rows = "\n".join(row(dict(p, kind="Blog", url=post_url(p)), False) for p in posts)
        listing = f'  <section class="plain">\n    <ol class="rows">\n{rows}\n    </ol>\n  </section>'
    else:
        listing = """  <section class="plain">
    <p class="empty">No posts here yet. Earlier writing is on <a href="https://www.zhihu.com/column/c_1768575645033091072">Zhihu (Road To AGI)</a> and <a href="https://www.xiaohongshu.com/user/profile/63be14260000000026005049">Xiaohongshu</a>.</p>
  </section>"""
    body = f"""  <header class="page-head">
    <h1>Blog</h1>
    <p class="meta">Analysis, opinions and reading notes, shorter and looser than the <a href="/reports/">reports</a>.</p>
  </header>
{listing}"""
    out = ROOT / "blog" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(shell("Blog · Hao Chen", "Blog posts by Hao Chen.", "Blog", body), encoding="utf-8")


def build_home(d):
    start, end = "<!-- build:recent -->", "<!-- /build:recent -->"
    home = ROOT / "index.html"
    s = home.read_text(encoding="utf-8")
    a, b = s.index(start) + len(start), s.index(end)
    rows = "\n".join(row(i, True) for i in all_items(d)[:5])
    block = f"""
    <ol class="rows">
{rows}
    </ol>
    <p class="more"><a href="/reports/">All reports →</a><a href="/blog/">Blog →</a></p>
    """
    home.write_text(s[:a] + block + s[b:], encoding="utf-8")


# ---------------------------------------------------------------- redirects

def stub(old_prefix, new_prefix):
    target = SITE + new_prefix
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved</title>'
        '<meta name="robots" content="noindex">'
        f"<script>(function(){{var o='{old_prefix}',n='{new_prefix}',p=location.pathname,h=n.indexOf('#')<0?location.hash:'';"
        "location.replace(n.indexOf('#')<0?n+(p.indexOf(o)===0?p.slice(o.length):'')+location.search+h:n);})();</script>"
        f'<noscript><meta http-equiv="refresh" content="0; url={target}"></noscript>'
        f'<link rel="canonical" href="{target}"></head>'
        f'<body><p>This page moved to <a href="{target}">{target}</a>.</p></body></html>\n'
    )


def build_redirects(d):
    old_roots = set()
    for r in d["reports"] + d["posts"]:
        for old in r.get("moved_from", []):
            old_roots.add(old.strip("/").split("/")[0])
    for old in d["moved_indexes"]:
        old_roots.add(old.strip("/").split("/")[0])
    protected = {"reports", "blog", "assets", "tools", "content", ".git"}
    assert not old_roots & protected, old_roots & protected
    for name in old_roots:
        shutil.rmtree(ROOT / name, ignore_errors=True)

    def write(rel, text):
        p = ROOT / rel.lstrip("/")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    n = 0
    for kind, items, url in (("reports", d["reports"], report_url), ("blog", d["posts"], post_url)):
        for it in items:
            src = ROOT / kind / it["slug"]
            pages = [p.relative_to(src).as_posix() for p in src.rglob("*.html")]
            for old in it.get("moved_from", []):
                for rel in pages:
                    write(old + rel, stub(old, url(it))); n += 1
                for keep in it.get("keep_files", []):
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


def new_post(slug, title):
    d = load()
    if any(p["slug"] == slug for p in d["posts"]):
        sys.exit(f"post {slug} already exists")
    date = datetime.date.today().isoformat()
    out = ROOT / "blog" / slug / "index.html"
    out.parent.mkdir(parents=True, exist_ok=False)
    body = POST_TEMPLATE.format(date=date, title=e(title))
    out.write_text(shell(f"{title} · Hao Chen", title, "Blog", body), encoding="utf-8")
    d["posts"].append({"slug": slug, "date": date, "title": title, "desc": ""})
    DATA.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"created {out.relative_to(ROOT)}; fill in desc in content/writing.json, then run build")


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "new-post":
        new_post(sys.argv[2], sys.argv[3])
        return
    d = load()
    build_reports(d)
    build_blog(d)
    build_home(d)
    print("redirect pages:", build_redirects(d))


if __name__ == "__main__":
    main()
