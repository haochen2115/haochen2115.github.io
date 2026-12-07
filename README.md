# haochen2115.github.io

Personal homepage, reports and blog, served at https://haochen2115.github.io/.

| Path | What |
|---|---|
| `index.html` | Homepage. The "Recent Writing" list is generated. |
| `reports/<slug>/` | Experiment reports, each a self-contained page (most with `en/` and `zh/`). |
| `blog/<slug>/` | Blog posts. |
| `content/writing.json` | The list of reports and posts: title, date, topic, description, old addresses. |
| `tools/build.py` | Regenerates the Reports and Blog tabs, the homepage list, and redirect pages. |
| `assets/site.css` | Shared style for the homepage, Reports and Blog tabs. |

Every other top-level folder (`aging-arm/`, `rsi/`, `rsi-notes/`, ...) holds generated redirect
pages that keep old links working. Do not edit them by hand.

## Add a report

1. Put the report in `reports/<slug>/` (an `index.html`, plus `zh/` or `zh.html` if there is a Chinese version).
2. Add an entry to `reports` in `content/writing.json`.
3. Run `python3 tools/build.py`, then commit and push.

## Add a blog post

1. Run `python3 tools/build.py new-post <slug> "Title"`. This creates `blog/<slug>/index.html` and adds the entry.
2. Write the post, and fill in `desc` in `content/writing.json`.
3. Run `python3 tools/build.py`, then commit and push.

## Moving something

Never delete an old address. Add it to the item's `moved_from` list (or to `moved_indexes`) and rebuild:
a redirect page is written for every page under the old address.
