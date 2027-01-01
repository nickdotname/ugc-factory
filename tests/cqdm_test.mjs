// The comment-to-DM worker against a pretend Meta. No network, nobody gets anything.  node --test tests/cqdm_test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { createHmac, createSign, generateKeyPairSync } from 'node:crypto';
import { readFileSync } from 'node:fs';
import worker, * as all from '../cqdm/worker.js';
import { Desk, badRules, fromGame, goesOn, goodDays, matchRule, promptsPage, readEvents, signed, verifyToken } from '../cqdm/worker.js';

const shipped = JSON.parse(readFileSync(new URL('../cqdm/rules.json', import.meta.url)));
const file = shipped;
const PAGE = file.ig_id, SECRET = 'not-a-real-secret', T0 = Date.parse('2027-01-05T12:00:00Z');
const plain = file.rules.find((r) => r.id === 'pizza'), over = file.rules.find((r) => r.via), CQ = over.via.ig_id;
const { follow: _, ...own } = plain;                  // the check on our own page; the real rule asks for Close Quarters (its own test below)
const live = { ...file, mode: 'on', rules: [own] }, rule = own;

function store() {
  const m = new Map();
  return { m, get: async (k) => structuredClone(m.get(k)), put: async (k, v) => { m.set(k, structuredClone(v)); },
    delete: async (ks) => { for (const k of [].concat(ks)) m.delete(k); },
    list: async ({ prefix = '', startAfter = '', limit = 1e9 } = {}) => new Map([...m].filter(([k]) => k.startsWith(prefix) && k > startAfter).sort(([a], [b]) => (a < b ? -1 : 1)).slice(0, limit)) };
}

/** A desk and a pretend Graph. `follows` is what Meta says about the person; `refuse(path, body)` may return an error. */
function desk(o = {}) {
  const sent = [], g = { follows: false, refuse: () => null, reads: {}, ...o }, s = store();
  const d = new Desk({ storage: s }, { IG_TOKEN: 'tok', CQ_TOKEN: o.cq, META_APP_SECRET: SECRET, BASE: 'https://prompts.example' });
  g.now = T0; d.now = () => g.now;
  globalThis.fetch = async (url, init = {}) => {
    const u = String(url), ok = (b) => new Response(JSON.stringify(b)), no = (e) => new Response(JSON.stringify({ error: e }), { status: 400 });
    if (u.endsWith('rules.json')) return ok(g.file || live);
    const path = u.replace('https://graph.facebook.com/v25.0/', ''), body = init.body && JSON.parse(init.body);
    assert.equal(init.headers.authorization, path.startsWith(CQ) || /^Q\d/.test(path) ? 'Bearer cqtok' : 'Bearer tok'); assert.ok(!u.includes('tok='));
    const e = g.refuse(path, body); if (e) return no(e);
    if (path === `${CQ}/messages`) { sent.push({ ...body, by: 'cq' }); return ok({ recipient_id: body.recipient.id, message_id: 'q' + sent.length }); }
    if (path.endsWith('?fields=username')) return ok({ username: g.name || 'somebody' });
    if (path === `${PAGE}/messages`) { sent.push(body); return ok({ recipient_id: body.recipient.id || 'P1', message_id: 'm' + sent.length }); }
    if (path.includes('is_user_follow_business')) return g.follows === 'ask' ? no({ code: 230 }) : ok({ is_user_follow_business: g.follows, id: 'P1' });
    for (const [k, v] of Object.entries(g.reads)) if (path.startsWith(k)) return ok(v);
    throw new Error('unexpected ' + path);
  };
  return { d, g, s, sent, hit: (body) => d.events(body, 'webhook') };
}
const comment = (text, id = 'c1', from = 'P1', at = T0) => ({ object: 'instagram', entry: [{ id: PAGE, time: at / 1000, changes: [{ field: 'comments', value: { comment_id: id, text, from: { id: from, username: 'somebody' }, media: { id: 'v1' } } }] }] });
const tap = (payload, at, from = 'P1') => ({ object: 'instagram', entry: [{ id: PAGE, time: at, messaging: [{ sender: { id: from }, recipient: { id: PAGE }, timestamp: at, postback: { mid: 'x' + at, title: 'b', payload } }] }] });
const typed = (text, at, from = 'P1', more = {}) => ({ object: 'instagram', entry: [{ id: PAGE, time: at, messaging: [{ sender: { id: from }, recipient: { id: PAGE }, timestamp: at, message: { mid: 'y' + at, text, ...more } }] }] });
const button = (m) => m.message.attachment.payload.buttons[0], text = (m) => m.message.text || m.message.attachment.payload.text;

