import { h, set, fill } from '../dom.js';
import { timerBar, pad, chip, label, box, finger, drawAnimal, DEMO } from './kit.js';

function dragon(c, x, y, s, shield, t, hurt) {
  c.save(); c.translate(x, y + Math.sin(t * 2.4) * s * .02); c.scale(s / 200, s / 200);
  c.lineWidth = 5; c.strokeStyle = '#2b2233'; c.lineJoin = 'round';
  const shape = (color, pts) => { c.beginPath(); c.moveTo(...pts[0]); for (let i = 1; i < pts.length; i++) c.lineTo(...pts[i]); c.closePath(); c.fillStyle = color; c.fill(); c.stroke(); };
  const oval = (color, px, py, rx, ry) => { c.beginPath(); c.ellipse(px, py, rx, ry, 0, 0, 7); c.fillStyle = color; c.fill(); c.stroke(); };
  const flap = Math.sin(t * 5) * 14;
  for (const k of [-1, 1]) shape('#8e5bd0', [[k * 55, -10], [k * 170, -80 + flap], [k * 150, -20 + flap], [k * 180, 10 + flap], [k * 130, 10], [k * 140, 55], [k * 60, 40]]);
  oval(hurt ? '#ff8f7a' : '#4fbf5b', 0, 35, 70, 75);
  oval('#f6e58d', 0, 50, 40, 52);
  for (const k of [-1, 1]) { shape('#f6e58d', [[k * 30, -105], [k * 62, -140], [k * 52, -88]]); oval('#4fbf5b', k * 38, 105, 28, 16); }
  oval(hurt ? '#ff8f7a' : '#4fbf5b', 0, -55, 62, 52);
  for (const k of [-1, 1]) { oval('#fff', k * 25, -68, 16, 18); oval('#2b2233', k * 23, -65, 6, 8); }
  oval('#7ddc7a', 0, -32, 36, 22);
  for (const k of [-1, 1]) oval('#2b2233', k * 12, -36, 4, 5);
  c.beginPath(); c.arc(0, -30, 20, .3, Math.PI - .3); c.stroke();
  if (shield) {
    c.globalAlpha = .85; c.lineWidth = 8;
    shape('#5ec8ff', [[-105, -70], [0, -100], [105, -70], [90, 60], [0, 125], [-90, 60]]);
    c.globalAlpha = 1;
    label(c, '🛡️', 0, 0, 80);
  }
  c.restore();
}

export default {
  demo(c, t) {
    const shield = t % 4 > 2.4;
    dragon(c, 450, 200, 260, shield, t, !shield && t * 8 % 1 < .3);
    label(c, shield ? 'STOP!' : 'Colpisci!', 450, 385, 48, shield ? '#e03a4e' : '#27a844');
    DEMO.forEach(([a, color], i) => drawAnimal(c, a, i < 2 ? 80 + i * 90 : 650 + (i - 2) * 90, 310 - (shield ? 0 : Math.abs(Math.sin(t * 9 + i)) * 25), 70, color));
  },
  tv(root) {
    const canvas = h('canvas', { width: 1800, height: 560 }), chips = h('div', { class: 'chips' });
    root.append(canvas, chips);
    const c = canvas.getContext('2d');
    let d = null, players = null, raf = 0, total = 0, hurtUntil = 0;
    const frame = now => {
      raf = requestAnimationFrame(frame);
      if (!d) return;
      c.clearRect(0, 0, 1800, 560);
      dragon(c, 900, 290, 380, d.shield, now / 1000, now < hurtUntil);
      label(c, d.shield ? 'SCUDO ALZATO!' : 'ALL\'ATTACCO!', 320, 140, 70, d.shield ? '#e03a4e' : '#27a844');
      label(c, `${d.total} colpi`, 1500, 140, 64);
    };
    raf = requestAnimationFrame(frame);
    return {
      update(data, ctx) {
        d = data; players = ctx.players;
        if (d.total > total) hurtUntil = performance.now() + 90;
        total = d.total;
        fill(chips, d.pids.map(id => {
          const p = players.get(id);
          return p && chip(p, `${p.name} ${d.damage[id]} · HP ${d.hp[id]}/${d.maxHp}`, d.hp[id] ? '' : 'out', 44);
        }));
      },
      destroy() { cancelAnimationFrame(raf); },
    };
  },
  phone(root, api) {
    const bar = timerBar(api), stats = h('h2');
    let d = null, raf = 0, up = false;
    const button = pad('COLPISCI!', () => { if (d?.hp > 0) { api.send({ a: 'tap' }); if (!up) api.vibrate(8); } }, 'good');
    root.append(bar.el, stats, button);
    const frame = () => {
      raf = requestAnimationFrame(frame);
      if (!d) return;
      // lo scudo si calcola sull'orologio del server, senza attendere messaggi
      const now = api.now(), active = d.shields.some(([a, b]) => now >= a && now < b);
      if (active !== up) { up = active; if (up) api.vibrate([150]); }
      set(button, d.hp <= 0 ? 'Fuori combattimento' : up ? '🛡️ FERMO!' : 'COLPISCI!');
      button.className = 'pad ' + (d.hp <= 0 ? 'secondary' : up ? 'danger' : 'good');
    };
    raf = requestAnimationFrame(frame);
    return {
      update(data) {
        d = data;
        bar.set(d.deadline);
        set(stats, `${d.damage} danni · HP ${d.hp}/${d.maxHp}`);
      },
      destroy() { cancelAnimationFrame(raf); bar.stop(); },
    };
  },
};
