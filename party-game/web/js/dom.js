// Piccoli aiuti per il DOM. I testi passano sempre da textContent, mai da innerHTML.
export function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'style') el.style.cssText = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'disabled') el.disabled = true;
    else el.setAttribute(k, v);
  }
  el.append(...children.flat(Infinity).filter(c => c !== null && c !== undefined && c !== false));
  return el;
}
export const clear = el => { el.textContent = ''; return el; };
// svuota e riempie, ignorando i pezzi assenti
export function fill(el, ...children) {
  el.textContent = '';
  el.append(...children.flat(Infinity).filter(c => c !== null && c !== undefined && c !== false && c !== ''));
  return el;
}
export function set(el, text) { if (el.textContent !== String(text)) el.textContent = text; }
// ridisegna solo se i dati sono cambiati
export function keyed() {
  let last;
  return (value, fn) => {
    const key = JSON.stringify(value);
    if (key !== last) { last = key; fn(); }
  };
}
export function canvas(width, height, className) {
  const c = h('canvas', { width, height, class: className });
  return [c, c.getContext('2d')];
}
// ciclo di animazione che si ferma da solo quando l'elemento sparisce
export function loop(fn) {
  let id = 0, on = true;
  const step = t => { if (!on) return; fn(t / 1000); id = requestAnimationFrame(step); };
  id = requestAnimationFrame(step);
  return () => { on = false; cancelAnimationFrame(id); };
}

// il nome arriva da config.py, inserito dal server nella pagina
export const GAME_NAME = document.querySelector('meta[name=game-name]')?.content || '';
