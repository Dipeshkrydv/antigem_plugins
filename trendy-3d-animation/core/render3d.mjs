#!/usr/bin/env node
// 3D Video Editing Studio — Mobile & Desktop WebGL CDP Driver (zero npm dependencies).
//
// Commands:
//   node render3d.mjs check   <project>                               -> build/info.json + build/events.json
//   node render3d.mjs preview <project> [--every 0.5] [--cols 6]      -> build/preview/sheet.jpg
//   node render3d.mjs pipe    <project> [--draft|--turbo|--fast|--1080p] -> stream JPEG to ffmpeg -> out/<title>.mp4
//   node render3d.mjs shots   <project> [--workers 3] [--fast|--1080p]   -> build/shots/shot_XX.mp4 (cached per shot)
//   node render3d.mjs join    <project> [--crf 18]                       -> out/<title>.mp4
//   node render3d.mjs still   <project> --t 2.5 [--1080p] [--out f.png]
//   node render3d.mjs frames  <project> [--from N] [--to M] [--workers 1]
//   node render3d.mjs profile <project> [--from 0] [--to 90]
//
// Hardened for Android Termux (single-process, dev-shm-usage, SwiftShader fallback, backpressure pipe).

import { spawn, execSync } from 'node:child_process';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import fs from 'node:fs';
import http from 'node:http';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';

const PLUGIN_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const [cmd, projArg, ...rest] = process.argv.slice(2);
const opt = {};
for (let i = 0; i < rest.length; i++) {
  if (rest[i].startsWith('--')) {
    const k = rest[i].slice(2);
    const v = rest[i + 1] && !rest[i + 1].startsWith('--') ? rest[++i] : true;
    opt[k] = v;
  }
}

if (!cmd || !projArg) {
  console.error('Usage: node render3d.mjs <check|preview|pipe|shots|join|still|frames|profile> <project> [options]');
  process.exit(1);
}

const PROJ = path.resolve(projArg);
const BUILD = path.join(PROJ, 'build');
fs.mkdirSync(BUILD, { recursive: true });
const STORY_PATH = path.join(PROJ, 'story.json');
if (!fs.existsSync(STORY_PATH)) {
  console.error('Missing story.json in ' + PROJ);
  process.exit(1);
}
const STORY = JSON.parse(fs.readFileSync(STORY_PATH, 'utf8'));

function isMobile() {
  return (
    process.env.IS_MOBILE === '1' ||
    Boolean(process.env.ANDROID_ROOT || process.env.ANDROID_DATA || process.env.TERMUX_VERSION) ||
    fs.existsSync('/data/data/com.termux')
  );
}

function* walk(dir, depth) {
  if (depth < 0) return;
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) yield* walk(p, depth - 1);
    else yield p;
  }
}

