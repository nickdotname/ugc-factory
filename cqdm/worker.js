// Close Quarters comment-to-DM, for one Instagram page (rules.json says which). Cloudflare Worker "cq-dm".
//
// Somebody comments a word -> one private reply with a button -> they tap it -> if they follow the page they get the link,
// if not they are asked to follow and tap again (or, with `follow`, asked once to follow another page of ours). Words, texts and links: cqdm/rules.json, read from main (a merge is enough,
// no deploy). The page the link opens is served here too: cqdm/pages/<name>.json.
//
// Ported from the idea and the comment half of github.com/diwenne/openreply (MIT, Copyright its authors): signature check on
// the raw body, comment parsing, private reply by comment id. Our own: the follow check, the store, the poll.
//
// Two ways in: Meta's webhooks (seconds), and a look at the comments and messages every minute (cron) for whatever a webhook
// did not bring. Both go through one Durable Object, so one comment can never get two DMs. No KV: that allowance is spent
// by our other workers (traps.md, 2026-12-25).
//
// What is kept: the ids of comments answered (8 days), and for each person a DM went to, a keyed hash of their id with the
// rule they are at (7 days). No name, no text, no raw id. Logs and /status hold counts and error codes only.
//
// Bindings (scripts/cqdm_setup.py): DESK (Durable Object), secrets IG_TOKEN and META_APP_SECRET, BASE (this worker's address).

const GRAPH = 'https://graph.facebook.com/v25.0';
const REPO_RAW = 'https://raw.githubusercontent.com/nickdotname/ugc-factory/main/cqdm/';
const HOURLY_CAP = 200;                 // private replies an hour (Meta allows 750)
const PER_PERSON_HOUR = 12;             // answers to one person's taps an hour: enough for anybody, stops a loop
const MIN = 60e3, HOUR = 60 * MIN, DAY = 24 * HOUR;
const COMMENT_AGE = 7 * DAY - HOUR;            // Meta refuses a private reply to an older comment
const KEEP_COMMENT = 8 * DAY, KEEP_PERSON = 7 * DAY;
const WINDOW = DAY;                            // we may answer for 24 hours after their last tap or message
const TRIES = 3;

// ---------------------------------------------------------------- pure

const enc = new TextEncoder();
const hex = (b) => [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, '0')).join('');