test('the rules file in the repo is a good one', () => {
  assert.equal(badRules(shipped), ''); assert.equal(badRules(file), '');
  assert.match(badRules({ ...file, rules: [rule, { ...rule, id: 'b' }] }), /taken/);
  assert.match(badRules({ ...file, rules: [{ ...rule, since: '' }] }), /since/);
  assert.match(badRules({ ...file, rules: [{ ...rule, done_button: 'open all of the prompts' }] }), /20/);
});

test('signature: only Meta, on the raw bytes, and closed without a secret', async () => {
  const raw = '{"a":"\\u00e9"}', good = 'sha256=' + createHmac('sha256', SECRET).update(raw).digest('hex');
  assert.equal(await signed(raw, good, SECRET), true);
  for (const [b, h, s] of [[raw + ' ', good, SECRET], [raw, good, 'other'], [raw, null, SECRET], [raw, 'sha256=', SECRET], [raw, good.slice(7), SECRET], [raw, good, ''], [raw, good, undefined]]) assert.equal(await signed(b, h, s), false);
});

test('the worker: unsigned is refused, signed is handed on, the handshake needs the word', async () => {
  const got = [], jobs = [], env = { META_APP_SECRET: SECRET, DESK: { idFromName: (n) => n, get: () => ({ fetch: async (u, i) => { got.push(i.body); return new Response('ok'); } }) } }, ctx = { waitUntil: (p) => jobs.push(p) };
  const post = (raw, sig, e = env) => worker.fetch(new Request('https://x/webhook', { method: 'POST', body: raw, headers: sig ? { 'x-hub-signature-256': sig } : {} }), e, ctx);
  const raw = JSON.stringify(comment('pizza')), sig = 'sha256=' + createHmac('sha256', SECRET).update(raw).digest('hex');
  assert.equal((await post(raw)).status, 401); assert.equal((await post(raw + ' ', sig)).status, 401); assert.equal((await post(raw, sig, { ...env, META_APP_SECRET: '' })).status, 500);
  assert.equal(got.length, 0);
  assert.equal((await post(raw, sig)).status, 200); await Promise.all(jobs); assert.equal(got.length, 1);
  const hand = (t) => worker.fetch(new Request(`https://x/webhook?hub.mode=subscribe&hub.challenge=77&hub.verify_token=${t}`), env, ctx);
  assert.equal(await (await hand(await verifyToken(SECRET))).text(), '77'); assert.equal((await hand('wrong')).status, 403); assert.equal((await hand('')).status, 403);
});

test('words', () => {
  const m = (t, media = ['v1'], rules = live.rules) => matchRule(t, media, rules, T0)?.id;
  for (const t of ['PIZZA', 'pizza!! 🍕', '🍕pizza🍕', 'pizza pls', 'Pízza', '@grip.tape.thoughts pizza', 'i want pizza']) assert.equal(m(t), 'pizza', t);
  for (const t of ['', '🍕', 'pizzas', 'that pizza place looks real', 'cool', '@pizza', '@pizza.guy nice']) assert.equal(m(t), undefined, t);
  assert.equal(matchRule('pizza', ['v1'], live.rules, Date.parse(rule.since) - 1), null);                 // before the rule existed
  const two = [{ ...rule, id: 'a', posts: ['v9'] }, rule];
  assert.equal(m('pizza', ['v9'], two), 'a'); assert.equal(m('pizza', ['v1'], two), 'pizza');
  for (const t of ["i'm following", 'I’m following', 'done', 'ok followed', 'send them', 'pizza']) assert.equal(goesOn(t, rule), true, t);
  for (const t of ['', 'who made this song', "i'm not following", 'no', 'can you do one about a bakery ok thanks']) assert.equal(goesOn(t, rule), false, t);
});

