import { h, clear, keyed } from '../dom.js';
import { avatar } from '../animals.js';

export default function lobby(root, api) {
  const changed = keyed();
  const seats = h('div', { class: 'players' });
  const controls = h('div', { class: 'controls' });
  const error = h('div', { class: 'controls' });
  const url = h('div', { class: 'url' });
  root.append(h('div', { class: 'layer lobby' },
    h('h1', { class: 'title' }, 'Festa in salotto'),
    h('div', { class: 'panel joinbox' }, h('h2', null, 'Entra dal telefono'), h('img', { src: '/qr.svg', alt: 'QR' }), url),
    h('div', { class: 'panel' }, seats, controls, error)));

  function draw(s) {
    url.textContent = s.url;
    const list = s.players.map(p => h('div', { class: 'seat' + (p.connected ? '' : ' off') },
      avatar(p.animal, p.color, 76), h('span', null, p.name), p.id === s.hostPid ? h('span', null, '👑') : null,
      s.host ? h('button', { onclick: () => api.send({ t: 'host', a: 'remove', pid: p.id }) }, '✕') : null));
    while (list.length < 10) list.push(h('div', { class: 'seat empty' }, 'libero'));
    clear(seats).append(...list);
    const { mode, target } = s.settings;
    clear(controls);
    if (!s.host) return controls.append('La partita si avvia dal PC o dal primo telefono entrato.');
    for (const [m, label] of [['rounds', 'Round:'], ['trophies', 'Trofei:']]) {
      controls.append(h('span', null, label), ...s.choices[m].map(v => h('button', {
        class: mode === m && target === v ? 'on' : '', 'data-mode': m, 'data-target': v,
        onclick: () => api.send({ t: 'settings', mode: m, target: v }),
      }, v)));
    }
    controls.append(h('button', { class: 'primary', disabled: !s.canStart, onclick: () => api.send({ t: 'start' }) }, 'Inizia!'));
  }

  return {
    update: s => changed([s.players, s.settings, s.host, s.hostPid, s.url], () => draw(s)),
    error: m => { error.textContent = m; setTimeout(() => { error.textContent = ''; }, 3000); },
    destroy() {},
  };
}
