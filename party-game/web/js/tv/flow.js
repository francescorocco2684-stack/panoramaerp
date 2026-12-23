// Pre-lobby, minigioco, classifica e fine partita in TV.
import { h, clear, fill, keyed, set, GAME_NAME } from '../dom.js';
import { avatar } from '../animals.js';
import { sfx } from './sound.js';
import { minigame } from '../mg/index.js';

export function prelobby(root, api) {
  let state, stop = 0, module = null, id = null, counted = 0;
  const changed = keyed();
  const title = h('h1', { class: 'title' }), rules = h('ul', { class: 'rules' });
  const demo = h('canvas', { width: 900, height: 420, class: 'panel', style: 'padding:0' });
  const ready = h('div', { class: 'ready' }), count = h('div', { class: 'count hidden' });
  root.append(h('div', { class: 'layer center' }, title, h('div', { style: 'display:flex;gap:30px;align-items:stretch' },
    h('div', { class: 'panel', style: 'width:820px;display:flex;align-items:center' }, rules), demo),
    h('h2', null, 'Premi “Pronto” sul telefono'), ready, count));
  const start = performance.now();
  const ctx = demo.getContext('2d');
  const frame = t => {
    stop = requestAnimationFrame(frame);
    ctx.clearRect(0, 0, 900, 420);
    ctx.save(); module?.demo?.(ctx, (t - start) / 1000, 900, 420); ctx.restore();
    const left = state?.countdown ? Math.ceil((state.countdown - api.now()) / 1000) : 0;
    count.classList.toggle('hidden', !state?.countdown);
    if (state?.countdown) { set(count, Math.max(1, left)); if (left !== counted) { counted = left; left > 0 ? sfx.tick() : sfx.go(); } }
  };
  stop = requestAnimationFrame(frame);
  return {
    update(s) {
      state = s;
      if (s.mg.id !== id) { id = s.mg.id; module = null; minigame(id).then(m => { module = m; }); }
      changed([s.mg, s.ready, s.players], () => {
        title.textContent = s.mg.name;
        fill(rules, ...s.mg.rules.map(r => h('li', null, '• ' + r)));
        fill(ready, ...s.players.map(p => h('div', { class: 'r' + (s.ready.includes(p.id) ? '' : ' no') },
          avatar(p.animal, p.color, 90), h('span', null, p.name), h('span', null, s.ready.includes(p.id) ? '✔' : p.connected ? '…' : '📵'))));
      });
    },
    destroy() { cancelAnimationFrame(stop); },
  };
}

export function play(root, api) {
  let state, inner = null, raf = 0, n = null, pending = [];
  const title = h('h1', { class: 'title mgtitle' }), area = h('div', { class: 'mgarea' }), clock = h('div', { class: 'clock' });
  root.append(h('div', { class: 'layer' }, title, area, clock));
  const ctx = () => ({ players: new Map(state.players.map(p => [p.id, p])), api });
  const tick = () => {
    raf = requestAnimationFrame(tick);
    const deadline = state?.data?.deadline;
    clock.classList.toggle('hidden', !deadline);
    if (deadline) set(clock, Math.max(0, Math.ceil((deadline - api.now()) / 1000)));
  };
  tick();
  return {
    update(s) {
      state = s;
      if (s.mg.n !== n) {
        n = s.mg.n; inner?.destroy?.(); inner = null; clear(area); title.textContent = s.mg.name;
        minigame(s.mg.id).then(m => {
          if (n !== state.mg.n) return;
          inner = m.tv(area, api);
          inner.update(state.data, ctx());
          pending.forEach(msg => inner.message?.(msg)); pending = [];
        });
      } else inner?.update(s.data, ctx());
    },
    message: msg => inner ? inner.message?.(msg) : pending.push(msg),
    destroy() { cancelAnimationFrame(raf); inner?.destroy?.(); },
  };
}

export function results(root, api) {
  const changed = keyed();
  const box = h('div', { class: 'layer center' });
  root.append(box);
  sfx.fanfare();
  return {
    update(s) {
      const byId = new Map(s.players.map(p => [p.id, p]));
      changed([s.results.rows, s.results.discarding, s.players], () => {
        fill(box, h('h1', { class: 'title' }, s.results.name), h('h2', null, 'Classifica e premi'),
          h('div', { class: 'ranking' }, s.results.rows.map(r => {
            const p = byId.get(r.pid);
            if (!p) return null;
            return h('div', { class: 'rank' + (r.coins ? ' win' : '') }, h('span', { class: 'pl' }, r.rank ? r.rank + '°' : '–'),
              avatar(p.animal, p.color, 70), h('span', { class: 'nm' }, p.name), h('span', { class: 'sc' }, r.score),
              r.coins ? h('span', null, `+${r.coins}🪙 🎁`) : null);
          })),
          s.results.discarding.length ? h('h2', null, 'Qualcuno sta scegliendo cosa scartare…') : null);
      });
    },
    destroy() {},
  };
}

export function end(root, api) {
  const changed = keyed();
  const box = h('div', { class: 'layer center' });
  root.append(box);
  sfx.fanfare();
  return {
    update(s) {
      const byId = new Map(s.players.map(p => [p.id, p]));
      changed([s.standings, s.winners, s.players, s.host], () => {
        const winners = s.winners.map(id => byId.get(id)).filter(Boolean);
        fill(box, h('h2', null, GAME_NAME), h('h1', { class: 'title' }, winners.length > 1 ? 'Vittoria a pari merito!' : 'Abbiamo un vincitore!'),
          h('div', { class: 'ready' }, winners.map(p => h('div', { class: 'r', style: 'width:auto' }, avatar(p.animal, p.color, 200), h('span', { style: 'font-size:48px' }, '👑 ' + p.name)))),
          h('div', { class: 'ranking' }, s.standings.map((id, i) => {
            const p = byId.get(id);
            return p && h('div', { class: 'rank' + (s.winners.includes(id) ? ' win' : '') }, h('span', { class: 'pl' }, (i + 1) + '°'),
              avatar(p.animal, p.color, 56), h('span', { class: 'nm' }, p.name), h('span', null, `🏆 ${p.trophies}`), h('span', null, `🪙 ${p.coins}`));
          })),
          s.host ? h('button', { class: 'primary', style: 'font-size:36px', onclick: () => api.send({ t: 'host', a: 'lobby' }) }, 'Nuova partita') : null);
      });
    },
    destroy() {},
  };
}