test('one comment, one DM: twice from Meta, at the same moment, and from the poll', async () => {
  const x = desk();
  await Promise.all([x.hit(comment('PIZZA')), x.hit(comment('PIZZA'))]); await x.hit(comment('PIZZA'));
  x.g.reads = { [`${PAGE}/media`]: { data: [{ id: 'v1', timestamp: new Date(T0).toISOString(), comments_count: 1 }] }, 'v1/comments': { data: [{ id: 'c1', text: 'PIZZA', timestamp: new Date(T0).toISOString(), username: 'somebody', from: { id: 'P1' } }] }, [`${PAGE}/conversations`]: { data: [] } };
  await x.d.poll();
  assert.equal(x.sent.length, 1);
  assert.deepEqual(x.sent[0].recipient, { comment_id: 'c1' }); assert.equal(text(x.sent[0]), rule.first);
  assert.deepEqual(button(x.sent[0]), { type: 'postback', title: 'send them', payload: 'SEND:pizza' });
});

test('own comments, other pages, other words, old comments and mode off send nothing', async () => {
  const x = desk();
  await x.hit(comment('pizza', 'c1', PAGE)); await x.hit(comment('nice')); await x.hit(comment('pizza', 'c2', 'P1', T0 - 8 * 864e5));
  const other = comment('pizza', 'c3'); other.entry[0].id = '999'; await x.hit(other); await x.hit({ object: 'page', entry: comment('pizza').entry });
  assert.equal(x.sent.length, 0);
  const off = desk({ file: { ...live, mode: 'off' } }); await off.hit(comment('pizza')); await off.d.poll(); assert.equal(off.sent.length, 0);
});

test('test mode answers only the testers', async () => {
  const x = desk({ file: { ...file, mode: 'test', testers: ['me'], rules: [plain] } });
  await x.hit(comment('pizza')); assert.equal(x.sent.length, 0);
  const c = comment('pizza', 'c2'); c.entry[0].changes[0].value.from.username = 'Me'; await x.hit(c); assert.equal(x.sent.length, 1);
});

test('follower: tap, link', async () => {
  const x = desk({ follows: true });
  await x.hit(comment('pizza')); await x.hit(tap('SEND:pizza', T0 + 5e3));
  assert.equal(x.sent.length, 2); assert.deepEqual(x.sent[1].recipient, { id: 'P1' }); assert.equal(text(x.sent[1]), rule.done);
  assert.deepEqual(button(x.sent[1]), { type: 'web_url', title: 'open the prompts', url: 'https://prompts.example/pizza' });
});

test('not a follower: asked, tapped again too early, followed, link', async () => {
  const x = desk();
  await x.hit(comment('pizza'));
  x.g.now = T0 + 6e3; await x.hit(tap('SEND:pizza', T0 + 5e3)); assert.equal(text(x.sent[1]), rule.not_yet); assert.equal(button(x.sent[1]).payload, 'CHECK:pizza');
  await x.hit(tap('SEND:pizza', T0 + 5e3)); assert.equal(x.sent.length, 2);                                 // Meta sends it twice
  x.g.now = T0 + 11e3; await x.hit(tap('CHECK:pizza', T0 + 10e3)); assert.equal(text(x.sent[2]), rule.not_yet);
  x.g.follows = true; x.g.now = T0 + 21e3; await x.hit(tap('CHECK:pizza', T0 + 20e3)); assert.equal(text(x.sent[3]), rule.done); assert.equal(x.sent.length, 4);
});

