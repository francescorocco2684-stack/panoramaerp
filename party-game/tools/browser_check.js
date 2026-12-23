// Partita intera in Chromium: una TV 1920x1080 e alcuni telefoni emulati.
//   node tools/browser_check.js [--out cartella] [--speed 3] [--minigames a,b] [--phones 3]
// Salva uno screenshot per ogni schermata nuova, e fallisce su errori in console
// o richieste verso l'esterno. PYTHON indica l'interprete da usare.
const { chromium, devices } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

const args = Object.fromEntries(process.argv.slice(2).reduce((a, v, i, all) => (v.startsWith('--') ? [...a, [v.slice(2), all[i + 1]]] : a), []));
const out = args.out || path.join(__dirname, '..', 'screenshots');
const speed = +(args.speed || 3), count = +(args.phones || 3);
const port = +(args.port || 8771);
const NAMES = ['Marta', 'Luca', 'Giulia', 'Francesco', 'Anna', 'Pietro', 'Sofia', 'Marco', 'Elisa', 'Davide'];
fs.mkdirSync(out, { recursive: true });

const problems = [];
const shots = new Set();
async function shot(page, name) {
  if (shots.has(name)) return;
  shots.add(name);
  await page.screenshot({ path: path.join(out, name + '.png') });
}
function watch(page, who) {
  page.on('console', m => { if (m.type() === 'error') problems.push(`${who}: ${m.text()}`); });
  page.on('pageerror', e => problems.push(`${who}: ${e.stack || e}`));
  page.on('request', r => { const u = new URL(r.url()); if (!['127.0.0.1', ''].includes(u.hostname) && u.protocol !== 'data:') problems.push('richiesta esterna: ' + r.url()); });
}
const state = page => page.evaluate(() => window.partyState || null).catch(() => null);
const visible = async (page, sel) => (await page.locator(sel).count()) > 0 && page.locator(sel).first().isVisible();
async function tap(page, sel) {
  const el = page.locator(sel).first();
  try { if (await el.count() && await el.isVisible() && await el.isEnabled()) { await el.click({ timeout: 500, force: true }); return true; } } catch { /* sparito nel frattempo */ }
  return false;
}

const { playMinigame } = require('./browser_inputs');

async function drive(page, index, s, memory) {
  if (s.phase === 'prelobby') {
    await shot(page, `phone-prelobby-${s.mg.id}`);
    if (index === 0 && memory.seen !== s.mg.id) return;       // lascia vedere la pre-lobby
    await tap(page, 'button:has-text("Pronto")');
  } else if (s.phase === 'minigame' && s.data) {
    await playMinigame(page, s, { tap, shot, index, memory });
  } else if (s.phase === 'turn') {
    if (s.duel && s.duel.pids.includes(s.you)) {
      await shot(page, s.duel.done ? 'phone-duel-end' : 'phone-duel');
      if (s.duel.green) await page.locator('.pad').first().dispatchEvent('pointerdown').catch(() => {});
      return;
    }
    if (s.me?.mustDiscard) { await shot(page, 'phone-discard'); await tap(page, '#app .person'); return; }
    if (s.turn.pid !== s.you) { await shot(page, 'phone-waiting'); if (s.me?.inventory.length) await shot(page, 'phone-waiting-items'); return; }
    if (s.turn.busy) return;
    if (s.turn.step === 'action') {
      await shot(page, 'phone-turn');
      if (s.me.inventory.length && !s.turn.itemUsed && Math.random() < .7) {
        if (!await tap(page, 'button:has-text("Usa oggetto")')) return;
        await shot(page, 'phone-item-list');
        await page.locator('.sheet .item').first().click({ timeout: 500 }).catch(() => {});
        const title = await page.locator('.sheet h1').first().textContent({ timeout: 500 }).catch(() => '');
        const kind = await page.evaluate(() => document.querySelector('.sheet canvas.fit') ? 'square' : document.querySelector('.sheet .person') ? 'player' : document.querySelector('.sheet .values') ? 'value' : 'plain');
        await page.waitForTimeout(100);
        await shot(page, 'phone-item-' + kind);
        if (kind === 'square') {
          const b = await page.locator('.sheet canvas.fit').boundingBox();
          for (let i = 0; i < 25 && b; i++) {
            await page.mouse.click(b.x + Math.random() * b.width, b.y + Math.random() * b.height);
            if (await tap(page, '.sheet button:has-text("Piazza qui")')) return;
          }
        } else if (kind === 'player') await tap(page, '.sheet .person:not([disabled])');
        else if (kind === 'value') await tap(page, '.sheet .values button >> nth=5');
        else await tap(page, '.sheet button:has-text("Usa")');
        await tap(page, '.sheet button:has-text("Chiudi")');
        return title;
      }
      await tap(page, 'button:has-text("Lancia il dado")');
    } else if (s.turn.step === 'choice') { await shot(page, 'phone-choice'); await tap(page, '.arrows button'); }
    else if (s.turn.step === 'duel') { await shot(page, 'phone-duel-choose'); await tap(page, '#app .person'); }
  } else if (s.phase === 'results') {
    await shot(page, 'phone-results');
    if (s.me?.mustDiscard) { await shot(page, 'phone-discard'); await tap(page, '#app .person'); }
  } else if (s.phase === 'end') await shot(page, 'phone-end');
}

