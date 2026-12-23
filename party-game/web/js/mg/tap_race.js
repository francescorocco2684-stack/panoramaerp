import { h, set } from '../dom.js';
import { timerBar, pad, drawAnimal, DEMO, label, box, finger } from './kit.js';

function lane(c, x, y, w, progress, animal, color, name, size) {
  c.fillStyle = 'rgba(255,255,255,.7)'; c.fillRect(x, y - size * .5, w, size);
  c.fillStyle = color; c.fillRect(x, y + size * .38, w * progress, size * .12);
  drawAnimal(c, animal, x + size * .6 + (w - size * 1.2) * progress, y - Math.abs(Math.sin(progress * 60)) * size * .15, size, color);
  if (name) { c.textAlign = 'right'; c.textBaseline = 'middle'; c.font = `bold ${Math.min(36, size * .5)}px "Trebuchet MS", system-ui, sans-serif`; c.fillStyle = '#2b2233'; c.fillText(name, x - 16, y); }
}

export default {
  demo(c, t, w, h_) {
    DEMO.forEach(([animal, color], i) => lane(c, 40, 60 + i * 75, 640, (t * (.11 + i * .012)) % 1, animal, color, '', 62));
    box(c, 720, 140, 140, 140, '#ff7a1a', 70); finger(c, 790, 220, t * 8 % 1 < .5);
    label(c, '🏁', 690, 370, 60);
  },
  tv(root) {
    const canvas = h('canvas', { width: 1800, height: 880 });
    root.append(canvas);
    const c = canvas.getContext('2d');
    return {
      update(d, { players }) {
        c.clearRect(0, 0, 1800, 880);
        const ids = Object.keys(d.taps).map(Number), size = Math.min(110, 850 / ids.length - 8);
        ids.forEach((id, i) => {
          const p = players.get(id);
          if (p) lane(c, 320, 20 + (i + .5) * (850 / ids.length), 1380, Math.min(1, d.taps[id] / d.goal), p.animal, p.color, p.name, size);
        });
        label(c, '🏁', 1750, 440, 80);
      },
      destroy() {},
    };
  },
  phone(root, api) {
    const bar = timerBar(api), count = h('div', { class: 'huge' }, '0');
    const button = pad('TAP!', () => { api.send({ a: 'tap' }); api.vibrate(8); });
    root.append(bar.el, count, button);
    return {
      update(d) {
        bar.set(d.deadline);
        set(count, `${d.taps} / ${d.goal}`);
        button.disabled = d.taps >= d.goal;
        if (d.taps >= d.goal) set(button, 'Arrivato!');
      },
      destroy: () => bar.stop(),
    };
  },
};