export async function hmac(secret, data) {
  const key = await crypto.subtle.importKey('raw', enc.encode(secret), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return hex(await crypto.subtle.sign('HMAC', key, typeof data === 'string' ? enc.encode(data) : data));
}

export function same(a, b) {
  if (a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}

/** Meta's X-Hub-Signature-256 over the raw bytes. No secret, no header, wrong shape: false. */
export async function signed(raw, header, secret) {
  if (!secret || !header || !/^sha256=[0-9a-f]{64}$/i.test(header)) return false;
  return same(await hmac(secret, raw), header.slice(7).toLowerCase());
}

/** The handshake word: made from the app's secret, so there is no extra secret to keep. scripts/cqdm_setup.py makes the same one. */
export const verifyToken = async (secret) => (await hmac(secret, 'cq-dm verify')).slice(0, 40);

const words = (s) => String(s || '').replace(/@[\p{L}\p{N}_.]+/gu, ' ').normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase()
  .replace(/[^\p{L}\p{N}]+/gu, ' ').trim().split(' ').filter(Boolean);

/** The rule a comment asks for. The word has to be (nearly) the whole comment: "PIZZA!! pls", not "that pizza place looks real". */
export function matchRule(text, media, rules, at = Date.now(), posted) {
  const w = words(text);
  if (!w.length || w.length > 3) return null;
  return rules.find((r) => !(r.posts?.length && !media.some((m) => r.posts.includes(String(m)))) && at >= Date.parse(r.since)
    && !(r.posted && !(posted >= Date.parse(r.posted[0]) && posted < Date.parse(r.posted[1])))
    && r.words.some((k) => ` ${w.join(' ')} `.includes(` ${words(k).join(' ')} `))) || null;
}

/** Everything in a webhook body that concerns our page: comments, taps, typed messages. */
export function readEvents(body, igId) {
  const out = [];
  if (body?.object !== 'instagram') return out;
  for (const e of body.entry || []) {
    if (String(e.id) !== igId) continue;
    const changes = [...(e.changes || []), ...(e.field ? [e] : [])];      // Meta documents both shapes
    for (const c of changes) {
      if (c.field !== 'comments' || !c.value) continue;
      const v = c.value, id = v.comment_id || v.id;
      if (id) out.push({ kind: 'comment', id: String(id), text: v.text || '', from: v.from?.id && String(v.from.id), username: v.from?.username, media: [v.media?.id, v.media?.original_media_id].filter(Boolean).map(String), at: ms(e.time) });
    }
    for (const m of e.messaging || []) {
      const from = m.sender?.id && String(m.sender.id);
      if (!from || from === igId || m.message?.is_echo || m.message?.is_deleted) continue;
      if (m.postback) out.push({ kind: 'tap', from, payload: String(m.postback.payload || ''), text: m.postback.title || '', id: m.postback.mid || `${from}:${m.timestamp}`, at: ms(m.timestamp) });
      else if (m.message) out.push({ kind: 'message', from, payload: String(m.message.quick_reply?.payload || ''), text: m.message.text || '', id: m.message.mid || `${from}:${m.timestamp}`, at: ms(m.timestamp) });
    }
  }
  return out;
}

const ms = (t) => { const n = Number(t); return !n ? Date.now() : n < 1e11 ? n * 1000 : n; };      // seconds or milliseconds

/** A typed answer that means "go on": what the buttons say, or the word itself. Anything else is a conversation, and not ours. */
export function goesOn(text, rule) {
  const w = words(text), t = w.join(' ');
  if (!w.length || w.length > 6) return false;
  if (/\b(?:not|dont|don t|wont|won t|unfollow\w*|stop|no)\b/.test(t)) return false;
  return [rule.first_button, rule.not_yet_button].some((b) => words(b).join(' ') === t) || rule.words.some((k) => w.includes(words(k)[0]))
    || /\b(?:follow(?:ed|ing)?|done|send|sent|ready|ok|okay|yes|yep|yeah|prompts?)\b/.test(t);
}

/** Every page of ours that answers comments: the first one of the file, then `more`, each with its own rules, key and switch. */
export function pagesOf(f) { const { more, ...first } = f; return [{ key: 'IG_TOKEN', ...first }, ...(more || []).map((m) => ({ testers: f.testers, ...m }))]; }

/** What is wrong with a rules file, or ''. The tests run it on the real one; the worker keeps the last good copy when it fails. */
export function badRules(f) {
  for (const m of f?.more || []) { const bad = badRules({ testers: f.testers, ...m }); if (bad || !/^[A-Z_]+_TOKEN$/.test(m.key || '')) return `${m.account}: ${bad || 'key'}`; }
  if (!/^\d+$/.test(f?.ig_id || '') || !['off', 'test', 'on'].includes(f.mode) || !Array.isArray(f.rules)) return 'ig_id, mode or rules';
  if (f.mode === 'test' && !f.testers?.length) return 'test needs testers';
  const ids = new Set(), seen = new Set();
  for (const r of f.rules) {
    if (!/^[a-z0-9-]{1,40}$/.test(r.id || '') || ids.has(r.id)) return `id ${r.id}`;
    ids.add(r.id);
    if (!r.words?.length || r.words.some((k) => !words(k).length || words(k).length > 2)) return `${r.id}: a word is one word, or two`;
    for (const k of r.words) { const key = words(k).join(' '); if (!r.posts?.length && !r.posted && seen.has(key)) return `${r.id}: ${k} is taken`; if (!r.posts?.length && !r.posted) seen.add(key); }
    if (!Date.parse(r.since)) return `${r.id}: since`;                     // without it an old comment could get a DM
    for (const k of r.direct ? ['first'] : ['first', 'not_yet', 'done']) if (!r[k] || r[k].length > 640) return `${r.id}: ${k}`;
    for (const k of r.direct ? ['first_button'] : ['first_button', 'not_yet_button', 'done_button']) if (!r[k] || r[k].length > 20) return `${r.id}: ${k} (20 characters at most)`;
    if (r.follow !== undefined && !/^[a-z0-9._]{1,19}$/.test(r.follow)) return `${r.id}: follow`;
    if (r.posted !== undefined && !(r.posted.length === 2 && Date.parse(r.posted[0]) < Date.parse(r.posted[1]))) return `${r.id}: posted`;
    if (r.direct && (r.follow || r.via)) return `${r.id}: direct asks for nothing`;
    if (r.via !== undefined && (!/^[a-z0-9._]{1,19}$/.test(r.via.handle || '') || !/^\d+$/.test(r.via.ig_id || '') || r.follow)) return `${r.id}: via`;
    if (!/^(\/[a-z0-9-]+|https:\/\/\S+)$/.test(r.link || '')) return `${r.id}: link`;
  }
  return '';
}

const tapButton = (title, payload) => ({ type: 'postback', title, payload });
const linkButton = (title, url) => ({ type: 'web_url', title, url });
const card = (text, ...buttons) => ({ attachment: { type: 'template', payload: { template_type: 'button', text, buttons } } });

// ---------------------------------------------------------------- Meta

class Refused extends Error {
  constructor(status, e) { super(`refused ${e?.code ?? status}`); this.code = e?.code ?? status; this.sub = e?.error_subcode; this.status = status; }
  get later() { return this.status >= 500 || this.status === 429 || [1, 2, 4, 17, 32, 613].includes(this.code); }
  get label() { return this.sub ? `${this.code}/${this.sub}` : String(this.code); }
}

async function graph(env, path, body, token = env.IG_TOKEN) {
  let r, d = {};
  try {
    r = await fetch(`${GRAPH}/${path}`, { method: body ? 'POST' : 'GET', body: body && JSON.stringify(body), signal: AbortSignal.timeout(15000),
      headers: { authorization: `Bearer ${token}`, 'content-type': 'application/json' } });
  } catch (_) { throw new Refused(599, { code: 599 }); }
  try { d = await r.json(); } catch (_) { /* not json */ }
  if (!r.ok || d.error) throw new Refused(r.status, d.error);
  return d;
}

// ---------------------------------------------------------------- the game's downloads a day, from its own repository

const GAME = 'djc8582/last-crumb', GH = 'https://token.actions.githubusercontent.com';
const unb64 = (s) => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0));

