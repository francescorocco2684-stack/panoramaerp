import { h, fill, keyed, GAME_NAME } from '../dom.js';
import { avatar, ANIMAL_NAMES } from '../animals.js';
import { settingsPanel, summary } from '../settings.js';

export default function lobby(root, api) {
  let state, animal = null, color = null, editing = false;
  const changed = keyed();
  const name = h('input', { maxlength: 12, placeholder: 'Il tuo nome', autocomplete: 'off', enterkeyhint: 'done' });
  const animals = h('div', { class: 'grid' }), colors = h('div', { class: 'grid' });
  const error = h('div', { class: 'error' });
  const join = h('button', { class: 'primary big', onclick: submit }, 'Entra in partita');
  const form = h('div', { class: 'screen scroll' }, h('h1', null, `🎲 ${GAME_NAME}`), name,
    h('h2', null, 'Animaletto'), animals, h('h2', null, 'Colore'), colors, error, join);
  const waiting = h('div', { class: 'screen scroll' });
  root.append(form, waiting);
  const panel = settingsPanel(api.send);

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
    fill(animals, ...state.animals.map(a => h('button', {
      class: 'pick' + (a === animal ? ' on' : ''), disabled: usedA.has(a), 'aria-label': ANIMAL_NAMES[a],
      onclick: () => { animal = a; drawChoices(); },
    }, avatar(a, null, 50))));
    fill(colors, ...state.colors.map((c, i) => h('button', {
      class: 'swatch' + (c === color ? ' on' : ''), style: `background:${c}`, disabled: usedC.has(c),
      'aria-label': 'Colore ' + (i + 1), onclick: () => { color = c; drawChoices(); },
    })));
  }

  function drawWaiting() {
    const me = state.players.find(p => p.id === state.you);
    const lines = h('div', { class: 'card' }, summary(state.settings, state.catalog).map(l => h('p', null, l)));
    const settings = state.host ? [
      lines,
      h('div', { class: 'footer' },
      h('button', { class: 'secondary big', onclick: () => { panel.update(state); document.body.append(panel.el); } }, '⚙️ Impostazioni'),
      h('button', { class: 'good big', disabled: !state.canStart, onclick: () => api.send({ t: 'start' }) },
        state.canStart ? 'Inizia la partita' : 'Servono 2 giocatori')),
    ] : [lines, h('p', { class: 'muted' }, 'In attesa che l\'host avvii la partita…')];

    fill(waiting, 
      h('div', { class: 'grow', style: 'flex:none' }, avatar(me.animal, me.color, 72), h('h1', null, me.name)),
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
    if (panel.open) s.host ? panel.update(s) : panel.close();
    if (joined) changed([s.players, s.settings, s.host, s.you], drawWaiting);
    else changed([s.players, s.you, 'form'], drawChoices);
  }

  return { update, error: m => { error.textContent = m; if (state.you !== null) api.toast(m); }, destroy() { panel.close(); } };
}