export function findChrome() {
  const c = [process.env.CHROME_PATH, process.env.CHROME];
  for (const n of ['chromium-browser', 'chromium', 'google-chrome', 'google-chrome-stable', 'chrome', 'chrome-headless-shell', 'headless_shell']) {
    try { c.push(execSync(`command -v ${n}`, { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim()); } catch {}
  }
  c.push(
    '/data/user/0/com.termux/files/usr/bin/chromium-browser',
    '/data/data/com.termux/files/usr/bin/chromium-browser',
    '/data/user/0/com.termux/files/usr/bin/chromium',
    '/data/data/com.termux/files/usr/bin/chromium',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
    '/usr/bin/google-chrome',
    'C:/Program Files/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
    path.join(process.env.LOCALAPPDATA || '', 'Google/Chrome/Application/chrome.exe'),
    'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    'C:/Program Files/Microsoft/Edge/Application/msedge.exe'
  );
  const home = os.homedir();
  for (const base of [path.join(home, '.cache/ms-playwright'), path.join(home, '.cache/puppeteer'), path.join(home, 'Library/Caches/ms-playwright')]) {
    try {
      for (const f of walk(base, 4)) {
        if (/(chrome|headless_shell|chrome-headless-shell|Chromium)$/.test(f) && fs.statSync(f).isFile()) c.push(f);
      }
    } catch {}
  }
  return c.find(p => p && fs.existsSync(p));
}

const TYPES = {
  '.js': 'text/javascript',
  '.mjs': 'text/javascript',
  '.html': 'text/html',
  '.json': 'application/json',
  '.otf': 'font/otf',
  '.ttf': 'font/ttf',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
};

const uploadSinks = new Map();

function serve() {
  return new Promise(res => {
    const srv = http.createServer((q, r) => {
      const u = decodeURIComponent(q.url.split('?')[0]);
      if (q.method === 'POST' && u.startsWith('/upload/')) {
        const sid = u.slice(8);
        const sink = uploadSinks.get(sid);
        if (!sink) { r.writeHead(404); r.end(); return; }
        const chunks = [];
        q.on('data', c => chunks.push(c));
        q.on('end', () => {
          const buf = Buffer.concat(chunks);
          const done = () => { sink.onFrame(); r.writeHead(200); r.end('ok'); };
          if (!sink.ff.stdin.write(buf)) sink.ff.stdin.once('drain', done);
          else done();
        });
        return;
      }
      const file = u.startsWith('/project/') ? path.join(PROJ, u.slice(9)) : path.join(PLUGIN_ROOT, u);
      fs.readFile(file, (e, d) => {
        if (e) { r.writeHead(404); r.end(); return; }
        r.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
        r.end(d);
      });
    }).listen(0, '127.0.0.1', () => res(srv));
  });
}

// Pure Node.js stdlib RFC-6455 WebSocket fallback (works on Node 16/18/20/22+ with ZERO npm packages!)
class MiniWS {
  constructor(url) {
    this._h = {};
    const u = new URL(url);
    const key = crypto.randomBytes(16).toString('base64');
    this.sock = net.connect({ host: u.hostname, port: Number(u.port) || 80 }, () => {
      this.sock.write(
        `GET ${u.pathname}${u.search} HTTP/1.1\r\nHost: ${u.host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: ${key}\r\nSec-WebSocket-Version: 13\r\n\r\n`
      );
    });
    let upgraded = false, buf = Buffer.alloc(0);
    this.sock.on('data', chunk => {
      buf = Buffer.concat([buf, chunk]);
      if (!upgraded) {
        const idx = buf.indexOf('\r\n\r\n');
        if (idx === -1) return;
        upgraded = true;
        buf = buf.subarray(idx + 4);
        this._emit('open', {});
      }
      while (buf.length >= 2) {
        const op = buf[0] & 0x0f;
        let len = buf[1] & 0x7f, off = 2;
        if (len === 126) { if (buf.length < 4) return; len = buf.readUInt16BE(2); off = 4; }
        else if (len === 127) { if (buf.length < 10) return; len = Number(buf.readBigUInt64BE(2)); off = 10; }
        if (buf.length < off + len) return;
        const payload = buf.subarray(off, off + len);
        buf = buf.subarray(off + len);
        if (op === 1) this._emit('message', { data: payload.toString('utf8') });
        else if (op === 8) this.sock.end();
        else if (op === 9) this._sendRaw(0x0a, payload);
      }
    });
    this.sock.on('error', err => this._emit('error', err));
    this.sock.on('close', () => this._emit('close', {}));
  }
  addEventListener(ev, fn) { (this._h[ev] ||= []).push(fn); }
  _emit(ev, data) {
    if (typeof this['on' + ev] === 'function') this['on' + ev](data);
    for (const fn of this._h[ev] || []) fn(data);
  }
  _sendRaw(op, data) {
    const p = Buffer.isBuffer(data) ? data : Buffer.from(String(data), 'utf8');
    const mask = crypto.randomBytes(4);
    let hdr;
    if (p.length < 126) hdr = Buffer.from([0x80 | op, 0x80 | p.length]);
    else if (p.length < 65536) { hdr = Buffer.alloc(4); hdr[0] = 0x80 | op; hdr[1] = 0x80 | 126; hdr.writeUInt16BE(p.length, 2); }
    else { hdr = Buffer.alloc(10); hdr[0] = 0x80 | op; hdr[1] = 0x80 | 127; hdr.writeBigUInt64BE(BigInt(p.length), 2); }
    const masked = Buffer.alloc(p.length);
    for (let i = 0; i < p.length; i++) masked[i] = p[i] ^ mask[i & 3];
    this.sock.write(Buffer.concat([hdr, mask, masked]));
  }
  send(str) { this._sendRaw(0x01, str); }
  close() { try { this.sock.end(); } catch {} }
}

async function getWS() {
  if (globalThis.WebSocket) return globalThis.WebSocket;
  try { return (await import('ws')).default; }
  catch { return MiniWS; }
}

async function launch(chrome, gpu) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 's3d-chrome-'));
  const mobile = isMobile();
  const args = [
    '--headless=new', '--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage',
    '--disable-breakpad', '--remote-debugging-port=0', `--user-data-dir=${dir}`,
    '--no-first-run', '--mute-audio', '--hide-scrollbars',
    '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
    '--disable-background-networking', '--disable-component-update',
    '--no-default-browser-check', '--disable-sync', '--ignore-gpu-blocklist',
    ...(mobile || opt.eco ? ['--renderer-process-limit=1', '--single-process', '--disable-gpu-shader-disk-cache', '--js-flags=--expose-gc --max-old-space-size=320'] : []),
    'about:blank'
  ];
  if (!gpu) args.unshift('--use-angle=swiftshader', '--enable-unsafe-swiftshader');
  else args.unshift(...(process.platform === 'win32' ? ['--use-angle=d3d11', '--use-gl=angle'] : []), '--enable-gpu', '--disable-software-rasterizer');

  const p = spawn(chrome, args, { stdio: ['ignore', 'ignore', 'pipe'] });
  const wsUrl = await new Promise((res, rej) => {
    let buf = '';
    const to = setTimeout(() => rej(new Error('Chrome startup timed out:\n' + buf)), 35000);
    p.stderr.on('data', d => {
      buf += d;
      const m = buf.match(/DevTools listening on (ws:\/\/\S+)/);
      if (m) { clearTimeout(to); res(m[1]); }
    });
    p.on('exit', c => rej(new Error('Chrome exited ' + c + '\n' + buf)));
  });

  const WS = await getWS();
  const ws = new WS(wsUrl);
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  let id = 0;
  const pend = new Map();
  ws.onmessage = m => {
    const msg = JSON.parse(typeof m.data === 'string' ? m.data : m.data.toString());
    if (msg.id && pend.has(msg.id)) {
      const { res, rej } = pend.get(msg.id);
      pend.delete(msg.id);
      msg.error ? rej(new Error(msg.error.message)) : res(msg.result);
    }
  };
  const send = (method, params = {}, sessionId) => new Promise((res, rej) => {
    const i = ++id;
    pend.set(i, { res, rej });
    ws.send(JSON.stringify({ id: i, method, params, sessionId }));
  });
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const evaluate = async expr => {
    const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true }, sessionId);
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  };
  const close = () => {
    try { ws.close(); } catch {}
    try { p.kill('SIGKILL'); } catch {}
    try { fs.rmSync(dir, { recursive: true, force: true }); } catch {}
  };
  return { send, sessionId, evaluate, close };
}