test('follow: Close Quarters is asked for once, with a button to it, then the link comes; the prompt page is not checked', async () => {
  const real = plain, x = desk({ file: { ...file, mode: 'on', rules: [plain] } });
  assert.equal(real.follow, 'close__quarters');
  x.g.refuse = (path) => { assert.ok(!path.includes('is_user_follow_business')); return null; };
  await x.hit(comment('pizza')); x.g.now = T0 + 6e3; await x.hit(tap('SEND:pizza', T0 + 5e3));
  const b = x.sent[1].message.attachment.payload.buttons;
  assert.equal(text(x.sent[1]), real.not_yet); assert.equal(b[0].url, 'https://www.instagram.com/close__quarters/'); assert.equal(b[1].payload, 'CHECK:pizza');
  await x.hit(tap('SEND:pizza', T0 + 5e3)); assert.equal(x.sent.length, 2);
  x.g.now = T0 + 11e3; await x.hit(tap('CHECK:pizza', T0 + 10e3)); assert.equal(text(x.sent[2]), real.done); assert.equal(x.sent.length, 3);
  assert.match(badRules({ ...file, rules: [{ ...real, follow: 'not a name' }] }), /follow/);
});

const road = Date.parse('2027-01-01T01:00:00Z'), inCQ = (b) => { b.entry[0].id = CQ; return b; };
for (const r of file.rules) if (r.posted) r.posted = ['2026-12-29T00:00:00Z', '2027-01-01T12:00:00Z'];      // the live window may be closed: the way it works is tested on its own
const both = (o = {}) => { const x = desk({ cq: 'cqtok', file: { ...file, mode: 'on' }, ...o }); x.g.reads = { 'v1?fields=timestamp': { timestamp: new Date(road).toISOString() }, 'v0?fields=timestamp': { timestamp: '2026-12-20T01:00:00+0000' }, [`${CQ}/conversations`]: { data: [] }, [`${PAGE}/conversations`]: { data: [] }, [`${PAGE}/media`]: { data: [] }, ...o.reads }; return x; };

test('via: our DM opens a chat with Close Quarters, which checks the follow and sends the link', async () => {
  const x = both(); await x.hit(comment('pizza'));
  assert.equal(button(x.sent[0]).url, 'https://ig.me/m/close__quarters?ref=pizza-cq'); assert.ok(!x.sent[0].by);
  await x.hit(inCQ(typed('PIZZA', T0 + 5e3, 'Q1'))); const b = x.sent[1].message.attachment.payload.buttons;
  assert.equal(x.sent[1].by, 'cq'); assert.equal(text(x.sent[1]), over.not_yet); assert.equal(b[0].url, 'https://www.instagram.com/close__quarters/'); assert.equal(b[1].payload, 'CHECK:pizza-cq');
  x.g.now = T0 + 11e3; await x.hit(inCQ(tap('CHECK:pizza-cq', T0 + 10e3, 'Q1'))); assert.equal(text(x.sent[2]), over.not_yet);
  x.g.follows = true; x.g.now = T0 + 21e3; await x.hit(inCQ(tap('CHECK:pizza-cq', T0 + 20e3, 'Q1'))); assert.equal(text(x.sent[3]), over.done); assert.equal(x.sent[3].by, 'cq');
  const y = both({ follows: true }); await y.hit(inCQ(typed('pizza', T0, 'Q1'))); assert.equal(text(y.sent[0]), over.done);
});

test('via: the band\'s own chats are left alone, and only testers are answered in test mode', async () => {
  const x = both({ follows: true });
  for (const [k, t] of ['yo when is the next show', 'ok', 'done', 'we got pizza after the set last night', 'love the album'].entries()) await x.hit(inCQ(typed(t, T0 + k * 1e3, 'Q1')));
  assert.equal(x.sent.length, 0); assert.ok(![...x.s.m.keys()].some((k) => k.startsWith('p:')));
  const y = both({ follows: true, file: { ...file, mode: 'test', testers: ['me'] } }); await y.hit(inCQ(typed('pizza', T0, 'Q1'))); assert.equal(y.sent.length, 0); y.g.name = 'Me'; await y.hit(inCQ(typed('pizza', T0 + 1e3, 'Q1'))); assert.equal(y.sent.length, 1);
});

test('via: only on its own post, and never while Close Quarters cannot answer', async () => {
  const x = both(), c = comment('pizza'); c.entry[0].changes[0].value.media.id = 'v0'; await x.hit(c); assert.equal(text(x.sent[0]), plain.first);
  const y = both({ cq: undefined }); await y.hit(comment('pizza')); assert.equal(text(y.sent[0]), plain.first);
  const z = both({ refuse: (p) => (p.startsWith(CQ + '/conversations') ? { code: 200 } : null) }); await z.hit(comment('pizza')); assert.equal(text(z.sent[0]), plain.first);
});

