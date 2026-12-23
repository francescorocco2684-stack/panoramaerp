import { h, clear, keyed } from '../dom.js';
import { avatar, ANIMAL_NAMES } from '../animals.js';

export default function lobby(root, api) {
  let state, animal = null, color = null, editing = false;
  const changed = keyed();
  const name = h('input', { maxlength: 12, placeholder: 'Il tuo nome', autocomplete: 'off', enterkeyhint: 'done' });
  const animals = h('div', { class: 'grid' }), colors = h('div', { class: 'grid' });
  const error = h('div', { class: 'error' });
  const join = h('button', { class: 'primary big', onclick: submit }, 'Entra in partita');
  const form = h('div', { class: 'screen scroll' }, h('h1', null, '🎲 Party Game'), name,
    h('h2', null, 'Animaletto'), animals, h('h2', null, 'Colore'), colors, error, join);
  const waiting = h('div', { class: 'screen scroll' });
  root.append(form, waiting);

  function submit() {
    error.textContent = '';
    editing = false;
    api.send({ t: 'join', name: name.value, animal, color });
  }

  function drawChoices() {
    const taken = state.players.filter(p => p.id !== state.you);
    const usedA = new Set(taken.map(p => p.animal)), usedC = new Set(taken.map(p => p.color));
    if (!animal || usedA.has(animal)) animal = state.animals.find(a => !usedA.has(a));
    if (!color || usedC.has(color)) color = state.colors.find(c => !usedC.has(c));
    clear(animals).append(...state.animals.map(a => h('button', {
      class: 'pick' + (a === animal ? ' on' : ''), disabled: usedA.has(a), 'aria-label': ANIMAL_NAMES[a],
      onclick: () => { animal = a; drawChoices(); },
    }, avatar(a, null, 50))));
    clear(colors).append(...state.colors.map((c, i) => h('button', {
      class: 'swatch' + (c === color ? ' on' : ''), style: `background:${c}`, disabled: usedC.has(c),
      'aria-label': 'Colore ' + (i + 1), onclick: () => { color = c; drawChoices(); },
    })));
  }

  function drawWaiting() {
    const me = state.players.find(p => p.id === state.you);
    const { mode, target } = state.settings;
    const settings = state.host ? [
      h('h2', null, 'Modalità (sei tu l\'host)'),
      ...[['rounds', 'Round'], ['trophies', 'Trofei']].map(([m, label]) => h('div', { class: 'row' },
        h('b', null, m === 'rounds' ? 'A turni' : 'A trofei'),
        ...state.choices[m].map(v => h('button', {
          class: 'small' + (mode === m && target === v ? ' primary' : ''), 'aria-label': `${v} ${label}`,
          onclick: () => api.send({ t: 'settings', mode: m, target: v }),
        }, v)))),
      h('button', { class: 'good big', disabled: !state.canStart, onclick: () => api.send({ t: 'start' }) },
        state.canStart ? 'Inizia la partita' : 'Servono 2 giocatori'),
    ] : [h('p', null, mode === 'rounds' ? `Partita di ${target} round.` : `Vince chi arriva a ${target} trofei.`),
      h('p', { class: 'muted' }, 'In attesa che l\'host avvii la partita…')];

    clear(waiting).append(
      h('div', { class: 'grow', style: 'flex:none' }, avatar(me.animal, me.color, 110), h('h1', null, me.name)),
      h('button', { class: 'small', onclick: () => { editing = true; name.value = me.name; animal = me.animal; color = me.color; update(state); } }, 'Cambia'),
      h('div', { class: 'list card' }, state.players.map(p => h('div', { class: 'person' + (p.connected ? '' : ' off') },
        avatar(p.animal, p.color, 34), h('span', { class: 'name' }, p.name),
        p.id === state.hostPid ? h('span', null, '👑') : null,
        state.host && p.id !== state.you ? h('button', { class: 'small', onclick: () => api.send({ t: 'host', a: 'remove', pid: p.id }) }, 'Togli') : null))),
      ...settings);
  }

  function update(s) {
    state = s;
    const joined = s.you !== null && !editing;
    form.classList.toggle('hidden', joined);
    waiting.classList.toggle('hidden', !joined);
    join.textContent = s.you !== null ? 'Salva' : 'Entra in partita';
    if (joined) changed([s.players, s.settings, s.host, s.you], drawWaiting);
    else changed([s.players, s.you, 'form'], drawChoices);
  }

  return { update, error: m => { error.textContent = m; if (state.you !== null) api.toast(m); }, destroy() {} };
}
