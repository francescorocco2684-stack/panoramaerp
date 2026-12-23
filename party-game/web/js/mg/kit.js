// Pezzi comuni ai controller e alle viste dei minigiochi.
import { h, set } from '../dom.js';
import { avatar, drawAnimal, ANIMAL_NAMES } from '../animals.js';

export { drawAnimal };

export function timerBar(api) {
  const bar = h('i'), el = h('div', { class: 'timer' }, bar);
  let deadline = 0, total = 0, raf = 0;
  const step = () => {
    raf = requestAnimationFrame(step);
    if (deadline) bar.style.width = Math.max(0, Math.min(1, (deadline - api.now()) / total)) * 100 + '%';
  };
  step();
  return {
    el,
    set(d) { if (d !== deadline) { deadline = d; total = Math.max(1, d - api.now()); } },
    stop: () => cancelAnimationFrame(raf),
  };
}

// pulsante che reagisce subito al tocco, anche con più dita
export function pad(label, onPress, cls = 'primary') {
  return h('button', {
    class: 'pad ' + cls,
    onpointerdown: e => { e.preventDefault(); onPress(e); },
  }, label);
}

export function chip(player, text, cls = '', size = 60) {
  return h('div', { class: 'chip ' + cls }, avatar(player.animal, player.color, size), h('span', null, text ?? player.name));
}

// ripete i personaggi d'esempio delle animazioni nella pre-lobby
export const DEMO = [['gatto', '#e6394a'], ['rana', '#2fb344'], ['pinguino', '#1d8fe1'], ['volpe', '#f5b700']];

export function label(c, text, x, y, size = 40, color = '#2b2233') {
  c.font = `bold ${size}px "Trebuchet MS", system-ui`;
  c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillStyle = color;
  c.fillText(text, x, y);
}
export function box(c, x, y, w, h_, color, r = 20) {
  c.fillStyle = color; c.strokeStyle = '#2b2233'; c.lineWidth = 5;
  c.beginPath(); c.roundRect(x, y, w, h_, r); c.fill(); c.stroke();
}
export function finger(c, x, y, down) { label(c, '👆', x, y + (down ? -8 : 10), 70); }
