import { connect } from '../net.js';
import { h, clear } from '../dom.js';
import lobby from './lobby.js';
import game from './game.js';
import { prelobby, play, results, end } from './flow.js';

const app = document.getElementById('app');
const status = h('div', { class: 'status hidden' }, 'Connessione persa, riprovo…');
document.body.append(status);

let current = null, currentKey = null, toastEl = null, data = null, last = null;
const screens = { lobby, turn: game, prelobby, minigame: play, results, end };

const api = {
  send: msg => net.send(msg),
  now: () => net.now(),
  speed: () => net.speed(),
  data: () => data,
  toast(text, ms = 2600) {
    toastEl?.remove();
    toastEl = h('div', { class: 'toast' }, text);
    document.body.append(toastEl);
    const el = toastEl;
    setTimeout(() => el.remove(), ms);
  },
  vibrate: pattern => { try { navigator.vibrate?.(pattern); } catch { /* non disponibile */ } },
};

function show(state) {
  last = state;
  if (state.phase !== 'lobby' && !data) return;     // aspetta la mappa
  if (state.phase !== currentKey) {
    current?.destroy();
    clear(app);
    currentKey = state.phase;
    current = screens[state.phase](app, api);
  }
  current.update(state);
}

const net = connect({
  role: 'phone',
  onStatus: ok => status.classList.toggle('hidden', ok),
  onState: s => { window.partyState = s; show(s); },
  onMessage: msg => {
    if (msg.t === 'static') { data = msg; if (last) show(last); }
    else if (msg.t === 'events') msg.list.filter(e => e.k === 'private').forEach(e => api.toast(e.text, 4000));
    else if (msg.t === 'error') { current?.error ? current.error(msg.m) : api.toast(msg.m); }
    else if (msg.t === 'kicked') api.toast('Sei stato tolto dalla partita.');
    else current?.message?.(msg);
  },
});

// tiene acceso lo schermo dove possibile (richiede HTTPS)
async function keepAwake() {
  try { await navigator.wakeLock?.request('screen'); } catch { /* non disponibile */ }
}
document.addEventListener('pointerdown', keepAwake, { once: true });
document.addEventListener('visibilitychange', () => { if (!document.hidden) keepAwake(); });
document.addEventListener('contextmenu', e => e.preventDefault());
document.addEventListener('gesturestart', e => e.preventDefault());
document.addEventListener('dblclick', e => e.preventDefault());
