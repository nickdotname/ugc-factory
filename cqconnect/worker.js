// Close Quarters "Connect Instagram": closequarters.vip/connect*  (Cloudflare Worker "cq-connect")
//
// Lets an Instagram account be connected to the posting engine without anyone copying a token:
//   1. /connect?u=<handle>  sends the person to Meta's login (Unified login, the app's Instagram-compatible
//      configuration). They pick the account and tap Allow.
//   2. Meta sends them back to /connect/callback with a code (or, for the Instagram-compatible configuration,
//      the token in the URL fragment, which the page's script posts back here at once and strips from the URL).
//   3. The token is made long-lived, checked (whose account is it?), then ENCRYPTED to the GitHub job's public key
//      (cqconnect/public.pem in the repo: RSA-OAEP wraps a fresh AES-GCM key) and held in KV. This worker can
//      never read it again.
//   4. GitHub's "connect" job (scripts/connect_pickup.py) fetches /connect/pickup, decrypts with its private key,
//      saves the token as the account's secret, and deletes the item with the proof that only decryption reveals.
//
// YouTube works the same way (added 2026-12-25): /connect/yt lists the channels of cqconnect/youtube.json with a
// button each; Google's consent page asks which channel; the refresh token is sealed for GitHub exactly as above,
// with the client id and secret beside it. .github/workflows/cloudflare.yml deploys this file and sets that secret.
//
// Bindings: KV namespace CONNECT_KV. Secrets: META_APP_SECRET (the app's secret, Settings > Basic),
// YT_CLIENT_SECRET (Google Cloud project "Close Quarters", OAuth client of type Web application,
// redirect URI https://connect.closequarters.vip/connect/yt/callback).
// Nothing secret lives in this file; the repo is public.

const APP_ID = '1880800686386898';
const CONFIG_ID = '1196481663031292';              // "Instagram API (Unified Login)", Instagram Login Compatible
const GRAPH = 'https://graph.facebook.com/v21.0';
const REPO_RAW = 'https://raw.githubusercontent.com/nickdotname/ugc-factory/main/';
const HOLD_SECONDS = 7 * 24 * 3600;