/** Is this GitHub's own word that a job on the game's main branch is calling? No shared password: GitHub signs, we check. */
export async function fromGame(auth, now = Date.now()) {
  try {
    const [h, b, sig] = String(auth || '').replace(/^Bearer /, '').split('.'), head = JSON.parse(atob(h.replace(/-/g, '+').replace(/_/g, '/'))), c = JSON.parse(new TextDecoder().decode(unb64(b)));
    if (head.alg !== 'RS256' || c.iss !== GH || c.aud !== 'cq-downloads' || c.repository !== GAME || c.ref !== 'refs/heads/main' || !(c.exp * 1000 > now)) return false;
    const r = await fetch(`${GH}/.well-known/jwks`, { signal: AbortSignal.timeout(10000) }), jwk = (await r.json()).keys.find((k) => k.kid === head.kid && k.kty === 'RSA');
    if (!jwk) return false;
    const key = await crypto.subtle.importKey('jwk', { kty: 'RSA', n: jwk.n, e: jwk.e }, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
    return await crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, unb64(sig), new TextEncoder().encode(`${h}.${b}`));
  } catch (_) { return false; }
}

/** { "2027-01-01": 3 } and nothing else, or null. */
export function goodDays(d) {
  const e = d && typeof d === 'object' && !Array.isArray(d) ? Object.entries(d) : [];
  return e.length && e.length <= 60 && e.every(([k, v]) => /^20\d\d-\d\d-\d\d$/.test(k) && Number.isInteger(v) && v >= 0 && v < 1e7) ? Object.fromEntries(e) : null;
}

// ---------------------------------------------------------------- the desk: one Durable Object does everything in turn

export class Desk {
  static CAP = HOURLY_CAP;

  constructor(state, env) { this.s = state.storage; this.env = env; this.busy = new Set(); this.now = () => Date.now(); }

  async fetch(req) {
    const path = new URL(req.url).pathname;
    if (path === '/events') { await this.events(await req.json(), 'webhook'); return new Response('ok'); }
    if (path === '/poll') { await this.poll(); return new Response('ok'); }
    if (path === '/downloads') { await this.put('downloads', { ...(await this.get('downloads')), ...(await req.json()) }, 400 * DAY); return new Response('ok'); }
    if (path === '/status') return Response.json(await this.status());
    return new Response('no', { status: 404 });
  }

  // ---- store: every entry has a time to go
  async get(k) { const v = await this.s.get(k); return v && v.exp > this.now() ? v.v : undefined; }
  put(k, v, keep) { return this.s.put(k, { v, exp: this.now() + keep }); }
  async count(name, by = 1) {
    const k = 'n:' + new Date(this.now()).toISOString().slice(0, 10), v = (await this.get(k)) || {};
    v[name] = (v[name] || 0) + by; await this.put(k, v, 30 * DAY);
  }
  who(id) { return hmac(this.env.META_APP_SECRET, 'person ' + id).then((h) => 'p:' + h.slice(0, 32)); }

  async purge() {
    if (await this.get('purged')) return;
    await this.put('purged', 1, HOUR);
    let after;
    for (;;) {
      const page = await this.s.list({ limit: 500, ...(after ? { startAfter: after } : {}) });
      if (!page.size) return;
      const old = [...page].filter(([, v]) => !(v.exp > this.now())).map(([k]) => k);
      for (let i = 0; i < old.length; i += 128) await this.s.delete(old.slice(i, i + 128));
      after = [...page.keys()].pop();
    }
  }

  async rules() {
    if (this.file && this.now() - this.fileAt < MIN) return this.file;
    try {
      const r = await fetch(REPO_RAW + 'rules.json', { cf: { cacheTtl: 60 } }), f = r.ok ? await r.json() : null;
      if (f && !badRules(f)) { if (JSON.stringify(f) !== JSON.stringify(this.file)) await this.put('rules', f, 3650 * DAY); this.file = f; }
      else await this.count('rules unreadable');
    } catch (_) { await this.count('rules unreadable'); }
    this.file ||= await this.get('rules'); this.fileAt = this.now();
    return this.file || { mode: 'off', ig_id: '', rules: [], testers: [] };
  }

