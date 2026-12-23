// how long a frame takes: node bench.mjs <render folder>. Reads what law.html's bench() writes (SPEC.bench)
import { createRequire } from 'node:module'; import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const { chromium } = createRequire(new URL('../../kit/package.json', import.meta.url))('playwright-core');
const dir = path.resolve(process.argv[2]), TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.woff2': 'font/woff2' };
const srv = http.createServer((q, r) => { const f = path.join(dir, decodeURIComponent(q.url.split('?')[0]) === '/' ? 'index.html' : decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'Content-Type': TYPE[path.extname(f)] || 'application/octet-stream' }); r.end(b); }); }).listen(0);
const b = await chromium.launch({ executablePath: process.env.HYPERFRAMES_BROWSER_PATH, args: ['--use-gl=angle', '--use-angle=gl-egl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--no-sandbox'] }), p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
p.setDefaultTimeout(900000); p.on('pageerror', (e) => console.log('page error', e.message)); await p.goto(`http://127.0.0.1:${srv.address().port}/`, { waitUntil: 'domcontentloaded', timeout: 900000 });
await p.waitForFunction(() => document.fonts.status === 'loaded' && window.lawBench); console.log(await p.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'), x = g.getExtension('WEBGL_debug_renderer_info'); return x && g.getParameter(x.UNMASKED_RENDERER_WEBGL); }));
console.log((await p.evaluate(() => window.lawBench())).join('\n')); await b.close(); srv.close();