const page = (title, body, status = 200) => new Response(
  `<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><title>${title}</title>
<style>body{font:17px/1.45 -apple-system,system-ui,sans-serif;max-width:30em;margin:3em auto;padding:0 1.2em;color:#111}
h1{font-size:1.4em}code{background:#f2f2f2;padding:.1em .3em;border-radius:4px}a.b{display:inline-block;background:#111;color:#fff;
padding:.7em 1.2em;border-radius:10px;text-decoration:none}</style><h1>${title}</h1>${body}`,
  { status, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store', 'referrer-policy': 'no-referrer' } });

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

async function getJSON(url, init) {
  const r = await fetch(url, init);
  let body = {};
  try { body = await r.json(); } catch (_) { /* not json */ }
  return { ok: r.ok, status: r.status, body };
}

function b64(buf) { return btoa(String.fromCharCode(...new Uint8Array(buf))); }

async function encryptForGitHub(payload) {
  const pem = await (await fetch(REPO_RAW + 'cqconnect/public.pem', { cf: { cacheTtl: 300 } })).text();
  const der = Uint8Array.from(atob(pem.replace(/-----[^-]+-----|\s/g, '')), (c) => c.charCodeAt(0));
  const rsa = await crypto.subtle.importKey('spki', der, { name: 'RSA-OAEP', hash: 'SHA-256' }, false, ['encrypt']);
  const aes = await crypto.subtle.generateKey({ name: 'AES-GCM', length: 256 }, true, ['encrypt']);
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const data = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, aes, new TextEncoder().encode(JSON.stringify(payload)));
  const key = await crypto.subtle.encrypt({ name: 'RSA-OAEP' }, rsa, await crypto.subtle.exportKey('raw', aes));
  return { key: b64(key), iv: b64(iv), data: b64(data) };
}

async function longLived(token, env) {
  // Facebook-format tokens (what Unified login gives) are exchanged with the app secret; Instagram-format ones
  // with ig_exchange_token. Either way, if the exchange is refused the token we have is kept as it is.
  const fb = await getJSON(`${GRAPH}/oauth/access_token?grant_type=fb_exchange_token&client_id=${APP_ID}`
    + `&client_secret=${encodeURIComponent(env.META_APP_SECRET)}&fb_exchange_token=${encodeURIComponent(token)}`);
  if (fb.ok && fb.body.access_token) return fb.body.access_token;
  const ig = await getJSON(`https://graph.instagram.com/access_token?grant_type=ig_exchange_token`
    + `&client_secret=${encodeURIComponent(env.META_APP_SECRET)}&access_token=${encodeURIComponent(token)}`);
  if (ig.ok && ig.body.access_token) return ig.body.access_token;
  return token;
}

export async function whoIs(token, expected = '', env = {}) {
  // The Instagram professional account behind the token: try the Instagram host, then the Facebook host.
  const a = await getJSON(`https://graph.instagram.com/v21.0/me?fields=user_id,username&access_token=${encodeURIComponent(token)}`);
  if (a.ok && a.body.username) return { ig_id: String(a.body.user_id || a.body.id), username: a.body.username, host: 'instagram' };
  const b = await getJSON(`${GRAPH}/me?fields=id,username,name&access_token=${encodeURIComponent(token)}`);
  if (b.ok && b.body.username) return { ig_id: String(b.body.id), username: b.body.username, host: 'facebook' };
  const c = await getJSON(`${GRAPH}/me/accounts?fields=instagram_business_account{id,username}&access_token=${encodeURIComponent(token)}`);
  const iba = c.ok && (c.body.data || []).map((p) => p.instagram_business_account).filter(Boolean);
  if (iba && iba.length === 1) return { ig_id: String(iba[0].id), username: iba[0].username, host: 'facebook-page' };
  // Allowed for a business portfolio (a page linked to a Facebook Page, 2026-12-30): the token belongs to the portfolio, not to the
  // account, so /me names nobody. Ask for the account the link was made for: the accounts the token lists, then our own list.
  if (!expected) return null;
  const ids = new Set((iba || []).map((x) => String(x.id)));
  const d = await getJSON(`${GRAPH}/debug_token?input_token=${encodeURIComponent(token)}&access_token=${encodeURIComponent(APP_ID + '|' + env.META_APP_SECRET)}`);
  for (const g of (d.ok && d.body.data?.granular_scopes) || []) if (g.scope.startsWith('instagram')) for (const id of g.target_ids || []) ids.add(String(id));
  const list = await (await fetch(REPO_RAW + 'accounts.yaml', { cf: { cacheTtl: 60 } })).text();
  for (const block of list.split(/\n  - name:/)) {
    if ((/\n    handle:\s*"?([\w.]+)/.exec(block) || [])[1]?.toLowerCase() !== expected.toLowerCase()) continue;
    const id = (/\n    channel_id:\s*"?(\d+)/.exec(block) || [])[1]; if (id) ids.add(id);
  }
  for (const id of [...ids].slice(0, 25)) {
    const e = await getJSON(`${GRAPH}/${id}?fields=id,username&access_token=${encodeURIComponent(token)}`);
    if (e.ok && e.body.username?.toLowerCase() === expected.toLowerCase()) return { ig_id: String(e.body.id), username: e.body.username, host: 'facebook-business' };
  }
  return null;
}

// The free plan allows 1,000 KV lists a day for the whole account and 100,000 reads, so the waiting items are also named
// in one key: when a list is refused, pickup reads that instead.
async function remember(id, env) {
  const ids = JSON.parse(await env.CONNECT_KV.get('waiting') || '[]');
  await env.CONNECT_KV.put('waiting', JSON.stringify([...ids.filter((x) => x !== id), id].slice(-60)), { expirationTtl: HOLD_SECONDS });
}

async function waiting(env) {
  const ids = new Set(JSON.parse(await env.CONNECT_KV.get('waiting') || '[]'));
  try { for (const k of (await env.CONNECT_KV.list({ prefix: 'item:' })).keys) ids.add(k.name.slice(5)); } catch (_) { /* the day's lists are used up */ }
  return [...ids];
}

async function hold(payload, env) {
  const proof = b64(crypto.getRandomValues(new Uint8Array(24)));
  const sealed = await encryptForGitHub({ ...payload, proof, at: new Date().toISOString() });
  const proofHash = b64(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(proof)));
  const id = crypto.randomUUID();
  await env.CONNECT_KV.put('item:' + id, JSON.stringify({ ...sealed, proofHash }), { expirationTtl: HOLD_SECONDS });
  await remember(id, env);
}

// Google's name for the app: public, it is in every sign-in link.
const YT_CLIENT_ID = '825180767024-4uh032uho7f26oeu2obcl336slgiphiq.apps.googleusercontent.com';
const YT_SCOPES = 'https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly';

async function ytChannels() {
  const r = await getJSON(REPO_RAW + 'cqconnect/youtube.json', { cf: { cacheTtl: 60 } });
  return r.ok && Array.isArray(r.body.channels) ? r.body.channels : [];
}

function ytLogin(env, origin, id) {
  const q = new URLSearchParams({ client_id: YT_CLIENT_ID, redirect_uri: `${origin}/connect/yt/callback`,
    response_type: 'code', scope: YT_SCOPES, access_type: 'offline', prompt: 'select_account consent', state: id });
  return 'https://accounts.google.com/o/oauth2/v2/auth?' + q;
}

async function ytCallback(url, env) {
  if (url.searchParams.get('error')) return page('Not connected', `<p>${esc(url.searchParams.get('error'))}</p>`, 400);
  const known = await ytChannels();
  const want = known.find((c) => c.id === url.searchParams.get('state'));
  if (!want) return page('Not connected', '<p>Open the list again and tap a channel there.</p>', 400);
  const ex = await getJSON('https://oauth2.googleapis.com/token', { method: 'POST', body: new URLSearchParams({
    code: url.searchParams.get('code') || '', client_id: YT_CLIENT_ID, client_secret: env.YT_CLIENT_SECRET,
    redirect_uri: `${url.origin}/connect/yt/callback`, grant_type: 'authorization_code' }) });
  if (!ex.ok || !ex.body.refresh_token) {
    return page('Not connected', `<p>Google gave no lasting permission (${esc(ex.body.error || ex.status)}). Tap the channel again.</p>`, 400);
  }
  if (!YT_SCOPES.split(' ').every((s) => String(ex.body.scope || '').split(' ').includes(s))) {
    return page('Tick both boxes', `<p>Google asks for two permissions and both are needed. Tap <b>${esc(want.name)}</b> again and tick both.</p>`, 400);
  }
  const me = await getJSON('https://www.googleapis.com/youtube/v3/channels?part=id,snippet&mine=true',
    { headers: { authorization: 'Bearer ' + ex.body.access_token } });
  const got = me.ok && (me.body.items || [])[0];
  if (!got) return page('Not connected', '<p>Google did not say which channel this is. Tap it again.</p>', 400);
  if (got.id !== want.id) {
    return page('Wrong channel', `<p>This button was for <b>${esc(want.name)}</b>, but you picked <b>${esc(got.snippet?.title)}</b>. `
      + `Nothing was kept.</p><p><a class="b" href="/connect/yt">Back to the list</a></p>`, 400);
  }
  await hold({ kind: 'youtube', token: ex.body.refresh_token, channel_id: got.id, title: got.snippet?.title || '',
    client_id: YT_CLIENT_ID, client_secret: env.YT_CLIENT_SECRET }, env);
  await env.CONNECT_KV.put('ytdone:' + got.id, '1');
  return page('Connected \u2713', `<p><b>${esc(want.name)}</b> is connected.</p><p><a class="b" href="/connect/yt">Next channel</a></p>`);
}

async function keep(token, expected, env) {
  const t = await longLived(token, env);
  const who = await whoIs(t, expected, env);
  if (!who) return page('Could not read the account', '<p>Meta gave a token, but it does not say which Instagram account it is for. Nothing was kept.</p>', 400);
  if (expected && who.username.toLowerCase() !== expected.toLowerCase()) {
    return page('Wrong account', `<p>This link was for <b>@${esc(expected)}</b>, but you allowed <b>@${esc(who.username)}</b>. Nothing was kept. `
      + `Open the link again and pick <b>@${esc(expected)}</b>.</p>`, 400);
  }
  const proof = b64(crypto.getRandomValues(new Uint8Array(24)));
  const id = crypto.randomUUID();
  const sealed = await encryptForGitHub({ token: t, username: who.username, ig_id: who.ig_id, host: who.host, proof, at: new Date().toISOString() });
  const proofHash = b64(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(proof)));
  await env.CONNECT_KV.put('item:' + id, JSON.stringify({ ...sealed, proofHash }), { expirationTtl: HOLD_SECONDS });
  await remember(id, env);
  return page('Connected ✓', `<p><b>@${esc(who.username)}</b> is connected. GitHub picks the token up within a few minutes and saves it; `
    + `nobody sees it. You can close this page.</p>`);
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname.replace(/\/+$/, '');
    const redirect = `${url.origin}/connect/callback`;

    if (path === '/connect/privacy') {
      return page('Privacy: Close Quarters Poster', `<p>Close Quarters Poster is the band Close Quarters' own tool. It uploads the band's own `
        + `videos to the band's own YouTube channels, and reads those channels' names, view counts, likes and comment counts. Only the `
        + `band uses it.</p><p>It uses YouTube API Services. By using it you agree to the `
        + `<a href="https://www.youtube.com/t/terms">YouTube Terms of Service</a>; Google's privacy policy is at `
        + `<a href="https://policies.google.com/privacy">policies.google.com/privacy</a>.</p>`
        + `<p>The permission Google gives us is stored encrypted and used only for those uploads and figures. We do not collect data `
        + `about viewers, and we do not sell or share anything. Access can be taken back at any time at `
        + `<a href="https://myaccount.google.com/permissions">myaccount.google.com/permissions</a>, which makes the stored permission useless.</p>`
        + `<p>Questions: message @close__quarters on Instagram.</p>`);
    }

    if (path === '/connect/yt') {
      if (!env.YT_CLIENT_SECRET) return page('Not ready yet', '<p>The Google login key is not set.</p>', 503);
      const rows = await Promise.all((await ytChannels()).map(async (c) => {
        const done = await env.CONNECT_KV.get('ytdone:' + c.id);
        return `<p>${done ? '\u2713 ' + esc(c.name) + ` <a href="${esc(ytLogin(env, url.origin, c.id))}">again</a>`
          : `<a class="b" href="${esc(ytLogin(env, url.origin, c.id))}">${esc(c.name)}</a>`}</p>`;
      }));
      return page('Connect YouTube', `<p>Tap a channel, pick the <b>same name</b> on Google's list, tick both boxes and tap Continue.</p>`
        + (rows.join('') || '<p>No channels are listed yet.</p>'));
    }
    if (path === '/connect/yt/callback') return ytCallback(url, env);

    if (path === '/connect') {
      const u = (url.searchParams.get('u') || '').replace(/^@/, '').trim();
      const state = b64(new TextEncoder().encode(JSON.stringify({ u, n: crypto.randomUUID() })));
      const login = `https://www.facebook.com/v21.0/dialog/oauth?client_id=${APP_ID}&config_id=${CONFIG_ID}`
        + `&redirect_uri=${encodeURIComponent(redirect)}&response_type=code&override_default_response_type=true&display=popup`
        + `&state=${encodeURIComponent(state)}`;
      if (url.searchParams.get('go') === '1') return Response.redirect(login, 302);
      return page(u ? `Connect @${esc(u)}` : 'Connect an Instagram account',
        `<p>You will be sent to Instagram/Meta. ${u ? `Pick <b>@${esc(u)}</b> and` : 'Pick the account and'} tap <b>Allow</b>. `
        + `The token goes straight from Meta into GitHub, encrypted; nobody has to copy anything.</p>`
        + `<p><a class="b" href="${esc(login)}">Continue to Instagram</a></p>`);
    }

    if (path === '/connect/callback') {
      let expected = '';
      try { expected = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(url.searchParams.get('state') || ''), (c) => c.charCodeAt(0)))).u || ''; } catch (_) { /* no state */ }
      if (url.searchParams.get('error')) return page('Not connected', `<p>${esc(url.searchParams.get('error_description') || url.searchParams.get('error'))}</p>`, 400);
      const code = url.searchParams.get('code');
      if (code) {
        const ex = await getJSON(`${GRAPH}/oauth/access_token?client_id=${APP_ID}&redirect_uri=${encodeURIComponent(redirect)}`
          + `&client_secret=${encodeURIComponent(env.META_APP_SECRET)}&code=${encodeURIComponent(code)}`);
        if (!ex.ok || !ex.body.access_token) return page('Not connected', `<p>Meta refused the code: ${esc(ex.body.error?.message || ex.status)}</p>`, 400);
        return keep(ex.body.access_token, expected, env);
      }
      // Some configurations return the token in the URL fragment, which never reaches a server: post it here.
      return page('Connecting…', `<p id="m">One moment…</p><script>
const h=new URLSearchParams(location.hash.slice(1));history.replaceState(null,'',location.pathname);
const t=h.get('long_lived_token')||h.get('access_token');
if(!t){document.getElementById('m').textContent='Meta sent nothing back. Open the connect link again.';}
else fetch('/connect/save',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({t,u:${JSON.stringify(expected)}})})
.then(r=>r.text()).then(x=>{document.open();document.write(x);document.close();});
</script>`);
    }

    if (path === '/connect/save' && request.method === 'POST') {
      const { t, u } = await request.json().catch(() => ({}));
      if (!t) return page('Not connected', '<p>No token arrived.</p>', 400);
      return keep(t, u, env);
    }

    if (path === '/connect/pickup' && request.method === 'GET') {
      const items = [];
      for (const id of await waiting(env)) {
        const v = await env.CONNECT_KV.get('item:' + id);
        if (v) { const { proofHash, ...sealed } = JSON.parse(v); items.push({ id, ...sealed }); }
      }
      return new Response(JSON.stringify({ items }), { headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });
    }

    const m = path.match(/^\/connect\/pickup\/([0-9a-f-]{36})$/);
    if (m && request.method === 'DELETE') {
      const v = await env.CONNECT_KV.get('item:' + m[1]);
      if (!v) return new Response('gone', { status: 404 });
      const proof = url.searchParams.get('proof') || '';
      const h = b64(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(proof)));
      if (h !== JSON.parse(v).proofHash) return new Response('no', { status: 403 });
      await env.CONNECT_KV.delete('item:' + m[1]);
      return new Response('deleted');
    }

    return new Response('not found', { status: 404 });
  },
};