  // ---- what comes in
  async events(body, via) {
    const f = await this.rules();
    for (const g of pagesOf(f)) await this.eventsOf(g, body, via);
  }

  async eventsOf(f, body, via) {
    for (const e of readEvents(body, f.ig_id)) {
      await this.put('seen:' + (e.kind === 'comment' ? 'comment' : 'message'), this.now(), 30 * DAY);
      try {
        if (e.kind === 'comment') await this.comment(f, e, via);
        else await this.answer(f, e, via);
      } catch (x) { await this.count('error ' + (x.label || x.name)); }
    }
    for (const pg of this.seconds(f)) for (const e of readEvents(body, pg.ig_id)) {
      if (e.kind === 'comment') continue;
      await this.put('seen:message2', this.now(), 30 * DAY);
      try { await this.answer(f, e, via, pg); } catch (x) { await this.count('error ' + (x.label || x.name)); }
    }
  }

  // ---- `via`: another page of ours sends the link (2026-12-30, Dylan: "have close quarters dm them"). Meta lets only the page that was commented on
  // write first, so our DM opens a chat with the other page; they text it the word, and that page can really see whether they follow it.
  seconds(f) { const m = new Map(); for (const r of f.rules) if (r.via) m.set(r.via.ig_id, { ...r.via, second: true }); return [...m.values()]; }
  tag(pg) { return !pg?.key || pg.key === 'IG_TOKEN' ? '' : ':' + pg.key; }                      // the first page keeps the names it always had
  token(pg) { return pg?.second ? this.env.CQ_TOKEN : this.env[pg?.key || 'IG_TOKEN']; }

  /** Can the other page read and answer its chats right now? If not, a `via` rule is passed over and the next one with the word answers. */
  async ready(via) {
    if (!this.env.CQ_TOKEN) return false;
    const had = await this.get('ready:' + via.ig_id);
    if (had !== undefined) return had;
    let ok = true;
    try { await graph(this.env, `${via.ig_id}/conversations?platform=instagram&fields=id&limit=1`, null, this.env.CQ_TOKEN); } catch (x) { ok = false; await this.count('second page not ready ' + x.label); }
    await this.put('ready:' + via.ig_id, ok, ok ? HOUR : 5 * MIN); return ok;
  }

  async rulesFor(f, e) {
    const plain = f.rules.map(({ posted, ...r }) => r);
    if (!f.rules.some((r) => r.posted || r.via) || !matchRule(e.text, e.media, plain, e.at)) return { rules: f.rules };
    let at; const id = e.media[0];
    if (id) { at = await this.get('m:' + id); if (!at) try { at = Date.parse((await graph(this.env, `${id}?fields=timestamp`, null, this.token(f))).timestamp); if (at) await this.put('m:' + id, at, KEEP_COMMENT); } catch (x) { await this.count('post time unknown ' + x.label); } }
    const rules = []; for (const r of f.rules) if (!r.via || await this.ready(r.via)) rules.push(r);
    return { rules, at };
  }

  /** One comment: at most one private reply, ever. */
  async comment(f, e, via) {
    if (f.mode === 'off' || e.from === f.ig_id) return 'ours or off';
    const now = this.now();
    if (now - e.at > COMMENT_AGE) return 'old';
    const known = await this.rulesFor(f, e), rule = matchRule(e.text, e.media, known.rules, e.at, known.at);
    if (!rule) return 'no word';
    if (f.mode === 'test' && !f.testers.includes(String(e.username || '').toLowerCase())) { if (!e.username) await this.count('no username'); return 'not a tester'; }
    const key = 'c:' + e.id;
    if (this.busy.has(key)) return 'again';
    this.busy.add(key);
    try {
      const had = await this.get(key);
      if (had && !(had.later && had.tries < TRIES)) return 'again';
      if (await this.get('token dead' + this.tag(f))) { return 'token'; }
      const sends = ((await this.get('sends')) || []).filter((t) => now - t < HOUR);
      if (sends.length >= HOURLY_CAP) { await this.count('over the cap'); return 'cap'; }          // unclaimed: the poll takes it later
      await this.put('sends', [...sends, now], HOUR);
      await this.put(key, { tries: (had?.tries || 0) + 1 }, KEEP_COMMENT);                          // claimed before anything is sent
      const to = { comment_id: e.id };
      let sent;
      try {
        try { sent = await this.send(f, to, this.opening(rule)); }
        catch (x) {                                                                                 // no button in a private reply? then words
          if (x.code !== 100) throw x;
          sent = await this.send(f, to, { text: rule.direct ? `${rule.first} ${this.address(rule)}` : rule.via ? `${rule.first} https://ig.me/m/${rule.via.handle}` : `${rule.first}. reply "${rule.first_button}" and they're yours` }); await this.count('sent without a button');
        }
      } catch (x) {
        await this.put(key, { tries: (had?.tries || 0) + 1, later: x.later || x.code === 190 }, KEEP_COMMENT);
        await this.count('dm refused ' + x.label); return 'refused';
      }
      if (rule.direct) { await this.count('dm sent'); await this.count('sent ' + rule.id); await this.count('delivered'); await this.count('dm by ' + via); return 'sent'; }      // the link was in it: nothing to wait for, nobody kept
      if (sent.recipient_id) await this.put(await this.who(sent.recipient_id), { rule: rule.id, at: 0, n: [] }, KEEP_PERSON);
      await this.put('waiting' + this.tag(f), this.now(), WINDOW); if (rule.via) { await this.put('waiting2', this.now(), WINDOW); await this.count('dm sent, via'); }
      await this.count('dm sent'); await this.count('dm by ' + via); await this.count('dm seconds', Math.max(0, Math.round((this.now() - e.at) / 1000)));
      return 'sent';
    } finally { this.busy.delete(key); }
  }

