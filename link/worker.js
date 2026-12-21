// Close Quarters smart links: one short link per Instagram account. Each opens a one-screen listen page for
// EDUCATION and counts, per account, both the tap on the bio link and which listen button was pressed after it.
//
//   https://<worker>/<source>          counts a tap for <source>, then sends it to the band's listen page,
//                                      closequarters.vip/?ref=<source> (MODE=page, or ?page=1, shows this worker's
//                                      own listen page instead)
//   https://<worker>/go/<svc>?ref=<s>   counts "<s> pressed <svc>", then sends the visitor to that service
//   https://<worker>/stats              the last 7 days as JSON (?days=14 for more, 14 at most):
//      { "<yyyy-mm-dd>": { "<source>": taps },          one entry per day, {} when nobody tapped
//        "week": { "<source>": taps in the window },
//        "instagram": { "<source>": of those, the taps opened inside the Instagram app },
//        "out":  { "<source>": { "<svc>": presses in the window } },   listen buttons pressed after the tap
//        "last": { "<source>": { "at": "<iso time>", "app": "instagram" | "browser" } } }
//
// Sources are one short name per campaign (the table in README.md); anything else is counted as "other", the bare
// host as "direct". Link-preview robots (Instagram's own, search engines) are never counted. Needs a KV namespace
// bound as CLICKS. No visitor data is kept: only per-day counts and the time of the latest tap per source.

const SOURCES = new Set([
  "cq", "dc", "psy", "nostalgia", "math", "glitch", "ascii", "physics", "earth", "retro", "rocket", "loose",
  "vintage", "nyc", "tinycode", "cinema", "petri", "illusions", "races", "8bit", "notes", "toon", "zoom", "date",
  "lowpoly", "college", "eyetrick", "fourier", "her", "him",
  "instagram",                      // only from closequarters.vip's own track.js: came from Instagram, page not named in the bio
]);
// The listen buttons, in page order; the first is the big one. `site` is the band's own page.
const SERVICES = {
  spotify: ["Spotify", "https://open.spotify.com/album/79He5pOQsqaCvkb3B4il9Z"],
  apple: ["Apple Music", "https://music.apple.com/us/album/education/6833038430"],
  youtube: ["YouTube Music", "https://music.youtube.com/browse/MPREb_JYiCntIhRfd"],
  more: ["Everywhere else", "https://album.link/s/79He5pOQsqaCvkb3B4il9Z"],
  site: ["closequarters.vip", "https://www.closequarters.vip/"],
};
const COVER = "https://i.scdn.co/image/ab67616d0000b273b2b61db29221421dbc55d83b";
const ROBOT = /bot|crawl|spider|facebookexternalhit|meta-externalagent|preview|slurp|curl|python|wget/i;
const KEEP = 120 * 86400;        // seconds a day's counts stay in KV (the clients keep their own history)
const MAX_DAYS = 14;             // a Worker may do 1,000 KV operations per request

const day = (t) => new Date(t).toISOString().slice(0, 10);

async function bump(env, key) {
  const n = Number(await env.CLICKS.get(key)) || 0;
  await env.CLICKS.put(key, String(n + 1), { expirationTtl: KEEP });
}

async function countTap(env, src, ua) {
  await bump(env, `${day(Date.now())}|${src}`);
  const app = /instagram/i.test(ua) ? "instagram" : "browser";
  if (app === "instagram") await bump(env, `ig|${day(Date.now())}|${src}`);     // a person in the app, not a scanner
  await env.CLICKS.put(`last|${src}`, JSON.stringify({ at: new Date().toISOString(), app }), { expirationTtl: KEEP });
}

