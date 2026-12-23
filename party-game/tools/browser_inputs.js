// Come il controllo automatico gioca ai minigiochi nei telefoni veri del browser.
const press = (page, sel) => page.locator(sel).first().dispatchEvent('pointerdown', {}, { timeout: 300 }).catch(() => {});

const HANDLERS = {
  async tap_race(page) { for (let i = 0; i < 4; i++) await press(page, '.pad'); },
  async tug_of_war(page, s) { for (let i = 0; i < 1 + s.data.team * 2; i++) await press(page, '.pad'); },
  async reflex(page, s) { if (s.data.stage === 'green' && !s.data.mine) { await page.waitForTimeout(120); await press(page, '.pad.good'); } },
  async quiz(page, s, { tap }) { if (s.data.stage === 'ask' && s.data.mine === null && Math.random() < .2) await tap(page, `.opts button >> nth=${Math.floor(Math.random() * 4)}`); },
  async trap_doors(page, s, { tap }) { if (s.data.stage === 'choose' && !s.data.isOut && s.data.mine === null) await tap(page, `.opts button >> nth=${Math.floor(Math.random() * s.data.doors)}`); },
  async hot_potato(page, s, { tap, shot }) {
    const d = s.data;
    if (d.holder !== s.you) return;
    await shot(page, d.passed ? 'phone-potato-pass' : `phone-potato-${d.challenge.type}`);
    if (d.passed) await tap(page, '.grow .person');
    else if (d.challenge.type === 'sum') await tap(page, `.grow .row button >> nth=${Math.floor(Math.random() * 3)}`);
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