(async () => {
  const server = spawn(process.env.PYTHON || 'python3', ['run.py', '--no-browser', '--ip', '127.0.0.1', '--port', String(port), '--speed', String(speed),
    ...(args.minigames ? ['--minigames', args.minigames] : [])], { cwd: path.join(__dirname, '..') });
  let log = '';
  server.stdout.on('data', d => { log += d; });
  server.stderr.on('data', d => { log += d; });
  const browser = await chromium.launch();
  try {
    await new Promise(r => setTimeout(r, 1500));
    const url = `http://127.0.0.1:${port}/`;
    const tv = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
    watch(tv, 'tv');
    await tv.goto(url + 'tv');
    const phones = [];
    for (let i = 0; i < count; i++) {
      const device = devices[['iPhone 13', 'Pixel 7', 'iPhone SE'][i % 3]];
      const context = await browser.newContext({ ...device });
      const page = await context.newPage();
      watch(page, 'tel' + i);
      await page.goto(url);
      await page.waitForSelector('input');
      if (i === 0) await shot(page, 'phone-join');
      await page.fill('input', NAMES[i]);
      await page.click('button:has-text("Entra in partita")');
      await page.waitForTimeout(300);
      phones.push(page);
    }
    await shot(tv, 'tv-lobby');
    await shot(phones[0], 'phone-lobby-host');
    await shot(phones[1], 'phone-lobby');
    await tap(phones[0], 'button:has-text("Impostazioni")');
    await shot(phones[0], 'phone-settings');
    await phones[0].locator('.settings').evaluate(el => { el.scrollTop = el.scrollHeight; });
    await shot(phones[0], 'phone-settings-bottom');
    await tap(phones[0], '.sheet button:has-text("Fatto")');
    await tap(tv, 'button:has-text("Impostazioni")');
    await shot(tv, 'tv-settings');
    const mode = args.mode || 'trophies';
    await tap(tv, `button[data-mode="${mode}"][data-target="${args.target || (mode === 'rounds' ? 10 : 1)}"]`);
    await tap(tv, 'button:has-text("Fatto")');
    await tap(tv, 'button:has-text("Attiva audio")');
    await tap(tv, 'button:has-text("Inizia!")');

    const memory = phones.map(() => ({}));
    const deadline = Date.now() + (+(args.timeout || 600)) * 1000;
    let reloaded = false, prelobbySince = 0, lastKey = '', turnsSeen = 0;
    while (true) {
      const s = await state(tv);
      if (s?.phase === 'turn') {
        const key = `${s.turn.n}`;
        if (key !== lastKey) { lastKey = key; turnsSeen++; }
        if (turnsSeen > 1) await shot(tv, 'tv-board');
        if (turnsSeen > 8) await shot(tv, 'tv-board-later');
        if (s.turn.step === 'choice') await shot(tv, 'tv-choice');
        if (s.duel) await shot(tv, s.duel.done ? 'tv-duel-end' : 'tv-duel');
        if (turnsSeen === 3 && !reloaded) { reloaded = true; await phones[1].reload(); await phones[1].waitForTimeout(500); await shot(phones[1], 'phone-reconnected'); }
      } else if (s?.phase === 'prelobby') {
        if (!prelobbySince) prelobbySince = Date.now();
        if (Date.now() - prelobbySince > 1200) { await shot(tv, `tv-prelobby-${s.mg.id}`); memory[0].seen = s.mg.id; }
        if (s.countdown) await shot(tv, 'tv-countdown');
      } else prelobbySince = 0;
      if (s?.phase === 'minigame') {
        const k = 'mg' + s.mg.n;
        memory.tv = memory.tv?.k === k ? memory.tv : { k, t: Date.now() };
        const age = (Date.now() - memory.tv.t) * speed / 1000;
        if (age > 5) await shot(tv, `tv-mg-${s.mg.id}`);
        if (age > 17) await shot(tv, `tv-mg-${s.mg.id}-late`);
      }
      if (s?.phase === 'results') { await tv.waitForTimeout(100); await shot(tv, 'tv-results'); }
      if (s?.phase === 'end') { await tv.waitForTimeout(1500); await shot(tv, 'tv-end'); }
      for (let i = 0; i < phones.length; i++) {
        const ps = await state(phones[i]);
        if (ps) await drive(phones[i], i, ps, memory[i]).catch(e => problems.push(`guida tel${i}: ${e.message}`));
      }
      if (s?.phase === 'end') break;
      if (Date.now() > deadline) { problems.push(`tempo scaduto in ${s?.phase} round ${s?.round}`); break; }
      await tv.waitForTimeout(60);
    }
  } catch (e) { problems.push(String(e.stack || e)); }
  await browser.close();
  server.kill();
  if (/Traceback|Exception/.test(log)) problems.push('log del server:\n' + log.slice(-3000));
  console.log(`${shots.size} screenshot in ${out}`);
  console.log([...new Set(problems)].slice(0, 30).join('\n') || 'Nessun errore.');
  process.exit(problems.length ? 1 : 0);
})();
