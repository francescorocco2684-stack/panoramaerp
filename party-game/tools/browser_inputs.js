// Come il controllo automatico gioca ai minigiochi nei telefoni veri del browser.
const press = (page, sel) => page.locator(sel).first().dispatchEvent('pointerdown', {}, { timeout: 300 }).catch(() => {});

const HANDLERS = {
  async tilt_ball(page) {
    const b = await page.locator('.stick').boundingBox();
    if (!b) return;
    const [dx, dy] = [[1, 0], [0, 1], [-1, 0], [0, 1], [1, 0]][Math.floor(Math.random() * 5)];
    await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2);
    await page.mouse.down();
    await page.mouse.move(b.x + b.width / 2 + dx * 60, b.y + b.height / 2 + dy * 60);
    await page.waitForTimeout(150);
    await page.mouse.up();
  },
  async shake_bottle(page) {
    const b = await page.locator('canvas.pad').boundingBox();
    if (!b) return;
    await page.mouse.move(b.x + 20, b.y + b.height / 2);
    await page.mouse.down();
    for (let i = 0; i < 6; i++) await page.mouse.move(b.x + (i % 2 ? 20 : b.width - 20), b.y + b.height / 2, { steps: 3 });
    await page.mouse.up();
  },
  async dragon(page) { for (let i = 0; i < 3; i++) await press(page, '.pad.good'); },
  async price_guess(page, s, { tap, shot }) {
    if (s.data.stage !== 'ask' || s.data.mine !== null) return;
    await tap(page, `.keys button >> nth=${Math.floor(Math.random() * 9)}`);
    await tap(page, '.keys button[data-key="0"]');
    await shot(page, 'phone-price-typing');
    if (Math.random() < .3) await tap(page, 'button:has-text("Conferma")');
  },
  async liar(page, s, { tap, shot, index }) {
    const d = s.data;
    if (d.stage === 'write' && !d.mine && Math.random() < .3) {
      await page.locator('#app input').fill(['un tonno', 'sette', 'di legno'][index % 3], { timeout: 300 }).catch(() => {});
      await tap(page, 'button:has-text("Invia la bugia")');
    } else if (d.stage === 'vote') {
      await shot(page, 'phone-liar-vote');
      if (d.vote === null && Math.random() < .3) await tap(page, '.opts button:not([disabled])');
    } else if (d.stage === 'reveal') await shot(page, 'phone-liar-reveal');
  },
  async draw_guess(page, s, { tap, shot, memory }) {
    const d = s.data;
    if (d.drawer === s.you) {
      if (d.stage === 'choose') { await shot(page, 'phone-draw-choose'); await page.waitForTimeout(150); await tap(page, '.opts button'); return; }
      if (d.stage !== 'draw') return;
      const b = await page.locator('canvas.draw').boundingBox();
      if (!b) return;
      memory.data.word = d.word;
      await page.mouse.move(b.x + b.width * (.2 + Math.random() * .6), b.y + b.height * (.2 + Math.random() * .6));
      await page.mouse.down();
      for (let i = 0; i < 4; i++) await page.mouse.move(b.x + b.width * Math.random(), b.y + b.height * Math.random(), { steps: 6 });
      await page.mouse.up();
      await shot(page, 'phone-draw-canvas');
    } else if (d.stage === 'draw' && !d.mine && Math.random() < .08) {
      await shot(page, 'phone-draw-guess');
      await page.locator('#app input').fill(Math.random() < .5 ? 'gatto' : 'una casa', { timeout: 300 }).catch(() => {});
      await tap(page, 'button:has-text("Prova")');
    }
  },
  async tap_race(page) { for (let i = 0; i < 4; i++) await press(page, '.pad'); },
  async tug_of_war(page, s) { for (let i = 0; i < 1 + s.data.team * 2; i++) await press(page, '.pad'); },
  async reflex(page, s) { if (s.data.stage === 'green' && !s.data.mine) { await page.waitForTimeout(120); await press(page, '.pad.good'); } },
  async quiz(page, s, { tap }) { if (s.data.stage === 'ask' && s.data.mine === null && Math.random() < .2) await tap(page, `.opts button >> nth=${Math.floor(Math.random() * 4)}`); },
  async trap_doors(page, s, { tap }) { if (s.data.stage === 'choose' && !s.data.isOut && s.data.mine === null) await tap(page, `.opts button >> nth=${Math.floor(Math.random() * s.data.doors)}`); },
  async hot_potato(page, s, { tap, shot }) {
    const d = s.data;
    if (d.holder !== s.you) return;
    await shot(page, d.passed ? 'phone-potato-pass' : 'phone-potato-targets');
    if (d.passed) await tap(page, '.grow .person');
    else await press(page, '.target');
  },
  async memory(page, s, { memory }) {
    const d = s.data;
    if (d.stage === 'show') memory.data.seq = d.sequence;
    else if (d.stage === 'input' && !d.isOut && d.progress < d.length && memory.data.seq) {
      const color = s.you === 1 || Math.random() < .95 ? memory.data.seq[d.progress] : 0;
      await press(page, `[data-color="${color}"]`);
    }
  },
};

async function playMinigame(page, s, helpers) {
  const { shot, memory, index } = helpers;
  const key = 'n' + s.mg.n;
  if (memory.key !== key) { memory.key = key; memory.t = Date.now(); memory.data = {}; }
  if (Date.now() - memory.t > 900 && index < 2) await shot(page, `phone-mg-${s.mg.id}${index ? '-b' : ''}`);
  await HANDLERS[s.mg.id]?.(page, s, helpers);
}
module.exports = { playMinigame, press };
