import { h, set } from '../dom.js';
import { timerBar, label, finger, drawAnimal } from './kit.js';
import { sensorBar, watchShake } from '../sensors.js';

function bottle(c, x, y, s, level, popped, t, color) {
  const shake = popped ? 0 : Math.sin(t * 40) * level * s * .04;
  c.save(); c.translate(x + shake, y);
  c.lineWidth = Math.max(3, s * .025); c.strokeStyle = '#2b2233'; c.lineJoin = 'round';
  const path = () => {
    c.beginPath(); c.moveTo(-s * .1, -s * .52); c.lineTo(s * .1, -s * .52); c.lineTo(s * .1, -s * .3);
    c.quadraticCurveTo(s * .25, -s * .2, s * .25, -s * .02); c.lineTo(s * .25, s * .45);
    c.quadraticCurveTo(s * .25, s * .5, s * .18, s * .5); c.lineTo(-s * .18, s * .5);
    c.quadraticCurveTo(-s * .25, s * .5, -s * .25, s * .45); c.lineTo(-s * .25, -s * .02);
    c.quadraticCurveTo(-s * .25, -s * .2, -s * .1, -s * .3); c.closePath();
  };
  path(); c.fillStyle = '#d5f5e3'; c.fill();
  c.save(); path(); c.clip(); c.fillStyle = color; c.fillRect(-s * .3, s * .5 - level * s * 1.02, s * .6, s * 1.1); c.restore();
  path(); c.stroke();
  c.fillStyle = '#c47d3a';
  const cork = popped ? -s * .85 : -s * .6;
  c.fillRect(-s * .08, cork, s * .16, s * .09); c.strokeRect(-s * .08, cork, s * .16, s * .09);
  if (popped) label(c, '💦', 0, -s * .62, s * .25);
  c.restore();
}

export default {
  demo(c, t) {
    const level = (t % 3) / 2.6;
    bottle(c, 450, 240, 320, Math.min(1, level), level >= 1, t, '#ff7a1a');
    c.save(); c.translate(200 + Math.sin(t * 18) * 30, 210); label(c, '📱', 0, 0, 120); c.restore();
    finger(c, 700 + Math.sin(t * 14) * 60, 210, true);
  },
  tv(root) {
    const canvas = h('canvas', { width: 1800, height: 850 });
    root.append(canvas);
    const c = canvas.getContext('2d');
    let d = null, players = null, raf = 0;
    const frame = now => {
      raf = requestAnimationFrame(frame);
      if (!d) return;
      c.clearRect(0, 0, 1800, 850);
      const n = d.pids.length, cols = n > 5 ? 5 : n, rows = Math.ceil(n / cols), size = rows > 1 ? 250 : 430;
      d.pids.forEach((id, i) => {
        const p = players.get(id);
        if (!p) return;
        const x = 900 + (i % cols - (cols - 1) / 2) * 340, y = (850 / rows) * (Math.floor(i / cols) + .5);
        bottle(c, x, y - 10, size, d.pressure[id] / d.goal, d.finished.includes(id), now / 1000, p.color);
        drawAnimal(c, p.animal, x - size * .36, y + size * .3, 80, p.color);
        label(c, p.name, x, y + size * .6, 32);
      });
    };
    raf = requestAnimationFrame(frame);
    return {
      update(data, ctx) { d = data; players = ctx.players; },
      destroy() { cancelAnimationFrame(raf); },
    };
  },
  phone(root, api) {
    const bar = timerBar(api), head = h('h2', null, 'Scuoti o sfrega!');
    const canvas = h('canvas', { width: 600, height: 760, class: 'pad', style: 'width:100%;height:100%;min-height:0;flex:1;background:#fff;border:3px solid #2b2233;object-fit:contain' });
    let pending = 0, travelled = 0, last = null, d = null, raf = 0, color = '#ff7a1a', stop = null, sentAt = 0;
    const sensor = sensorBar(() => { stop?.(); stop = watchShake(force => { pending += force; }); });
    root.append(bar.el, head, canvas, sensor);
    const c = canvas.getContext('2d');
    canvas.addEventListener('pointerdown', e => { e.preventDefault(); canvas.setPointerCapture?.(e.pointerId); last = [e.clientX, e.clientY]; });
    canvas.addEventListener('pointermove', e => {
      if (!last) return;
      travelled += Math.hypot(e.clientX - last[0], e.clientY - last[1]);
      last = [e.clientX, e.clientY];
      while (travelled > 90) { travelled -= 90; pending += 1; }
    });
    const up = () => { last = null; };
    canvas.addEventListener('pointerup', up);
    canvas.addEventListener('pointercancel', up);
    const frame = now => {
      raf = requestAnimationFrame(frame);
      if (!d) return;
      if (pending > 0 && now - sentAt > 110) {
        const n = Math.min(3, pending);
        sentAt = now; pending = 0;
        api.send({ a: 'shake', n: +n.toFixed(2) });
        api.vibrate(20);
      }
      c.clearRect(0, 0, 600, 760);
      const level = d.pressure / d.goal;
      bottle(c, 300, 410, 620, level, level >= 1, now / 1000, color);
      label(c, `${Math.round(level * 100)}%`, 500, 80, 60);
    };
    raf = requestAnimationFrame(frame);
    return {
      update(data, { players, you }) {
        d = data; color = players.get(you)?.color || color;
        bar.set(d.deadline);
        if (d.pressure >= d.goal) set(head, 'BOTTO! 🍾');
      },
      destroy() { cancelAnimationFrame(raf); stop?.(); bar.stop(); },
    };
  },
};
