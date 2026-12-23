import { h, clear, fill, keyed } from '../dom.js';
import { avatar } from '../animals.js';
import { settingsPanel, summary } from '../settings.js';

export default function lobby(root, api) {
  const changed = keyed();
  const seats = h('div', { class: 'players' });
  const controls = h('div', { class: 'controls' });
  const error = h('div', { class: 'controls' });
  const url = h('div', { class: 'url' });
  const panel = settingsPanel(api.send);
  let latest = null;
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
    fill(seats, ...list);
    const lines = h('div', { class: 'summary' }, summary(s.settings, s.catalog).map(l => h('div', null, l)));
    if (!s.host) return fill(controls, lines, h('p', null, 'La partita si avvia dal PC o dal primo telefono entrato.'));
    fill(controls, lines,
      h('button', { class: 'secondary', onclick: () => { panel.update(latest); document.body.append(panel.el); } }, '⚙️ Impostazioni'),
      h('button', { class: 'primary', disabled: !s.canStart, onclick: () => api.send({ t: 'start' }) }, 'Inizia!'));
  }

  return {
    update: s => {
      latest = s;
      if (panel.open) panel.update(s);
      changed([s.players, s.settings, s.host, s.hostPid, s.url], () => draw(s));
    },
    error: m => { error.textContent = m; setTimeout(() => { error.textContent = ''; }, 3000); },
    destroy() { panel.close(); },
  };
}
