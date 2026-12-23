import { h, set, fill, keyed } from '../dom.js';
import { timerBar, chip, box, finger } from './kit.js';

const COLORS = ['#e6394a', '#1d8fe1', '#2fb344', '#f5b700'];
const NAMES = ['rosso', 'blu', 'verde', 'giallo'];

// quale colore della sequenza è acceso adesso (-1 nessuno)
function lit(d, now) {
  if (d.stage !== 'show') return -1;
  const k = (now - d.showStart) / d.step;
  if (k < 0 || k >= d.sequence.length || k % 1 > .7) return -1;
  return d.sequence[Math.floor(k)];
}

export default {
  demo(c, t) {
    const seq = [0, 2, 1, 3], k = t % 6, on = k < 3.2 && k % .8 < .6 ? seq[Math.floor(k / .8)] : -1;
    const press = k >= 3.4 ? seq[Math.floor((k - 3.4) / .65)] : -1;
    COLORS.forEach((color, i) => {
      const x = 290 + (i % 2) * 170, y = 40 + Math.floor(i / 2) * 170;
      c.globalAlpha = on === i || press === i ? 1 : .35;
      box(c, x, y, 150, 150, color, 24);
      c.globalAlpha = 1;
      if (press === i) finger(c, x + 90, y + 100, (k - 3.4) % .65 < .3);
    });
  },
  tv(root, api) {
    const head = h('div', { class: 'question' });
    const squares = COLORS.map(color => h('div', { style: `width:300px;height:220px;border-radius:40px;border:6px solid #2b2233;background:${color};opacity:.3` }));
    const chips = h('div', { class: 'chips' });
    root.append(head, h('div', { style: 'display:flex;gap:40px' }, squares), chips);
    let d = null, raf = 0;
    const frame = () => {
      raf = requestAnimationFrame(frame);
      if (!d) return;
      const on = lit(d, api.now());
      squares.forEach((el, i) => { el.style.opacity = on === i ? '1' : '.3'; el.style.transform = on === i ? 'scale(1.1)' : ''; });
    };
    frame();
    return {
      update(data, { players }) {
        d = data;
        set(head, d.stage === 'show' ? `Guardate: ${d.length} colori` : d.stage === 'input' ? 'Ripetete la sequenza!' : 'Fatto!');
        fill(chips, d.pids.map(id => {
          const p = players.get(id);
          if (!p) return null;
          const out = d.out.includes(id), done = d.progress[id] === d.length;
          return chip(p, p.name + (out ? ' ✖' : done ? ' ✔' : ''), out ? 'out' : done ? 'done' : '');
        }));
      },
      destroy() { cancelAnimationFrame(raf); },
    };
  },
  phone(root, api) {
    const bar = timerBar(api), head = h('h2');
    let d = null, raf = 0, last = -1, flash = -1, flashUntil = 0;
    const buttons = COLORS.map((color, i) => h('button', {
      'aria-label': NAMES[i], 'data-color': i, style: `background:${color};min-height:130px`,
      onpointerdown: e => {
        e.preventDefault();
        if (d?.stage !== 'input' || d.isOut) return;
        flash = i; flashUntil = performance.now() + 180;
        api.vibrate(15);
        api.send({ a: 'press', c: i });
      },
    }));
    const dots = h('p', { class: 'huge' });
    root.append(bar.el, head, h('div', { class: 'grow' }, h('div', { class: 'opts two' }, buttons), dots));
    const frame = () => {
      raf = requestAnimationFrame(frame);
      if (!d) return;
      const on = lit(d, api.now());
      if (on !== last) { last = on; if (on >= 0) api.vibrate(30); }
      buttons.forEach((b, i) => {
        const active = on === i || (flash === i && performance.now() < flashUntil);
        b.style.opacity = d.isOut ? '.15' : active ? '1' : d.stage === 'input' ? '.75' : '.3';
        b.style.transform = active ? 'scale(1.05)' : '';
      });
    };
    frame();
    return {
      update(data) {
        d = data;
        if (d.deadline) bar.set(d.deadline);
        bar.el.style.visibility = d.deadline ? 'visible' : 'hidden';
        set(head, d.isOut ? 'Sbagliato: sei fuori' : d.stage === 'show' ? 'Guarda…' : d.stage === 'input' ? 'Tocca a te!' : 'Ben fatto!');
        set(dots, d.isOut ? '' : d.stage === 'input' ? `${d.progress} / ${d.length}` : '');
      },
      destroy() { cancelAnimationFrame(raf); bar.stop(); },
    };
  },
};
