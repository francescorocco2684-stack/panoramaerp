import { connect } from '../net.js';
import { h, clear } from '../dom.js';
import lobby from './lobby.js';

const stage = document.getElementById('stage');
function fit() {
  const k = Math.min(innerWidth / 1920, innerHeight / 1080);
  stage.style.transform = `scale(${k}) translate(-50%, -50%)`;
}
addEventListener('resize', fit);
fit();

const view = h('div', { class: 'layer' });
stage.append(view);
let current = null, currentKey = null;
const screens = { lobby };
const api = { send: m => net.send(m), now: () => net.now(), speed: () => net.speed() };

function show(key, factory, state) {
  if (key !== currentKey) {
    current?.destroy();
    clear(view);
    currentKey = key;
    current = factory(view, api);
  }
  current.update(state);
}

function waiting(root) {
  root.append(h('div', { class: 'layer center' }, h('h1', { class: 'title' }, 'Si parte…')));
  return { update() {}, destroy() {} };
}

const net = connect({
  role: 'tv',
  onState: s => show(s.phase, screens[s.phase] || waiting, s),
  onMessage: msg => {
    if (msg.t === 'error') current?.error?.(msg.m);
    else current?.message?.(msg);
  },
});
