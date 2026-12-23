import { h, set, fill, keyed } from '../dom.js';
import { drawAnimal, label, box, finger, DEMO } from './kit.js';
import { avatar } from '../animals.js';

function circle(c, players, ids, out, holder, blown, cx, cy, r, size, t) {
  ids.forEach((id, i) => {
    const p = players.get(id);
    if (!p) return;
    const a = i / ids.length * Math.PI * 2 - Math.PI / 2, x = cx + Math.cos(a) * r * 1.9, y = cy + Math.sin(a) * r;
    c.globalAlpha = out.includes(id) && id !== blown ? .25 : 1;
    drawAnimal(c, p.animal, x, y, size, p.color);
    c.globalAlpha = 1;
    label(c, p.name, x, y + size * .75, size * .25);
    if (id === holder) label(c, '💣', x + size * .55, y - size * .4 + Math.sin(t * 12) * 6, size * .8);
    if (id === blown) label(c, '💥', x, y, size * 1.4);
  });
}

export default {
  demo(c, t) {
    const players = new Map(DEMO.map(([animal, color], i) => [i, { animal, color, name: '' }]));
    const step = Math.floor(t / 1.2) % 7, boom = step === 6;
    circle(c, players, [0, 1, 2, 3], [], boom ? null : step % 4, boom ? 2 : null, 450, 200, 140, 90, t);
    label(c, 'Passala!', 450, 200, 40);
  },
  tv(root) {
    const canvas = h('canvas', { width: 1800, height: 880 });
    root.append(canvas);
    const c = canvas.getContext('2d');
    let d = null, players = null, raf = 0;
    const frame = now => {
      raf = requestAnimationFrame(frame);
      if (!d) return;
      c.clearRect(0, 0, 1800, 880);
      circle(c, players, d.pids, d.out, d.holder, d.blown, 900, 420, 320, 140, now / 1000);
      const p = players.get(d.holder);
      label(c, d.blown !== null ? 'BOOM!' : p ? `La bomba è di ${p.name}` : '', 900, 420, 56);
    };
    raf = requestAnimationFrame(frame);
    return {
      update(data, ctx) { d = data; players = ctx.players; },
      destroy() { cancelAnimationFrame(raf); },
    };
  },
  phone(root, api) {
    const head = h('h2'), body = h('div', { class: 'grow' });
    root.append(head, body);
    const changed = keyed();
    let hits = 0;
    return {
      update(d, { players, you }) {
        const mine = d.holder === you;
        changed([d.holder, d.serial, d.passed, d.isOut, d.alive, d.blasts], () => {
          root.style.background = mine ? '#ff9b9b' : '';
          hits = d.hits || 0;
          if (d.isOut) { set(head, 'La bomba ti è scoppiata in mano!'); return fill(body, h('div', { class: 'huge' }, '💥')); }
          if (!mine) {
            const p = players.get(d.holder);
            set(head, p ? `La bomba è di ${p.name}` : 'BOOM!');
            return fill(body, h('div', { class: 'huge' }, p ? '😅' : '💥'));
          }
          api.vibrate([200, 80, 200]);
          if (d.passed) {
            set(head, '💣 A chi la passi?');
            return fill(body, h('div', { class: 'list' }, d.alive.filter(id => id !== you).map(id => {
              const p = players.get(id);
              return p && h('button', { class: 'person', style: 'min-height:56px', onclick: () => api.send({ a: 'pass', to: id, s: d.serial }) }, avatar(p.animal, p.color, 36), h('span', { class: 'name' }, p.name));
            })));
          }
          set(head, '💣 Colpisci i 3 bersagli!');
          const area = h('div', { style: 'position:relative;width:100%;height:100%;min-height:300px;touch-action:none' });
          const serial = d.serial;
          const target = i => {
            const [x, y] = d.spots[i];
            area.append(h('button', {
              class: 'primary target', style: `position:absolute;left:calc(${x}% - 42px);top:calc(${y}% - 42px);width:84px;height:84px;border-radius:50%;font-size:32px;padding:0`,
              onpointerdown: e => {
                e.preventDefault();
                e.currentTarget.remove();
                api.send({ a: 'hit', i, s: serial });
                hits = i + 1;
                // il prossimo compare dopo un attimo, in un altro punto
                if (hits < 3) setTimeout(() => { if (area.isConnected) target(hits); }, 450);
              },
            }, i + 1));
          };
          if (hits < 3) target(hits);
          fill(body, area);
          // la miccia parte solo quando la bomba è davvero sullo schermo
          requestAnimationFrame(() => api.send({ a: 'seen', s: serial }));
        });
      },
      destroy() { root.style.background = ''; },
    };
  },
};