  address(rule) { return rule.link.startsWith('/') ? this.env.BASE + rule.link : rule.link; }

  /** `direct` (an app, 2026-12-30): the link itself, no follow asked. */
  opening(rule) { return card(rule.first, rule.direct ? linkButton(rule.first_button, this.address(rule)) : rule.via ? linkButton(rule.first_button, `https://ig.me/m/${rule.via.handle}?ref=${rule.id}`) : tapButton(rule.first_button, 'SEND:' + rule.id)); }

  /** A tap on one of our buttons, or somebody we wrote to typing instead. */
  async answer(f, e, via, pg = { ig_id: f.ig_id, key: f.key }) {
    if (f.mode === 'off') return 'off';
    const [, id] = /^(?:SEND|CHECK):([a-z0-9-]+)$/.exec(e.payload) || [];
    const key = await this.who((pg.second ? '2 ' : '') + e.from);
    if (this.busy.has(key)) return 'again';
    this.busy.add(key);
    try {
      const p = await this.get(key), now = this.now();
      if (!id && f.rules.every((r) => r.direct)) return 'not ours';
      const mine = pg.second ? f.rules.filter((r) => r.via?.ig_id === pg.ig_id) : f.rules, word = pg.second && !id ? matchRule(e.text, [], mine.map(({ posted, posts, since, ...r }) => ({ ...r, since: '2020-01-01' }))) : null;
      const rule = mine.find((r) => r.id === (id || word?.id || p?.rule));
      if (!rule || (!id && !word && (!p || !goesOn(e.text, rule)))) return 'not ours';          // on the band's page this is everybody's normal chat: left alone, nothing kept
      if (pg.second && f.mode === 'test') {
        const who = await graph(this.env, `${e.from}?fields=username`, null, this.token(pg)).catch(() => ({}));
        if (!f.testers.includes(String(who.username || '').toLowerCase())) return 'not a tester';
      }
      if (p && e.at <= p.at) return 'again';                                    // redelivered, or already answered by the other way in
      if (now - e.at > WINDOW - 5 * MIN) return 'too late';
      const n = (p?.n || []).filter((t) => now - t < HOUR);
      if (n.length >= PER_PERSON_HOUR) return 'enough';
      const next = { rule: rule.id, at: Math.max(e.at, now), n: [...n, now], asked: p?.asked, told: p?.rule === rule.id && p?.told };
      await this.put(key, next, KEEP_PERSON);                                   // claimed before anything is sent
      await this.put(pg.second ? 'waiting2' : 'waiting' + this.tag(pg), now, WINDOW);
      try { return await this.reply(f, e, rule, key, next, via, pg); }
      catch (x) {
        await this.count('answer refused ' + x.label);
        if (x.later) await this.put(key, { ...next, at: p?.at || 0 }, KEEP_PERSON);      // the poll tries again
        return 'refused';
      }
    } finally { this.busy.delete(key); }
  }

