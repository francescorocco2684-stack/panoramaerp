// La schermata unica delle impostazioni, uguale su PC e telefono dell'host.
import { h, fill, keyed } from './dom.js';

export function summary(settings, catalog) {
  const active = catalog.minigames.filter(m => settings.minigames.includes(m.id) && !(settings.noMotion && m.motion));
  return [
    settings.mode === 'rounds' ? `${settings.target} round: vince chi ha più trofei` : `Vince chi arriva a ${settings.target} trofei`,
    `${active.length} minigiochi su ${catalog.minigames.length}${settings.noMotion ? ' · senza movimento' : ''}`,
    `${settings.maxHp} HP · ${settings.startCoins} monete · forziere ${settings.chestCost}`,
    `${settings.turnTimeout} s per turno · ${settings.items.length} oggetti su ${catalog.items.length} · suoni ${settings.sound ? 'sì' : 'no'}`,
  ];
}

export function settingsPanel(send, onClose) {
  const body = h('div', { class: 'settings' });
  const el = h('div', { class: 'overlay' }, h('div', { class: 'sheet' }, body,
    h('button', { class: 'good big', onclick: () => { el.remove(); onClose?.(); } }, 'Fatto')));
  const changed = keyed();
  const patch = set => send({ t: 'settings', set });
  const chip = (on, label, onclick, extra = {}) => h('button', { class: 'small' + (on ? ' primary' : ''), onclick, 'aria-pressed': String(on), ...extra }, label);
  const group = (title, ...content) => h('section', null, h('h2', null, title), h('div', { class: 'chips' }, content));
  const toggle = (list, id) => list.includes(id) ? list.filter(x => x !== id) : [...list, id];

  function update({ settings: s, catalog: c }) {
    changed([s], () => {
      const numbers = [['maxHp', 'HP'], ['startCoins', 'Monete iniziali'], ['chestCost', 'Costo del forziere'], ['turnTimeout', 'Secondi per turno']];
      fill(body,
        h('h1', null, 'Impostazioni partita'),
        group('A turni (round)', c.rounds.map(v => chip(s.mode === 'rounds' && s.target === v, v, () => patch({ mode: 'rounds', target: v }), { 'data-mode': 'rounds', 'data-target': v }))),
        group('A trofei', c.trophies.map(v => chip(s.mode === 'trophies' && s.target === v, v, () => patch({ mode: 'trophies', target: v }), { 'data-mode': 'trophies', 'data-target': v }))),
        group('Minigiochi',
          chip(s.noMotion, (s.noMotion ? '✔ ' : '') + 'Escludi giochi di movimento', () => patch({ noMotion: !s.noMotion })),
          c.minigames.map(m => chip(s.minigames.includes(m.id) && !(s.noMotion && m.motion), m.name + (m.min > 2 ? ` (${m.min}+)` : ''),
            () => patch({ minigames: toggle(s.minigames, m.id) }), { disabled: s.noMotion && m.motion }))),
        ...numbers.map(([key, title]) => group(title, c[key].map(v => chip(s[key] === v, v, () => patch({ [key]: v }))))),
        group('Oggetti attivi', c.items.map(i => chip(s.items.includes(i.id), `${i.icon} ${i.name}`, () => patch({ items: toggle(s.items, i.id) })))),
        group('Suoni della TV', chip(s.sound, 'Sì', () => patch({ sound: true })), chip(!s.sound, 'No', () => patch({ sound: false }))));
    });
  }
  return { el, update, close: () => el.remove(), get open() { return el.isConnected; } };
}
