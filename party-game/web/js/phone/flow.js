// Pre-lobby, minigioco, premi e fine partita sul telefono.
import { h, clear, fill, keyed, GAME_NAME } from '../dom.js';
import { avatar } from '../animals.js';
import { minigame } from '../mg/index.js';
import { timerBar } from '../mg/kit.js';
import { header, discardPanel } from './game.js';
import { sensorBar } from '../sensors.js';

export function prelobby(root, api) {
  const changed = keyed();
  const el = h('div', { class: 'screen scroll' });
  root.append(el);
  return {
    update(s) {
      const ready = s.ready.includes(s.you);
      changed([s.mg, s.ready, s.players, s.countdown > 0], () => {
        const me = s.players.find(p => p.id === s.you);
        fill(el, header(s, api.data()) || '', h('h1', null, s.mg.name), h('div', { class: 'card' }, h('p', null, s.mg.summary)),
          h('div', { class: 'grow' }, !me ? h('p', null, 'Stai guardando.') : h('button', {
            class: 'big ' + (ready ? 'good' : 'primary'), style: 'min-height:140px;font-size:36px', disabled: ready,
            onclick: () => api.send({ t: 'ready' }),
          }, ready ? '✔ Pronto!' : 'Pronto'),
            h('p', null, s.countdown ? 'Si parte!' : `Pronti: ${s.ready.length} di ${s.players.length}`),
            // il permesso per i sensori su iPhone va chiesto con un tocco, meglio prima di iniziare
            s.mg.motion && me ? sensorBar() : null),
          s.host && !s.countdown ? h('button', { class: 'small host', onclick: () => api.send({ t: 'host', a: 'skip' }) }, '⏭ Inizia senza aspettare') : '');
      });
    },
    destroy() {},
  };
}

export function play(root, api) {
  let state, inner = null, n = null, pending = [];
  const el = h('div', { class: 'screen' });
  root.append(el);
  const mgApi = { ...api, send: d => api.send({ t: 'mg', d }) };
  const ctx = () => ({ players: new Map(state.players.map(p => [p.id, p])), you: state.you, api: mgApi });
  return {
    update(s) {
      state = s;
      if (!s.data) { el.textContent = 'Minigioco in corso: guarda la TV.'; return; }
      if (s.mg.n !== n) {
        n = s.mg.n; inner?.destroy?.(); inner = null; clear(el);
        api.vibrate(100);
        minigame(s.mg.id).then(m => {
          if (n !== state.mg.n) return;
          inner = m.phone(el, mgApi);
          inner.update(state.data, ctx());
          pending.forEach(msg => inner.message?.(msg)); pending = [];
        });
      } else inner?.update(s.data, ctx());
    },
    message: msg => inner ? inner.message?.(msg) : pending.push(msg),
    error: text => api.toast(text),
    destroy() { inner?.destroy?.(); },
  };
}

export function results(root, api) {
  const changed = keyed();
  const bar = timerBar(api);
  const el = h('div', { class: 'screen scroll' });
  root.append(el);
  return {
    update(s) {
      const r = s.results;
      changed([r.rows, r.discarding, s.players, s.me, s.host], () => {
        const data = api.data(), row = r.rows.find(x => x.pid === s.you);
        fill(el, header(s, data) || '');
        if (!row) return el.append(h('h2', null, 'Guarda la classifica in TV'));
        if (s.me?.mustDiscard) { bar.set(r.deadline); return el.append(bar.el, ...discardPanel(data, s.me.inventory, api.send)); }
        const item = row.item && data.items[row.item];
        el.append(h('div', { class: 'grow' }, h('div', { class: 'huge' }, row.rank ? row.rank + '° posto' : 'Niente classifica'), h('p', { class: 'muted' }, row.score),
          row.coins ? h('div', { class: 'card' }, h('h2', null, `+${row.coins} 🪙`), item ? [h('h2', null, `${item.icon} ${item.name}`), h('p', null, item.desc)] : null)
            : h('p', null, 'Nessun premio stavolta.')),
          s.host ? h('button', { class: 'small host', onclick: () => api.send({ t: 'host', a: 'skip' }) }, '⏭ Continua') : '');
      });
    },
    destroy() { bar.stop(); },
  };
}

export function end(root, api) {
  const changed = keyed();
  const el = h('div', { class: 'screen scroll' });
  root.append(el);
  return {
    update(s) {
      changed([s.standings, s.winners, s.players, s.host], () => {
        const byId = new Map(s.players.map(p => [p.id, p]));
        const won = s.winners.includes(s.you);
        fill(el, h('p', { class: 'muted' }, GAME_NAME), h('h1', null, won ? '👑 Hai vinto!' : 'Partita finita'),
          h('div', { class: 'list card' }, s.standings.map((id, i) => {
            const p = byId.get(id);
            return p && h('div', { class: 'person' }, h('b', null, (i + 1) + '°'), avatar(p.animal, p.color, 34), h('span', { class: 'name' }, p.name), h('span', { class: 'stats' }, `🏆 ${p.trophies} 🪙 ${p.coins}`));
          })),
          s.host ? h('button', { class: 'primary big', onclick: () => api.send({ t: 'host', a: 'lobby' }) }, 'Nuova partita') : h('p', { class: 'muted' }, 'L\'host può avviare una nuova partita.'));
      });
    },
    destroy() {},
  };
}