  async reply(f, e, rule, key, next, via, pg) {
    const to = { id: e.from };
    await this.count((pg.second ? 'second page: tap by ' : 'tap by ') + via);
    if (rule.via && !pg.second) { await this.send(pg, to, this.opening(rule)); return 'pointed on'; }       // they answered here: the way over, once more
    // `follow`: another page of ours to follow (2026-12-29, Dylan: Close Quarters, not the prompt page). Meta only says who follows
    // the page that writes, so this one is asked for once and then taken on their word: the next tap gets the link.
    if (rule.follow) {
      if (!next.told) {
        await this.send(pg, to, card(rule.not_yet, linkButton('@' + rule.follow, `https://www.instagram.com/${rule.follow}/`), tapButton(rule.not_yet_button, 'CHECK:' + rule.id)));
        await this.put(key, { ...next, told: true }, KEEP_PERSON); await this.count('asked to follow'); return 'asked to follow';
      }
      return this.hand(f, e, rule, to, pg);
    }
    const follows = await this.follows(e.from, pg);
    if (follows === 'ask' && !next.asked) {                                     // Meta wants a typed word before it says who follows
      await this.send(pg, to, { text: 'one more thing. type "done" here and i\'ll send them' });
      await this.put(key, { ...next, asked: true }, KEEP_PERSON); await this.count('asked to type'); return 'asked';
    }
    if (follows === false) {
      await this.send(pg, to, card(rule.not_yet, ...(pg.second ? [linkButton('@' + pg.handle, `https://www.instagram.com/${pg.handle}/`)] : []), tapButton(rule.not_yet_button, 'CHECK:' + rule.id)));
      await this.count(pg.second ? 'second page: not following' : 'not following'); return 'not following';
    }
    if (follows !== true) await this.count('follow unknown, sent anyway');      // never keep a follower out because Meta did not answer
    return this.hand(f, e, rule, to, pg);
  }

  async hand(f, e, rule, to, pg) {
    const url = rule.link.startsWith('/') ? this.env.BASE + rule.link : rule.link;
    await this.send(pg, to, card(rule.done, linkButton(rule.done_button, url)));
    await this.count(pg.second ? 'second page: delivered' : 'delivered'); await this.count('tap seconds', Math.max(0, Math.round((this.now() - e.at) / 1000)));
    return 'delivered';
  }

  /** true, false, 'ask' (Meta: they have to write first) or undefined (no answer). */
  async follows(id, pg) {
    for (let k = 0; k < 2; k++) {
      try { const d = await graph(this.env, `${id}?fields=is_user_follow_business`, null, this.token(pg)); return typeof d.is_user_follow_business === 'boolean' ? d.is_user_follow_business : undefined; }
      catch (x) { if (x.code === 230) return 'ask'; if (!x.later) { await this.count('follow refused ' + x.label); return undefined; } }
    }
    return undefined;
  }

  async send(pg, recipient, message) {
    try { return await graph(this.env, `${pg.ig_id}/messages`, { recipient, message }, this.token(pg)); }
    catch (x) { if (x.code === 190 && !pg.second) await this.put('token dead' + this.tag(pg), 1, 10 * MIN); throw x; }
  }

  // ---- the look every minute, for what no webhook brought
  async poll() {
    await this.purge();
    const f = await this.rules();
    for (const g of pagesOf(f)) await this.pollOf(g, this.now());
  }

  async pollOf(f, now) {
    if (f.mode === 'off' || !f.rules.length || !this.token(f)) return;
    // Once webhooks are seen to arrive, a look every 5 minutes is enough (it also finds comments edited into the word).
    const slow = async (kind) => now - ((await this.get('seen:' + kind)) || 0) < 7 * DAY && Math.floor(now / MIN) % 5 !== 0;
    await this.put('polled', now, 30 * DAY);
    for (const [what, kind] of [['comments', 'comment'], ['chats', 'message']]) {
      if (await slow(kind)) continue;
      try { await this[what](f, now); } catch (x) { await this.count(`${what} not read ` + (x.label || x.name)); }
    }
    if (await this.get('waiting2') && !(await slow('message2'))) for (const pg of this.seconds(f)) if (await this.ready(pg)) try { await this.chats(f, now, pg); } catch (x) { await this.count('second page: chats not read ' + (x.label || x.name)); }
  }

  async comments(f, now) {
    const list = await graph(this.env, `${f.ig_id}/media?fields=id,timestamp,comments_count&limit=50`, null, this.token(f));
    const ids = new Set((list.data || []).filter((m) => m.comments_count !== 0 && now - Date.parse(m.timestamp) < 60 * DAY).map((m) => String(m.id)).slice(0, 12));
    for (const r of f.rules) for (const id of (r.posts || []).slice(0, 5)) ids.add(String(id));
    for (const media of ids) {
      let next = `${media}/comments?fields=id,text,timestamp,username,from&limit=50`;
      for (let page = 0; next && page < 10; page++) {
        const d = await graph(this.env, next, null, this.token(f)), rows = d.data || [];
        for (const c of rows) await this.comment(f, { id: String(c.id), text: c.text || '', from: c.from?.id && String(c.from.id), username: c.username || c.from?.username, media: [media], at: Date.parse(c.timestamp) || 0 }, 'poll');
        const after = d.paging?.cursors?.after;
        next = d.paging?.next && after && `${media}/comments?fields=id,text,timestamp,username,from&limit=50&after=${encodeURIComponent(after)}`;
      }
    }
  }

