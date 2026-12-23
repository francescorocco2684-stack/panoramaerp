// Come il controllo automatico gioca ai minigiochi nei telefoni veri del browser.
const press = (page, sel) => page.locator(sel).first().dispatchEvent('pointerdown', {}, { timeout: 300 }).catch(() => {});

const HANDLERS = {
  async tap_race(page) { for (let i = 0; i < 4; i++) await press(page, '.pad'); },
};

async function playMinigame(page, s, helpers) {
  const { shot, memory, index } = helpers;
  const key = 'n' + s.mg.n;
  if (memory.key !== key) { memory.key = key; memory.t = Date.now(); memory.data = {}; }
  if (Date.now() - memory.t > 900 && index < 2) await shot(page, `phone-mg-${s.mg.id}${index ? '-b' : ''}`);
  await HANDLERS[s.mg.id]?.(page, s, helpers);
}
module.exports = { playMinigame, press };