test('via: without webhooks the look every minute reads that page too, only while somebody was sent over', async () => {
  const x = both({ follows: true }), at = (t) => new Date(t).toISOString();
  x.g.reads[`${CQ}/conversations`] = { data: [{ id: 't', updated_time: at(T0 + 9e3), messages: { data: [{ id: 'z', created_time: at(T0 + 9e3), from: { id: 'Q1' }, message: 'pizza' }] } }] };
  x.g.now = T0 + 60e3; await x.d.poll(); assert.equal(x.sent.length, 0);
  await x.hit(comment('pizza')); x.g.now = T0 + 120e3; await x.d.poll(); await x.d.poll(); assert.equal(x.sent.length, 2); assert.equal(text(x.sent[1]), over.done);
});

test('another page: its own key, words and switch, and the first page is not touched', async () => {
  const more = [{ ...file.more[0], mode: 'on', key: 'CQ_TOKEN', ig_id: CQ }], x = both({ file: { ...file, mode: 'on', more } }), at = (id, w) => { const c = comment(w, id); c.entry[0].id = CQ; return c; };
  await x.hit(at('k1', 'donut')); assert.equal(text(x.sent[0]), more[0].rules[0].first); assert.equal(x.sent[0].by, 'cq');
  await x.hit(at('k2', 'pizza')); await x.hit(comment('donut', 'k3')); assert.equal(x.sent.length, 1);
  x.g.now = T0 + 6e3; await x.hit(inCQ(tap('SEND:donut', T0 + 5e3))); assert.equal(text(x.sent[1]), more[0].rules[0].not_yet); assert.equal(x.sent[1].by, 'cq');
  const y = both({ file: { ...file, mode: 'on', more: [{ ...more[0], mode: 'off' }] } }); await y.hit(at('k4', 'donut')); assert.equal(y.sent.length, 0);
  assert.match(badRules({ ...file, more: [{ ...more[0], key: 'x' }] }), /key/);
});

test('the code page shows the whole file, escaped', () => {
  const p = JSON.parse(readFileSync(new URL('../cqdm/pages/donut.json', import.meta.url))), code = readFileSync(new URL('../cqdm/code/' + p.code.file, import.meta.url), 'utf8'), h = promptsPage(p, code);
  assert.ok(h.includes('def donut(theta, phi):') && !h.includes('0 <= c < cols') && h.includes('0 &lt;= c &lt; cols')); assert.ok(h.includes('closequarters.vip/?ref=ascii')); readFileSync(new URL('../cqdm/pages/' + p.song.file, import.meta.url));
});

test('typing instead of tapping works, a stranger and a chat are left alone, our own echo too', async () => {
  const x = desk({ follows: true });
  await x.hit(typed("i'm following", T0 + 1e3, 'P9')); await x.hit(comment('pizza')); await x.hit(typed('what song is this', T0 + 2e3)); await x.hit(typed('done', T0 + 3e3, 'P1', { is_echo: true }));
  assert.equal(x.sent.length, 1);
  await x.hit(typed("i'm following", T0 + 4e3)); assert.equal(text(x.sent[1]), rule.done);
});

test('Meta wants a typed word before it says who follows: asked once, then sent', async () => {
  const x = desk({ follows: 'ask' });
  await x.hit(comment('pizza')); x.g.now = T0 + 6e3; await x.hit(tap('SEND:pizza', T0 + 5e3)); assert.match(text(x.sent[1]), /type "done"/);
  x.g.follows = false; x.g.now = T0 + 11e3; await x.hit(typed('done', T0 + 10e3)); assert.equal(text(x.sent[2]), rule.not_yet);
  x.g.follows = 'ask'; x.g.now = T0 + 16e3; await x.hit(typed('done', T0 + 15e3)); assert.equal(text(x.sent[3]), rule.done);
});