  /** Taps and typed answers read from the page's conversations. Only while a DM is waiting for an answer, so usually this asks nothing. */
  async chats(f, now, pg = { ig_id: f.ig_id, key: f.key }) {
    if (!pg.second && !(await this.get('waiting' + this.tag(pg)))) return;
    const d = await graph(this.env, `${pg.ig_id}/conversations?platform=instagram&fields=updated_time,messages.limit(3){id,created_time,from,message}&limit=25`, null, this.token(pg));
    for (const c of d.data || []) {
      if (now - Date.parse(c.updated_time) > HOUR) continue;
      const m = (c.messages?.data || [])[0];                                    // newest first: when ours is the newest, nobody is waiting
      if (!m?.from?.id || String(m.from.id) === pg.ig_id) continue;
      await this.answer(f, { from: String(m.from.id), payload: '', text: m.message || '', id: m.id, at: Date.parse(m.created_time) }, 'poll', pg);
    }
  }

  /** Counts only. An "x seconds" is a sum: divide by how many. */
  async status() {
    const f = await this.rules(), days = {}, iso = async (k) => { const t = await this.get(k); return t ? new Date(t).toISOString() : null; };
    for (const [k, v] of await this.s.list({ prefix: 'n:' })) days[k.slice(2)] = v.v;
    return { mode: f.mode, more: (f.more || []).map((m) => `${m.account} ${m.mode}${this.env[m.key] ? '' : ', no key'}`), rules: f.rules.map((r) => r.id), comment_webhook: await iso('seen:comment'), message_webhook: await iso('seen:message'), last_look: await iso('polled'), second_page_ready: await Promise.all(this.seconds(f).map((p) => this.ready(p))), token_refused: !!(await this.get('token dead')), days, downloads: (await this.get('downloads')) || {} };
  }
}

// ---------------------------------------------------------------- the page the link opens

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