let _hwEnc = null;
function probeHwEncoder() {
  if (_hwEnc !== null) return _hwEnc;
  if (opt.encoder === 'libx264' || opt.x264 || opt.crf || opt.preset) return (_hwEnc = 'libx264');
  const cand = process.platform === 'darwin' ? ['h264_videotoolbox'] : (isMobile() ? ['h264_mediacodec'] : []);
  if (!cand.length) return (_hwEnc = 'libx264');
  try {
    const out = execSync('ffmpeg -hide_banner -encoders', { stdio: ['ignore', 'pipe', 'ignore'] }).toString();
    for (const enc of cand) {
      if (!new RegExp(`\\b${enc}\\b`).test(out)) continue;
      try {
        execSync(`ffmpeg -v error -y -f lavfi -i color=c=black:s=256x256:d=0.05 -frames:v 1 -c:v ${enc} -pix_fmt yuv420p -f null -`, { stdio: 'ignore', timeout: 4000 });
        return (_hwEnc = enc);
      } catch {}
    }
  } catch {}
  return (_hwEnc = 'libx264');
}

function videoEncoderArgs(w, h) {
  const enc = probeHwEncoder();
  const side = Math.max(w || 720, h || 1280);
  if (enc === 'h264_videotoolbox') {
    const br = opt.eco ? '3200k' : (side >= 1800 ? '12000k' : (side >= 1200 ? '8000k' : '5000k'));
    return ['-c:v', 'h264_videotoolbox', '-b:v', br, '-pix_fmt', 'yuv420p'];
  }
  if (enc === 'h264_mediacodec') {
    const br = opt.eco ? '2400k' : (side >= 1200 ? '4500k' : '3200k');
    return ['-c:v', 'h264_mediacodec', '-b:v', br, '-pix_fmt', 'yuv420p'];
  }
  if (opt.eco) {
    return ['-threads', '1', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '23', '-tune', 'fastdecode', '-pix_fmt', 'yuv420p'];
  }
  return [
    '-threads', isMobile() ? '2' : '4',
    '-c:v', 'libx264',
    '-preset', String(opt.preset || opt.x264 || 'veryfast'),
    '-crf', String(opt.crf || 18),
    '-pix_fmt', 'yuv420p',
  ];
}