async function stats(env, url) {
  const days = Math.min(MAX_DAYS, Math.max(1, Number(url.searchParams.get("days")) || 7));
  const out = {}, week = {}, presses = {}, ig = {};
  for (let k = days - 1; k >= 0; k--) {
    const d = day(Date.now() - k * 86400e3);
    out[d] = {};
    for (const key of (await env.CLICKS.list({ prefix: d + "|" })).keys) {
      const src = key.name.slice(d.length + 1);
      const n = Number(await env.CLICKS.get(key.name)) || 0;
      out[d][src] = n;
      week[src] = (week[src] || 0) + n;
    }
    for (const key of (await env.CLICKS.list({ prefix: `ig|${d}|` })).keys) {
      const src = key.name.split("|")[2];
      ig[src] = (ig[src] || 0) + (Number(await env.CLICKS.get(key.name)) || 0);
    }
    for (const key of (await env.CLICKS.list({ prefix: `out|${d}|` })).keys) {
      const [, , src, svc] = key.name.split("|");
      const n = Number(await env.CLICKS.get(key.name)) || 0;
      presses[src] = presses[src] || {};
      presses[src][svc] = (presses[src][svc] || 0) + n;
    }
  }
  const last = {};
  for (const key of (await env.CLICKS.list({ prefix: "last|" })).keys) {
    try { last[key.name.slice(5)] = JSON.parse(await env.CLICKS.get(key.name)); } catch (e) { /* an old or odd value */ }
  }
  return new Response(JSON.stringify({ ...out, week, instagram: ig, out: presses, last }, null, 1), {
    headers: { "content-type": "application/json", "cache-control": "no-store", "access-control-allow-origin": "*" },
  });
}

const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function page(src) {
  const buttons = Object.entries(SERVICES).map(([svc, [name]], i) =>
    `<a class="b${i ? "" : " first"}" href="/go/${svc}?ref=${encodeURIComponent(src)}">${esc(name)}</a>`).join("\n");
  return `<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>EDUCATION by Close Quarters</title>
<meta property="og:title" content="EDUCATION by Close Quarters">
<meta property="og:description" content="15 songs. Out now everywhere.">
<meta property="og:image" content="${COVER}">
<style>
:root{color-scheme:dark}
body{margin:0;min-height:100vh;background:#0c0c0f;color:#f2f2f2;font:16px/1.4 -apple-system,BlinkMacSystemFont,"Helvetica Neue",Arial,sans-serif;display:flex;justify-content:center}
main{width:100%;max-width:420px;padding:28px 22px 40px;box-sizing:border-box;text-align:center}
img{width:100%;max-width:320px;aspect-ratio:1;border-radius:10px;box-shadow:0 12px 40px rgba(0,0,0,.6)}
h1{font-size:26px;margin:20px 0 2px;letter-spacing:.02em}
p{margin:0 0 22px;color:#a9a9b3}
.b{display:block;margin:10px 0;padding:15px;border-radius:999px;border:1px solid #33333d;color:#f2f2f2;text-decoration:none;font-weight:600}
.b:active{background:#22222a}
.first{background:#1ed760;border-color:#1ed760;color:#000}
small{display:block;margin-top:22px;color:#6c6c76;font-size:12px}
</style></head><body><main>
<img src="${COVER}" alt="EDUCATION album cover">
<h1>EDUCATION</h1>
<p>Close Quarters · 15 songs · out now</p>
${buttons}
<small>the song from the video is on this album</small>
</main></body></html>`;
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const path = url.pathname.replace(/^\/+|\/+$/g, "").toLowerCase();
    const ua = request.headers.get("user-agent") || "";
    const human = !ROBOT.test(ua) && request.method === "GET";

    if (path === "stats") return stats(env, url);
    if (path === "favicon.ico" || path === "robots.txt") return new Response("", { status: 404 });

    if (path.startsWith("go/")) {
      const svc = path.slice(3);
      const ref = (url.searchParams.get("ref") || "").toLowerCase();
      const src = SOURCES.has(ref) ? ref : ref ? "other" : "direct";
      const dest = (SERVICES[svc] || SERVICES.site)[1];
      if (human && SERVICES[svc]) ctx.waitUntil(bump(env, `out|${day(Date.now())}|${src}|${svc}`));
      return Response.redirect(dest, 302);
    }

    const src = SOURCES.has(path) ? path : path ? "other" : "direct";
    if (human) ctx.waitUntil(countTap(env, src, ua));
    // By default a tap goes straight on to the band's own listen page (closequarters.vip, every streaming service
    // on it) with ?ref=<source>, so the bio link reads as an ordinary closequarters.vip link. ?page=1, or
    // MODE=page on the worker, shows this worker's own listen page instead.
    if ((env.MODE || "redirect") !== "page" && !url.searchParams.has("page")) {
      const dest = new URL(env.TARGET || SERVICES.site[1]);
      dest.searchParams.set("ref", src);
      return Response.redirect(dest.toString(), 302);
    }
    return new Response(page(src), {
      headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" },
    });
  },
};