export function promptsPage(p, code = '') {
  const steps = p.code ? `<li><h2>${esc(p.code.name)}</h2><p class="n">save it as ${esc(p.code.name)}, then run: ${esc(p.code.run)}</p>
<div class="q"><button type="button" data-c="code">copy the code</button><pre id="code" tabindex="0">${esc(code)}</pre></div></li>` : p.prompts.map((x, i) => `<li><h2><span>${i + 1}</span>${esc(x.term)}</h2>${x.note ? `<p class="n">${esc(x.note)}</p>` : ''}
<div class="q"><p id="p${i}">${esc(x.prompt)}</p><button type="button" data-c="p${i}">copy</button></div></li>`).join('\n');
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(p.title)}</title><meta name="description" content="${esc(p.intro)}"><meta name="robots" content="noindex">
<style>
:root{color-scheme:dark;--bg:#0c0c0f;--ink:#f2f2f2;--dim:#a9a9b3;--line:#2b2b34;--hot:#ffb14a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 -apple-system,BlinkMacSystemFont,"Helvetica Neue",Arial,sans-serif;-webkit-text-size-adjust:100%}
main{max-width:640px;margin:0 auto;padding:36px 20px 130px}
h1{font-size:clamp(30px,8vw,44px);line-height:1.08;letter-spacing:-.02em;margin:0 0 12px;text-wrap:balance}
.i{color:var(--dim);margin:0 0 34px}
ol{list-style:none;margin:0;padding:0}
li{padding:24px 0;border-top:1px solid var(--line)}
h2{font-size:20px;margin:0 0 4px;display:flex;gap:12px;align-items:baseline}
h2 span{color:var(--hot);font-variant-numeric:tabular-nums}
.n{color:var(--dim);margin:0 0 12px;font-size:15px}
.q{background:#16161b;border-radius:10px;padding:16px;margin-top:12px}
.q p{margin:0 0 14px;font:15px/1.55 ui-monospace,SFMono-Regular,Menlo,monospace;overflow-wrap:anywhere;white-space:pre-wrap}
.q pre{margin:14px 0 0;font:13px/1.5 ui-monospace,SFMono-Regular,Menlo,monospace;overflow-x:auto;-webkit-overflow-scrolling:touch}
button{font-family:inherit;font-size:16px;font-weight:600;line-height:1;color:var(--ink);background:none;border:1px solid #4a4a56;border-radius:999px;min-height:44px;padding:0 20px;cursor:pointer}
button:focus-visible,a:focus-visible{outline:2px solid var(--hot);outline-offset:3px}
button.ok{border-color:var(--hot);color:var(--hot)}
.s{position:fixed;inset:auto 0 0;background:#16161b;border-top:1px solid var(--line);padding:12px 20px calc(12px + env(safe-area-inset-bottom))}
.s div{max-width:600px;margin:0 auto;display:flex;align-items:center;gap:14px}
.s p{margin:0;flex:1;min-width:0;line-height:1.3;font-size:15px}
.s a{color:var(--dim)}
#play{background:var(--hot);border-color:var(--hot);color:#16110a;flex:none;min-width:88px}
</style></head><body><main>
<h1>${esc(p.title)}</h1><p class="i">${esc(p.intro)}</p>
<ol>${steps}</ol>
</main>
<div class="s"><div><button type="button" id="play" aria-label="play ${esc(p.song.title)}">play</button>
<p>${esc(p.song.title)}<br><a href="https://www.closequarters.vip/?ref=${esc(p.ref || 'him')}">EDUCATION by Close Quarters</a></p></div></div>
<audio id="a" preload="none" src="/song/${esc(p.song.file)}"></audio>
<script>
const a=document.getElementById('a'),b=document.getElementById('play');
b.onclick=()=>{a.paused?a.play().catch(()=>{b.textContent='play'}):a.pause()};
a.onplay=()=>b.textContent='pause';a.onpause=a.onended=()=>b.textContent='play';
document.addEventListener('click',async e=>{const c=e.target.dataset&&e.target.dataset.c;if(!c)return;const n=document.getElementById(c);let ok=true;
try{await navigator.clipboard.writeText(n.textContent)}catch(_){const r=document.createRange();r.selectNodeContents(n);const s=getSelection();s.removeAllRanges();s.addRange(r);ok=document.execCommand('copy')}
const was=e.target.textContent;e.target.textContent=ok?'copied':'press and hold to copy';e.target.classList.toggle('ok',ok);setTimeout(()=>{e.target.textContent=/^copy/.test(was)?was:'copy';e.target.classList.remove('ok')},1800)});
</script></body></html>`;
}

async function song(file, request) {
  const range = request.headers.get('range');                                    // Safari plays nothing without ranges
  const r = await fetch(REPO_RAW + 'pages/' + file, { headers: range ? { range } : {} });
  if (!r.ok) return new Response('not found', { status: 404 });
  const h = new Headers({ 'content-type': 'audio/mp4', 'accept-ranges': 'bytes', 'cache-control': 'public, max-age=86400' });
  for (const k of ['content-length', 'content-range']) if (r.headers.get(k)) h.set(k, r.headers.get(k));
  return new Response(r.body, { status: r.status, headers: h });
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url), path = url.pathname.replace(/\/+$/, '');
    const desk = () => env.DESK.get(env.DESK.idFromName('desk'));

    if (path === '/webhook') {
      if (!env.META_APP_SECRET) return new Response('not configured', { status: 500 });
      if (request.method === 'GET') {
        const q = url.searchParams, ok = q.get('hub.mode') === 'subscribe' && same(q.get('hub.verify_token') || '', await verifyToken(env.META_APP_SECRET));
        return ok ? new Response(q.get('hub.challenge') || '', { headers: { 'content-type': 'text/plain' } }) : new Response('no', { status: 403 });
      }
      if (request.method !== 'POST') return new Response('no', { status: 405 });
      const raw = await request.arrayBuffer();
      if (!(await signed(raw, request.headers.get('x-hub-signature-256'), env.META_APP_SECRET))) return new Response('no', { status: 401 });
      let body;
      try { body = JSON.parse(new TextDecoder().decode(raw)); } catch (_) { return new Response('no', { status: 400 }); }
      ctx.waitUntil(desk().fetch('https://desk/events', { method: 'POST', body: JSON.stringify(body) }));       // answer Meta at once
      return new Response('ok');
    }
    if (path === '/downloads' && request.method === 'POST') {
      if (!(await fromGame(request.headers.get('authorization')))) return new Response('no', { status: 401 });
      const text = await request.text(); let days = null;
      try { days = text.length < 5000 ? goodDays(JSON.parse(text).days) : null; } catch (_) { /* not json */ }
      return days ? desk().fetch('https://desk/downloads', { method: 'POST', body: JSON.stringify(days) }) : new Response('no', { status: 400 });
    }
    if (request.method !== 'GET' && request.method !== 'HEAD') return new Response('no', { status: 405 });
    if (path === '/status') return desk().fetch('https://desk/status');

    let m = path.match(/^\/song\/([a-z0-9-]+\.m4a)$/);
    if (m) return song(m[1], request);
    m = path.match(/^\/([a-z0-9-]{1,40})$/);
    if (m) {
      const r = await fetch(`${REPO_RAW}pages/${m[1]}.json`, { cf: { cacheTtl: 60 } });
      if (r.ok) {
        const p = await r.json(); let code = '';
        if (p.code) { const c = await fetch(`${REPO_RAW}code/${p.code.file}`, { cf: { cacheTtl: 60 } }); if (!c.ok) return new Response('try again in a minute', { status: 503 }); code = await c.text(); }
        return new Response(promptsPage(p, code), { headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'public, max-age=60', 'x-content-type-options': 'nosniff' } });
      }
    }
    return new Response('not found', { status: 404 });
  },
  async scheduled(event, env, ctx) { ctx.waitUntil(env.DESK.get(env.DESK.idFromName('desk')).fetch('https://desk/poll')); },
};
