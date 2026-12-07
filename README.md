# haochen2115.github.io

Personal homepage and blog, served at https://haochen2115.github.io/.

| Path | What |
|---|---|
| `index.html` | Homepage. The "Recent Writing" list is generated. |
| `blog/<slug>/` | Every post, each a self-contained page (reports often have `en/` and `zh/`). |
| `blog/index.html` | The Blog tab. Generated. |
| `content/writing.json` | The list of posts: title, date, type (`report` or `essay`), topic, description, old addresses. |
| `tools/build.py` | Regenerates the Blog tab, the homepage list, and redirect pages. |
| `assets/site.css` | Shared style for the homepage and the Blog tab. |

Posts come in two types, shown as tags with a filter on the Blog tab:
**Report** (an experiment: a question, a setup, and what came out of it) and
**Essay** (analysis, opinions, reading notes). Types are defined in `writing.json`.

Every other top-level folder (`aging-arm/`, `reports/`, `rsi/`, `rsi-notes/`, ...) holds generated
redirect pages that keep old links working. Do not edit them by hand.

## Add a post

1. Run `python3 tools/build.py new-post <slug> "Title" essay` (or `report`).
   This creates `blog/<slug>/index.html` in the site style and adds the entry to `writing.json`.
   For a report built as its own page, put it in `blog/<slug>/` instead and add the entry by hand.
2. Write the post, and fill in `desc` (and optionally `topic`, `zh`) in `content/writing.json`.
3. Run `python3 tools/build.py`, then commit and push.

## Moving something

Never delete an old address. Add it to the post's `moved_from` list (or to `moved_indexes`) and rebuild:
a redirect page is written for every page under the old address.
