// View counts from Vercount (https://github.com/EvanNotFound/vercount).
// Opening a page records one view. English and Chinese pages of a post share one count, kept under
// /blog/<slug>. Counts stay hidden while they are zero or if the service does not answer.
// No cookie is set, so Vercount's visitor numbers are not used.
const LIVE = "https://haochen2115.github.io";
const API = "https://events.vercount.one/api/v2/log";

const post = location.pathname.match(/^\/blog\/([^/]+)\//);
const path = post ? `/blog/${post[1]}` : location.pathname.replace(/(index\.html)?$/, "").replace(/(.)\/$/, "$1");

async function call(url, options) {
  const r = await fetch(url, { referrerPolicy: "no-referrer", ...options });
  if (!r.ok) throw new Error(r.status);
  return (await r.json()).data;
}
const read = p => call(`${API}?url=${encodeURIComponent(LIVE + p)}`);
const record = p => call(API, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ url: LIVE + p, isNewUv: false }),
  keepalive: true,
});

function show(el, n) {
  if (!Number.isSafeInteger(n) || n <= 0) return;
  el.textContent = n.toLocaleString("en-US") + (el.lang === "zh" ? " 次阅读" : n === 1 ? " view" : " views");
  el.hidden = false;
}

// Only the live site records; a local preview just reads.
(location.origin === LIVE ? record(path) : read(path)).then(d => {
  document.querySelectorAll("[data-count]").forEach(el => show(el, d[el.dataset.count]));
}).catch(() => {});

// Blog tab: look up each post's count without adding to it.
document.querySelectorAll("[data-views]").forEach(el => {
  read(el.dataset.views).then(d => show(el, d.page_pv)).catch(() => {});
});
