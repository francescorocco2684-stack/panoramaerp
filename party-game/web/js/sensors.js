// Inclinazione e scuotimento. Nei browser del telefono funzionano solo in HTTPS e
// su iPhone serve un permesso dato con un tocco: senza, ci sono i comandi a tocco.
import { h, set } from './dom.js';

let granted = false;
export const sensorsPossible = () => window.isSecureContext && ('DeviceOrientationEvent' in window || 'DeviceMotionEvent' in window);
const needsTap = () => typeof window.DeviceOrientationEvent?.requestPermission === 'function' || typeof window.DeviceMotionEvent?.requestPermission === 'function';

export async function askPermission() {
  try {
    for (const E of [window.DeviceOrientationEvent, window.DeviceMotionEvent]) {
      if (typeof E?.requestPermission === 'function' && await E.requestPermission() !== 'granted') return false;
    }
    granted = true;
  } catch { granted = false; }
  return granted;
}

// Pulsante (solo dove serve) o spiegazione sul perché il sensore non c'è.
export function sensorBar(onReady) {
  if (!sensorsPossible()) {
    return h('p', { class: 'muted' }, location.protocol === 'https:' ? 'Sensore non disponibile: usa il tocco.' : 'Sensori spenti (serve HTTPS): usa il tocco.');
  }
  if (!needsTap() || granted) { onReady?.(); return h('p', { class: 'muted hidden' }); }
  const button = h('button', { class: 'secondary', onclick: async () => {
    if (await askPermission()) { button.classList.add('hidden'); onReady?.(); }
    else set(button, 'Permesso negato: usa il tocco');
  } }, '📱 Attiva il sensore');
  return button;
}

// onTilt(x, y) con valori fra -1 e 1; la posizione iniziale del telefono è lo zero.
export function watchTilt(onTilt) {
  let base = null;
  const listener = e => {
    if (e.beta === null || e.gamma === null) return;
    if (!base) base = { beta: e.beta, gamma: e.gamma };
    const clamp = v => Math.max(-1, Math.min(1, v));
    const dead = v => Math.abs(v) < .08 ? 0 : v;
    onTilt(dead(clamp((e.gamma - base.gamma) / 22)), dead(clamp((e.beta - base.beta) / 22)));
  };
  window.addEventListener('deviceorientation', listener);
  return () => window.removeEventListener('deviceorientation', listener);
}

// onShake(forza) a ogni scossone
export function watchShake(onShake) {
  let last = null;
  const listener = e => {
    const a = e.accelerationIncludingGravity;
    if (!a || a.x === null) return;
    if (last) {
      const jolt = Math.hypot(a.x - last.x, a.y - last.y, a.z - last.z);
      if (jolt > 9) onShake(Math.min(2, jolt / 14));
    }
    last = { x: a.x, y: a.y, z: a.z };
  };
  window.addEventListener('devicemotion', listener);
  return () => window.removeEventListener('devicemotion', listener);
}
