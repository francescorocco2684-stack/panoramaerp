import { connect } from '../net.js';
import { h, clear } from '../dom.js';
import lobby from './lobby.js';
import board from './board.js';
import { prelobby, play, results, end } from './flow.js';
import { unlock, setEnabled } from './sound.js';

const stage = document.getElementById('stage');
const size = { w: 1920, h: 1080 };
// Lo spazio di disegno è almeno 1920x1080 e si allunga fino a riempire la finestra.
function fit() {
  const k = Math.min(innerWidth / 1920, innerHeight / 1080);
  size.w = Math.ceil(innerWidth / k); size.h = Math.ceil(innerHeight / k);
  stage.style.width = size.w + 'px'; stage.style.height = size.h + 'px';
  stage.style.transform = `scale(${k}) translate(-50%, -50%)`;
}
addEventListener('resize', fit);
fit();

const view = h('div', { class: 'layer' }), hostbar = h('div', { class: 'hostbar' });
// il browser fa partire l'audio solo dopo un clic
const sound = h('button', { class: 'soundbtn', onclick: () => { if (unlock()) sound.remove(); else setTimeout(() => unlock() && sound.remove(), 200); } }, '🔊 Attiva audio');
addEventListener('pointerdown', () => setTimeout(() => unlock() && sound.remove(), 100));
stage.append(view, hostbar, sound);

let current = null, currentKey = null, data = null, state = null, barKey = '';
const screens = { lobby, turn: board, prelobby, minigame: play, results, end };
const api = { send: m => net.send(m), now: () => net.now(), speed: () => net.speed(), data: () => data, size };

function show(s) {
  state = s;
  if (s.phase !== 'lobby' && !data) return;       // aspetta la mappa
  if (s.phase !== currentKey) {
    current?.destroy();
    clear(view);
    currentKey = s.phase;
    current = screens[s.phase](view, api);
  }
  current.update(s);
  const playing = s.host && !['lobby', 'end'].includes(s.phase);
  const key = JSON.stringify([playing, playing && s.players.map(p => [p.id, p.name])]);
  if (key === barKey) return;
  barKey = key;
  clear(hostbar);
  if (!playing) return;
  const who = h('select', { onchange: () => {
    const p = state.players.find(x => x.id === +who.value);
    if (p && confirm(`Togliere ${p.name} dalla partita?`)) net.send({ t: 'host', a: 'remove', pid: p.id });
    who.value = '';
  } }, h('option', { value: '' }, 'Togli giocatore…'), s.players.map(p => h('option', { value: p.id }, p.name)));
  hostbar.append(h('button', { onclick: () => net.send({ t: 'host', a: 'skip' }) }, '⏭ Salta'), who);
}

const net = connect({
  role: 'tv',
  onState: s => { window.partyState = s; show(s); },
  onMessage: msg => {
    if (msg.t === 'static') { data = msg; setEnabled(msg.sound); if (state) show(state); }
    else if (msg.t === 'error') current?.error?.(msg.m);
    else if (msg.t === 'events') current?.events?.(msg.list);
    else current?.message?.(msg);
  },
});
