import { connect } from '../net.js';
import { h, clear } from '../dom.js';
import lobby from './lobby.js';

const app = document.getElementById('app');
const status = h('div', { class: 'status hidden' }, 'Connessione persa, riprovo…');
document.body.append(status);

let current = null, currentKey = null, toastEl = null;
const screens = { lobby };

const api = {
  send: msg => net.send(msg),
  now: () => net.now(),
  speed: () => net.speed(),
  toast(text, ms = 2600) {
    toastEl?.remove();
    toastEl = h('div', { class: 'toast' }, text);
    document.body.append(toastEl);
    const el = toastEl;
    setTimeout(() => el.remove(), ms);
  },
  vibrate: pattern => { try { navigator.vibrate?.(pattern); } catch { /* non disponibile */ } },
};

function show(key, factory, state) {
  if (key !== currentKey) {
    current?.destroy();
    clear(app);
    currentKey = key;
    current = factory(app, api);
  }
  current.update(state);
}

const net = connect({
  role: 'phone',
  onStatus: ok => status.classList.toggle('hidden', ok),
  onState: state => show(state.phase, screens[state.phase] || waiting, state),
  onMessage: msg => {
    if (msg.t === 'error') { current?.error ? current.error(msg.m) : api.toast(msg.m); }
    else if (msg.t === 'kicked') api.toast('Sei stato tolto dalla partita.');
    else current?.message?.(msg);
  },
});

function waiting(root) {
  root.append(h('div', { class: 'screen' }, h('div', { class: 'grow' }, h('h2', null, 'Partita in corso…'))));
  return { update() {}, destroy() {} };
}

// tiene acceso lo schermo dove possibile (richiede HTTPS)
async function keepAwake() {
  try { await navigator.wakeLock?.request('screen'); } catch { /* non disponibile */ }
}
document.addEventListener('pointerdown', keepAwake, { once: true });
document.addEventListener('visibilitychange', () => { if (!document.hidden) keepAwake(); });
document.addEventListener('contextmenu', e => e.preventDefault());
document.addEventListener('gesturestart', e => e.preventDefault());
document.addEventListener('dblclick', e => e.preventDefault());