let GPU_OK = null;
async function openEngine(chrome, port, q = '') {
  const wantGpu = GPU_OK !== null ? GPU_OK : (!opt.cpu && !isMobile());
  let b;
  try {
    b = await launch(chrome, wantGpu);
    if (GPU_OK === null) GPU_OK = wantGpu;
  } catch (e) {
    if (wantGpu) {
      GPU_OK = false;
      b = await launch(chrome, false);
    } else throw e;
  }
  await b.send('Page.navigate', { url: `http://127.0.0.1:${port}/engine/index.html?project=/project/${q}` }, b.sessionId);
  const t0 = Date.now();
  while (true) {
    const st = await b.evaluate('JSON.stringify({ready: !!window.READY, err: window.ENGINE_ERROR || null})').catch(() => '{}');
    const s = JSON.parse(st || '{}');
    if (s.ready) break;
    if (s.err) { b.close(); throw new Error('Engine error: ' + s.err); }
    if (Date.now() - t0 > 180000) { b.close(); throw new Error('Engine timeout after 180s'); }
    await new Promise(r => setTimeout(r, 200));
  }
  return b;
}

const shortSide = Math.min(STORY.width || 720, STORY.height || 1280);
function quality(extra = {}) {
  const p = {};
  if (opt.eco) Object.assign(p, { scale: 480 / shortSide, shadow: 'low', post: 1, blur: 0, q: 0.78, fps: 24 });
  else if (opt.draft) Object.assign(p, { scale: 540 / shortSide, shadow: 'low', post: 0, blur: 0, q: 0.80, fps: 24 });
  else if (opt.turbo || opt.preview) Object.assign(p, { scale: 540 / shortSide, shadow: 'low', post: 0, blur: 0, q: 0.85, fps: 30 });
  else if (opt['1080p'] || opt.full) Object.assign(p, { scale: 1080 / shortSide, shadow: 'high', post: 1, blur: 1, q: 0.92, fps: 30 });
  else Object.assign(p, { scale: 720 / shortSide, shadow: 'high', post: 1, blur: 0, q: 0.88, fps: 30 }); // --fast mobile HD default

  if (opt.res) p.scale = Number(opt.res) / shortSide;
  for (const k of ['scale', 'shadow', 'post', 'blur', 'grade', 'q', 'fps', 'fmt']) {
    if (opt[k] != null && opt[k] !== true) p[k] = opt[k];
  }
  return { ...p, ...extra };
}

const qs = o => Object.entries(o).filter(([, v]) => v != null).map(([k, v]) => `&${k}=${v}`).join('');
const save = (file, dataUrl) => fs.writeFileSync(file, Buffer.from(dataUrl.split(',')[1], 'base64'));
const runFfmpeg = args => new Promise((res, rej) => {
  const p = spawn('ffmpeg', ['-v', 'error', '-y', ...args], { stdio: ['ignore', 'inherit', 'inherit'] });
  p.on('exit', c => c ? rej(new Error('ffmpeg failed (' + c + ')')) : res());
});
const hashOf = s => {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return (h >>> 0).toString(16);
};
const engineVersion = () => fs.readdirSync(path.join(PLUGIN_ROOT, 'engine/js')).map(f => f + fs.statSync(path.join(PLUGIN_ROOT, 'engine/js', f)).mtimeMs).join();

const chrome = findChrome();
if (!chrome) {
  console.error('No Chrome/Chromium binary found (install chromium in Termux or set CHROME_PATH).');
  process.exit(2);
}

