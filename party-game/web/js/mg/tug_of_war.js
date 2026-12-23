import { h, set, fill, keyed } from '../dom.js';
import { timerBar, pad, drawAnimal, label, box, finger, DEMO } from './kit.js';

const TEAM = [{ name: 'Squadra rossa', color: '#e6394a' }, { name: 'Squadra blu', color: '#1d8fe1' }];

// `shift` va da -1 (vince la sinistra, squadra 0) a 1
function rope(c, W, y, shift, left, right, size) {
  const mid = W / 2 + shift * W * .22;
  c.strokeStyle = '#8a5a2b'; c.lineWidth = size * .14; c.beginPath(); c.moveTo(W * .04, y); c.lineTo(W * .96, y); c.stroke();
  c.strokeStyle = '#2b2233'; c.lineWidth = 6; c.setLineDash([14, 14]); c.beginPath(); c.moveTo(W / 2, y - size * 1.2); c.lineTo(W / 2, y + size * 1.2); c.stroke(); c.setLineDash([]);
  label(c, '🎀', mid, y, size * .9);
  [left, right].forEach((team, side) => team.forEach((p, i) => {
    const col = Math.floor(i / 2), row = team.length > 1 ? i % 2 : .5;
    const x = mid + (side ? 1 : -1) * (size * 1.3 + col * size * 1.15), dy = (row - .5) * size * 1.3;
    drawAnimal(c, p.animal, x, y + dy, size, p.color);
    if (p.name) label(c, p.name, x, y + dy + size * .72, size * .24);
  }));
}

export default {
  demo(c, t) {
    const [a, b, d, e] = DEMO.map(([animal, color]) => ({ animal, color }));
    rope(c, 900, 210, Math.sin(t * 1.7) * .4, [a, b], [d, e], 80);
    label(c, 'Tira più forte!', 450, 370, 36);
  },
  tv(root) {
    const names = h('div', { style: 'display:flex;justify-content:space-between;width:1700px' }, TEAM.map(t => h('h2', { style: `color:${t.color}` }, t.name)));
    const canvas = h('canvas', { width: 1800, height: 700 });
    root.append(names, canvas);
    const c = canvas.getContext('2d');
    return {
      update(d, { players }) {
        c.clearRect(0, 0, 1800, 700);
        const sides = [0, 1].map(s => Object.keys(d.teams).filter(id => d.teams[id] === s).map(id => players.get(+id)).filter(Boolean));
        rope(c, 1800, 330, -Math.max(-1, Math.min(1, d.pull / d.goal)), sides[0], sides[1], 130);
      },
      destroy() {},
    };
  },
  phone(root, api) {
    const bar = timerBar(api), head = h('h2'), count = h('div', { class: 'huge' });
    const button = pad('TIRA!', () => { api.send({ a: 'tap' }); api.vibrate(8); });
    root.append(bar.el, head, count, button);
    return {
      update(d) {
        bar.set(d.deadline);
        const team = TEAM[d.team] || TEAM[0];
        set(head, team.name);
        head.style.color = team.color;
        button.style.background = team.color;
        set(count, `${d.taps} tocchi`);
      },
      destroy: () => bar.stop(),
    };
  },
};