test('a refused DM: tried again only when it can help, three times at most', async () => {
  const x = desk({ refuse: (p) => (p.endsWith('/messages') ? { code: 2 } : null) }); let n = 0; const r = x.g.refuse; x.g.refuse = (p, b) => { if (p.endsWith('/messages')) n++; return r(p, b); };
  for (let k = 0; k < 6; k++) await x.hit(comment('pizza')); assert.equal(n, 3);
  const y = desk(); n = 0; y.g.refuse = (p) => (p.endsWith('/messages') ? (n++, { code: 10 }) : null);
  for (let k = 0; k < 4; k++) await y.hit(comment('pizza')); assert.equal(n, 1);
  const z = desk(); z.g.refuse = (p, b) => (b?.message.attachment ? { code: 100 } : null); await z.hit(comment('pizza')); assert.match(text(z.sent[0]), /reply "send them"/);
});

test('the hourly cap holds, and those over it are taken an hour later', async () => {
  const x = desk(); for (let k = 0; k < Desk.CAP + 5; k++) await x.hit(comment('pizza', 'c' + k));
  assert.equal(x.sent.length, Desk.CAP); x.g.now = T0 + 61 * 60e3; await x.hit(comment('pizza', 'c' + (Desk.CAP + 1))); assert.equal(x.sent.length, Desk.CAP + 1);
});

test('no webhooks: the look every minute does all of it', async () => {
  const x = desk(), at = (t) => new Date(t).toISOString();
  x.g.reads = { [`${PAGE}/media`]: { data: [{ id: 'v1', timestamp: at(T0 - 1e3), comments_count: 2 }] }, 'v1/comments': { data: [{ id: 'c1', text: 'pizza', timestamp: at(T0), username: 'somebody' }, { id: 'c2', text: 'pizza', timestamp: at(T0), from: { id: PAGE } }] }, [`${PAGE}/conversations`]: { data: [] } };
  x.g.now = T0 + 60e3; await x.d.poll(); assert.equal(x.sent.length, 1);
  const says = (from, message, t) => { x.g.reads[`${PAGE}/conversations`] = { data: [{ id: 't', updated_time: at(t), messages: { data: [{ id: 'z' + t, created_time: at(t), from: { id: from }, message }] } }] }; };
  says(PAGE, rule.first, T0 + 61e3); x.g.now = T0 + 120e3; await x.d.poll(); assert.equal(x.sent.length, 1);
  says('P1', 'send them', T0 + 130e3); x.g.now = T0 + 180e3; await x.d.poll(); await x.d.poll(); assert.equal(text(x.sent[1]), rule.not_yet); assert.equal(x.sent.length, 2);
  x.g.follows = true; says('P1', "i'm following", T0 + 200e3); x.g.now = T0 + 240e3; await x.d.poll(); assert.equal(text(x.sent[2]), rule.done);
});

test('nothing about people is kept: no id, name or word, and all of it goes', async () => {
  const x = desk(); await x.hit(comment('PIZZA', 'c1', 'P123456789')); await x.hit(tap('SEND:pizza', T0 + 5e3, 'P123456789'));
  const all = JSON.stringify([...x.s.m].filter(([k]) => k !== 'rules')); for (const w of ['P123456789', 'somebody', 'PIZZA']) assert.ok(!all.includes(w), w);
  assert.ok(!JSON.stringify(await x.d.status()).includes('c1'));
  x.g.now = T0 + 9 * 864e5; await x.d.purge(); assert.ok(![...x.s.m.keys()].some((k) => /^(c|p):/.test(k)));
});

