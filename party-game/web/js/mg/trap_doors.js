import { h, set, fill, keyed } from '../dom.js';
import { timerBar, chip, box, label, finger, drawAnimal } from './kit.js';
import { avatar } from '../animals.js';

const COLORS = ['#e6394a', '#1d8fe1', '#2fb344', '#9b4dca'];
function door(c, x, y, w, h_, i, open, trapped) {
  box(c, x, y, w, h_, open ? '#2b2233' : COLORS[i], 16);
  if (!open) {
    c.fillStyle = '#ffd23f'; c.beginPath(); c.arc(x + w * .8, y + h_ * .55, w * .06, 0, 7); c.fill();
    label(c, String(i + 1), x + w / 2, y + h_ * .3, w * .35, '#fff');
  } else label(c, trapped ? '💥' : '✨', x + w / 2, y + h_ / 2, w * .5);
}

export default {
  demo(c, t) {
    const k = t % 4, open = k > 2.4;
    [0, 1, 2].forEach(i => door(c, 150 + i * 220, 60, 160, 240, i, open, i === 1));
    drawAnimal(c, 'gatto', 230, 350, 80, '#e6394a');
    drawAnimal(c, 'rana', 450, open ? 350 + Math.min(200, (k - 2.4) * 250) : 350, 80, '#2fb344');
    drawAnimal(c, 'volpe', 670, 350, 80, '#f5b700');
    if (!open) finger(c, 230, 260, k > 1 && k < 1.4);
  },
  tv(root, api) {
    const head = h('h2');
    const canvas = h('canvas', { width: 1800, height: 700 });
    const chips = h('div', { class: 'chips' });
    root.append(head, canvas, chips);
    const c = canvas.getContext('2d');
    return {
      update(d, { players }) {
        const reveal = d.stage === 'reveal';
        set(head, reveal ? 'Si aprono le porte…' : `Turno ${d.round}: scegliete una porta!`);
        c.clearRect(0, 0, 1800, 700);
        const w = 270, gap = 110, x0 = 900 - (d.doors * w + (d.doors - 1) * gap) / 2;
        for (let i = 0; i < d.doors; i++) {
          const x = x0 + i * (w + gap);
          door(c, x, 30, w, 420, i, reveal, d.traps.includes(i));
          const inside = Object.entries(d.picks).filter(([, door_]) => door_ === i).map(([id]) => players.get(+id)).filter(Boolean);
          inside.forEach((p, n) => drawAnimal(c, p.animal, x + 55 + (n % 3) * 80, 530 + Math.floor(n / 3) * 90, 80, p.color));
        }
        fill(chips, d.pids.map(id => {
          const p = players.get(id);
          if (!p) return null;
          const alive = d.alive.includes(id);
          return chip(p, p.name + (!alive ? ' ✖' : !reveal && d.picked.includes(id) ? ' ✔' : ''), alive ? '' : 'out', 50);
        }));
      },
      destroy() {},
    };
  },
  phone(root, api) {
    const bar = timerBar(api), head = h('h2'), body = h('div', { class: 'grow' });
    root.append(bar.el, head, body);
    const changed = keyed();
    return {
      update(d) {
        if (d.deadline) bar.set(d.deadline);
        bar.el.style.visibility = d.deadline ? 'visible' : 'hidden';
        changed([d.stage, d.round, d.mine, d.isOut, d.traps], () => {
          if (d.isOut) { set(head, 'Sei caduto in trappola!'); fill(body, h('div', { class: 'huge' }, '💥')); return; }
          if (d.stage === 'reveal') { set(head, 'Salvo!'); fill(body, h('div', { class: 'huge' }, '✨')); return; }
          set(head, 'Quale porta?');
          fill(body, h('div', { class: 'opts two' }, Array.from({ length: d.doors }, (_, i) => h('button', {
            class: 'door', style: `background:${COLORS[i]};color:#fff;min-height:130px;font-size:48px;${d.mine === i ? 'outline:8px solid #2b2233' : d.mine !== null && d.mine !== undefined ? 'opacity:.45' : ''}`,
            onclick: () => api.send({ a: 'pick', door: i }),
          }, i + 1))), h('p', { class: 'muted' }, 'Puoi cambiare idea finché non si aprono.'));
        });
      },
      destroy: () => bar.stop(),
    };
  },
};