const srv = await serve();
const port = srv.address().port;

try {
  if (cmd === 'check') {
    const b = await openEngine(chrome, port, qs({ scale: 0.25 }));
    const info = await b.evaluate('ENGINE.info()');
    const ev = await b.evaluate('ENGINE.events()');
    fs.writeFileSync(path.join(BUILD, 'info.json'), JSON.stringify(info, null, 1));
    fs.writeFileSync(path.join(BUILD, 'events.json'), JSON.stringify(ev, null, 1));
    console.log(`renderer: ${info.isSoftGL ? 'SwiftShader' : 'GPU'} (${info.glRenderer})`);
    console.log(`OK  duration ${info.duration.toFixed(2)}s  ${info.shots.length} shots  ${info.lines.length} lines  timing: ${info.timing}  sound events: ${ev.length}`);
    if (info.warnings.length) info.warnings.forEach(w => console.log('  ⚠ ' + w));
    b.close();
  } else if (cmd === 'preview') {
    const b = await openEngine(chrome, port, qs(quality({ scale: Number(opt.scale || 0.5), q: 0.85 })));
    const info = await b.evaluate('ENGINE.info()');
    let times = opt.times ? String(opt.times).split(',').map(Number) : null;
    if (!times) {
      const every = Number(opt.every || 0);
      times = every ? [] : info.shots.flatMap(s => [s.start + 0.05, (s.start + s.end) / 2, s.end - 0.08]);
      if (every) for (let t = 0; t < info.duration; t += every) times.push(+t.toFixed(3));
    }
    const dir = path.join(BUILD, 'preview');
    fs.mkdirSync(dir, { recursive: true });
    const cols = Number(opt.cols || 6);
    const outPath = path.join(dir, opt.out || 'sheet.jpg');
    save(outPath, await b.evaluate(`ENGINE.sheet(${JSON.stringify(times)}, ${cols}, ${Number(opt.thumb || 240)})`));
    b.close();
    console.log(`contact sheet (${times.length} frames): ${outPath}`);
  } else if (cmd === 'pipe') {
    const QY = quality();
    const b0 = await openEngine(chrome, port, qs(QY));
    const info = await b0.evaluate('ENGINE.info()');
    console.log(`renderer: ${info.isSoftGL ? 'SwiftShader' : 'GPU'} (${info.glRenderer})`);
    fs.writeFileSync(path.join(BUILD, 'render.json'), JSON.stringify({ fps: info.fps, frames: info.frames, duration: info.duration, width: info.renderWidth, height: info.renderHeight }));
    const title = (STORY.title || 'short').replace(/[^\w-]+/g, '_').replace(/^_|_$/g, '').toLowerCase() || 'short';
    const outPath = opt.out ? path.resolve(String(opt.out)) : path.join(PROJ, 'out', `${title}.mp4`);
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    const mix = path.join(BUILD, 'mix.wav');
    const hasAudio = fs.existsSync(mix) && !opt['no-audio'];
    const encArgs = videoEncoderArgs(info.renderWidth, info.renderHeight);
    const maxW = (isMobile() || opt.eco) ? 1 : Math.min(3, Math.max(2, Math.floor((os.cpus()?.length || 4) / 3)));
    const workers = opt.workers ? Math.max(1, Math.min(4, Number(opt.workers))) : (info.frames < 120 ? 1 : maxW);
    const aacBitrate = opt.eco ? '128k' : '192k';
    const t0 = Date.now();
    let doneCount = 0;

    const streamSegment = async (b, sid, f0, f1, segPath, audioFile) => {
      const ffArgs = [
        '-v', 'error', '-y', '-f', 'image2pipe', '-vcodec', 'mjpeg', '-framerate', String(info.fps), '-i', '-',
        ...(audioFile ? ['-i', audioFile] : []),
        ...encArgs,
        '-movflags', '+faststart',
        ...(audioFile ? ['-c:a', 'aac', '-b:a', aacBitrate, '-shortest'] : []),
        segPath
      ];
      const ff = spawn('ffmpeg', ffArgs, { stdio: ['pipe', 'inherit', 'inherit'] });
      const donePromise = new Promise((res, rej) => ff.on('close', c => c ? rej(new Error('ffmpeg pipe failed: ' + c)) : res()));
      uploadSinks.set(sid, {
        ff,
        onFrame: () => {
          doneCount++;
          if (doneCount % 60 === 0 || doneCount === info.frames) {
            const el = ((Date.now() - t0) / 1000).toFixed(1);
            console.log(`  rendered ${doneCount}/${info.frames} frames (${el}s)`);
          }
        }
      });
      try {
        await b.evaluate(`ENGINE.streamFrames(${f0}, ${f1}, 'http://127.0.0.1:${port}/upload/${sid}', ${Number(QY.q || 0.88)})`);
        ff.stdin.end();
        await donePromise;
      } finally {
        uploadSinks.delete(sid);
        b.close();
      }
    };

    if (workers === 1) {
      await streamSegment(b0, '0', 0, info.frames, outPath, hasAudio ? mix : null);
    } else {
      const segDir = fs.mkdtempSync(path.join(os.tmpdir(), 's3d-segs-'));
      try {
        const chunk = Math.ceil(info.frames / workers);
        const ranges = Array.from({ length: workers }, (_, w) => [w, w * chunk, Math.min(info.frames, (w + 1) * chunk)]).filter(([, a, b]) => a < b);
        const segFiles = ranges.map(([w]) => path.join(segDir, `seg_${w}.mp4`));
        console.log(`streaming ${info.frames} frames across ${ranges.length} parallel worker(s) (${encArgs[1]})...`);
        await Promise.all(ranges.map(async ([w, f0, f1]) => {
          const bw = w === 0 ? b0 : await openEngine(chrome, port, qs(QY));
          await streamSegment(bw, String(w), f0, f1, segFiles[w], null);
        }));
        const list = path.join(segDir, 'concat.txt');
        fs.writeFileSync(list, segFiles.map(f => `file '${f.replace(/\\/g, '/')}'`).join('\n'));
        await runFfmpeg([
          '-f', 'concat', '-safe', '0', '-i', list,
          ...(hasAudio ? ['-i', mix] : []),
          '-c:v', 'copy',
          ...(hasAudio ? ['-c:a', 'aac', '-b:a', '192k', '-shortest'] : []),
          '-movflags', '+faststart',
          outPath
        ]);
      } finally {
        fs.rmSync(segDir, { recursive: true, force: true });
      }
    }
    const elapsed = ((Date.now() - t0) / 1000).toFixed(2);
    console.log(`✓ video (piped WebGL, ${workers}w): ${outPath} (${info.renderWidth}x${info.renderHeight} @ ${info.fps}fps, ${info.duration.toFixed(2)}s in ${elapsed}s)`);
  } else if (cmd === 'shots') {
    const QY = quality();
    const tag = opt.preview || opt.turbo || opt.draft ? 'shots_preview' : 'shots';
    const dir = path.join(BUILD, tag);
    fs.mkdirSync(dir, { recursive: true });
    const probe = await openEngine(chrome, port, qs({ scale: 0.25 }));
    const info = await probe.evaluate('ENGINE.info()');
    probe.close();
    const fps = info.fps;
    const ev = engineVersion();
    const only = opt.only ? String(opt.only).split(',').map(Number) : null;
    const shots = info.shots.map((s, k) => {
      const f0 = Math.ceil(s.start * fps - 1e-6);
      const f1 = k === info.shots.length - 1 ? info.frames : Math.ceil(info.shots[k + 1].start * fps - 1e-6);
      const lines = info.lines.filter(l => l.start >= s.start - 1e-6 && l.start < s.end);
      const hash = hashOf(JSON.stringify([STORY.shots[k], STORY.style, STORY.cast, STORY.width, STORY.height, s, lines, QY, ev, fps]));
      const n = String(k + 1).padStart(2, '0');
      return { k, n, f0, f1, hash, file: path.join(dir, `shot_${n}.mp4`), hfile: path.join(dir, `shot_${n}.hash`) };
    });
    const todo = shots.filter(s => only ? only.includes(s.k + 1) : (opt.force || !fs.existsSync(s.file) || !fs.existsSync(s.hfile) || fs.readFileSync(s.hfile, 'utf8') !== s.hash));
    const maxW = isMobile() ? 1 : 3;
    const workers = Math.max(1, Math.min(Number(opt.workers || maxW), todo.length || 1));
    console.log(`${shots.length} shots, ${todo.length} to render, ${workers} worker(s)`);
    let next = 0;
    const enc = [];
    await Promise.all(Array.from({ length: workers }, async () => {
      if (next >= todo.length) return;
      const b = await openEngine(chrome, port, qs(QY));
      while (next < todo.length) {
        const s = todo[next++];
        const fdir = path.join(dir, `shot_${s.n}_frames`);
        fs.rmSync(fdir, { recursive: true, force: true });
        fs.mkdirSync(fdir);
        for (let i = s.f0; i < s.f1; i++) {
          save(path.join(fdir, String(i - s.f0).padStart(5, '0') + '.jpg'), await b.evaluate(`ENGINE.frame(${i})`));
        }
        enc.push(runFfmpeg(['-framerate', String(fps), '-i', path.join(fdir, '%05d.jpg'), '-c:v', 'libx264', '-preset', 'ultrafast', '-qp', '0', '-pix_fmt', 'yuv444p', s.file]).then(() => {
          fs.writeFileSync(s.hfile, s.hash);
          fs.rmSync(fdir, { recursive: true, force: true });
        }));
      }
      b.close();
    }));
    await Promise.all(enc);
    fs.writeFileSync(path.join(BUILD, 'render.json'), JSON.stringify({ fps, frames: info.frames, duration: info.duration, width: info.renderWidth, height: info.renderHeight }));
    console.log(`DONE: ${todo.length} shot(s) rendered -> ${dir}`);
  } else if (cmd === 'join') {
    const tag = opt.preview || opt.turbo || opt.draft ? 'shots_preview' : 'shots';
    const dir = path.join(BUILD, tag);
    const probe = await openEngine(chrome, port, qs({ scale: 0.25 }));
    const info = await probe.evaluate('ENGINE.info()');
    probe.close();
    const files = info.shots.map((_, k) => path.join(dir, `shot_${String(k + 1).padStart(2, '0')}.mp4`));
    const miss = files.filter(f => !fs.existsSync(f));
    if (miss.length) throw new Error(`missing ${miss.length} shot file(s) — run shots first`);
    const list = path.join(dir, 'concat.txt');
    fs.writeFileSync(list, files.map(f => `file '${f.replace(/\\/g, '/')}'`).join('\n'));
    const title = (STORY.title || 'short').replace(/[^\w-]+/g, '_').replace(/^_|_$/g, '').toLowerCase() || 'short';
    const out = opt.out ? path.resolve(String(opt.out)) : path.join(PROJ, 'out', `${title}.mp4`);
    fs.mkdirSync(path.dirname(out), { recursive: true });
    const mix = path.join(BUILD, 'mix.wav');
    const audio = fs.existsSync(mix) && !opt['no-audio'];
    const args = ['-f', 'concat', '-safe', '0', '-i', list, ...(audio ? ['-i', mix] : [])];
    args.push(...videoEncoderArgs(info.renderWidth, info.renderHeight), '-movflags', '+faststart');
    if (audio) args.push('-c:a', 'aac', '-b:a', '192k', '-shortest');
    args.push(out);
    await runFfmpeg(args);
    console.log(`✓ video: ${out} (${files.length} shots, audio: ${audio ? 'yes' : 'no'})`);
  } else if (cmd === 'still') {
    const b = await openEngine(chrome, port, qs(quality({ fmt: 'png' })));
    const t = Number(opt.t || 0);
    const out = opt.out ? path.resolve(String(opt.out)) : path.join(BUILD, `still_${t.toFixed(2)}.png`);
    save(out, await b.evaluate(`ENGINE.frameAt(${t})`));
    b.close();
    console.log('✓ still:', out);
  } else if (cmd === 'profile') {
    const b = await openEngine(chrome, port, qs(quality()));
    const from = Number(opt.from || 0), to = Number(opt.to || 90);
    await b.evaluate(`ENGINE.frame(${from})`);
    const r = await b.evaluate(`ENGINE.profile(${from}, ${to})`);
    b.close();
    console.log(JSON.stringify(r, null, 1));
  } else {
    console.error('Unknown command: ' + cmd);
    process.exit(1);
  }
} catch (e) {
  console.error(String(e.stack || e));
  process.exitCode = 1;
}
srv.close();