test('the page: six prompts, copy buttons, the song, the album, nothing unescaped', () => {
  const p = JSON.parse(readFileSync(new URL('../cqdm/pages/pizza.json', import.meta.url))), h = promptsPage(p);
  assert.equal(p.prompts.length, 6); assert.equal(h.match(/data-c="/g).length, 6); assert.ok(h.includes('/song/' + p.song.file) && h.includes('closequarters.vip/?ref=him'));
  readFileSync(new URL('../cqdm/pages/' + p.song.file, import.meta.url));
  assert.ok(!promptsPage({ ...p, title: '<img src=x>' }).includes('<img'));
});

test('Cloudflare starts a worker only when every export is a function or the handler', () => {
  for (const [k, v] of Object.entries(all)) assert.ok(typeof v === 'function' || k === 'default', k);
});

test('an app: two words, the link at once, nothing asked', async () => {
  const races = { ...shipped.more.find((m) => m.account === 'races_ig'), key: 'CQ_TOKEN', ig_id: CQ, mode: 'on' }, x = both({ file: { ...file, mode: 'on', more: [races] } });
  const at = (id, w) => { const c = comment(w, id); c.entry[0].id = CQ; c.entry[0].time = Date.parse('2026-12-31T12:00:00Z'); return c; }; x.g.now = Date.parse('2026-12-31T12:00:01Z');
  for (const [i, w] of ['CLEAN UP!!', 'cleanup', 'clean up please'].entries()) await x.hit(at('u' + i, w));
  assert.equal(x.sent.length, 3);
  for (const s of x.sent) assert.match(JSON.stringify(s), /apps\.apple\.com\/us\/app\/clean-up-vacuum-simulator\/id6852200092/);
  assert.equal(x.sent[0].by, 'cq'); assert.ok(!JSON.stringify(x.sent).includes('close__quarters'));
  for (const [i, w] of ['so clean', 'up', 'that robot needs to clean up'].entries()) await x.hit(at('v' + i, w));
  assert.equal(x.sent.length, 3);
});

test('downloads: only a job on the game\'s main branch, signed by GitHub, and only counts', async () => {
  const { publicKey, privateKey } = generateKeyPairSync('rsa', { modulusLength: 2048 }), other = generateKeyPairSync('rsa', { modulusLength: 2048 }).privateKey, b = (o) => Buffer.from(JSON.stringify(o)).toString('base64url');
  const good = { iss: 'https://token.actions.githubusercontent.com', aud: 'cq-downloads', repository: 'djc8582/last-crumb', ref: 'refs/heads/main', exp: Date.now() / 1000 + 300 };
  const jwt = (c = {}, key = privateKey, alg = 'RS256') => { const t = b({ alg, kid: 'k' }) + '.' + b({ ...good, ...c }); return 'Bearer ' + t + '.' + createSign('RSA-SHA256').update(t).sign(key).toString('base64url'); };
  globalThis.fetch = async () => new Response(JSON.stringify({ keys: [{ ...publicKey.export({ format: 'jwk' }), kid: 'k' }] }));
  assert.equal(await fromGame(jwt()), true);
  for (const bad of [null, '', 'Bearer x.y.z', jwt({ repository: 'somebody/last-crumb' }), jwt({ aud: 'x' }), jwt({ ref: 'refs/heads/x' }), jwt({ exp: 1 }), jwt({ iss: 'x' }), jwt({}, other), jwt({}, privateKey, 'none')]) assert.equal(await fromGame(bad), false);
  for (const bad of [null, [], {}, { x: 1 }, { '2027-01-01': '1' }, { '2027-01-01': -1 }, { '2027-01-01': 1.5 }]) assert.equal(goodDays(bad), null);
  const s = store(), d = new Desk({ storage: s }, {}); globalThis.fetch = async () => { throw new Error('no network'); };
  const env = { DESK: { idFromName: (n) => n, get: () => ({ fetch: (u, i) => d.fetch(new Request(u, i)) }) } }, post = (h, body) => worker.fetch(new Request('https://x/downloads', { method: 'POST', headers: h, body }), env, {});
  assert.equal((await post({}, '{"days":{"2027-01-01":3}}')).status, 401);
  globalThis.fetch = async () => new Response(JSON.stringify({ keys: [{ ...publicKey.export({ format: 'jwk' }), kid: 'k' }] }));
  assert.equal((await post({ authorization: jwt() }, '{"days":{"a":3}}')).status, 400);
  for (const days of [{ '2027-01-01': 3 }, { '2027-01-02': 5 }]) assert.equal((await post({ authorization: jwt() }, JSON.stringify({ days }))).status, 200);
  assert.deepEqual((await d.get('downloads')), { '2027-01-01': 3, '2027-01-02': 5 });
});
