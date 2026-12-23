// Gli animaletti disegnati a mano su Canvas: testa rotonda con il colore del giocatore come sfondo.
export const ANIMAL_NAMES = {
  gatto: 'Gatto', cane: 'Cane', coniglio: 'Coniglio', volpe: 'Volpe', panda: 'Panda',
  rana: 'Rana', pinguino: 'Pinguino', leone: 'Leone', koala: 'Koala', maiale: 'Maiale',
};

const INK = '#2b2233';

function ell(c, x, y, rx, ry, fill, rot = 0, stroke = true) {
  c.beginPath(); c.ellipse(x, y, rx, ry, rot, 0, Math.PI * 2);
  c.fillStyle = fill; c.fill();
  if (stroke) c.stroke();
}
function tri(c, pts, fill, stroke = true) {
  c.beginPath(); c.moveTo(pts[0], pts[1]);
  for (let i = 2; i < pts.length; i += 2) c.lineTo(pts[i], pts[i + 1]);
  c.closePath(); c.fillStyle = fill; c.fill();
  if (stroke) c.stroke();
}
function eyes(c, y = -4, dx = 14, r = 5) {
  for (const s of [-1, 1]) {
    ell(c, s * dx, y, r, r * 1.2, INK, 0, false);
    ell(c, s * dx + 1.5, y - 2, r * .35, r * .35, '#fff', 0, false);
  }
}
function smile(c, y = 14, w = 8) {
  c.beginPath(); c.arc(-w / 2, y, w / 2, 0, Math.PI); c.stroke();
  c.beginPath(); c.arc(w / 2, y, w / 2, 0, Math.PI); c.stroke();
}
const nose = (c, y, color = INK) => ell(c, 0, y, 6, 4.5, color, 0, false);

// Ogni disegno lavora in un riquadro di circa 100x100 centrato in (0,0).
const DRAW = {
  gatto(c) {
    for (const s of [-1, 1]) {
      tri(c, [s * 40, -8, s * 36, -46, s * 8, -30], '#f4a23c');
      tri(c, [s * 33, -18, s * 31, -37, s * 17, -28], '#ffc2c2', false);
    }
    ell(c, 0, 4, 40, 35, '#f4a23c');
    for (const x of [-10, 0, 10]) { c.beginPath(); c.moveTo(x, -30); c.lineTo(x, -20); c.stroke(); }
    eyes(c); nose(c, 9, '#e0607a'); smile(c, 14);
    for (const s of [-1, 1]) for (const d of [-3, 5]) { c.beginPath(); c.moveTo(s * 20, 12 + d / 2); c.lineTo(s * 46, 10 + d); c.stroke(); }
  },
  cane(c) {
    ell(c, 0, 4, 37, 37, '#e8c08a');
    for (const s of [-1, 1]) ell(c, s * 36, 0, 13, 27, '#8a5a34', -s * .3);
    ell(c, 15, -5, 13, 14, '#b07b47', 0, false);
    ell(c, 0, 18, 20, 15, '#fff3dc'); eyes(c); nose(c, 11); smile(c, 20);
    ell(c, 0, 29, 5, 6, '#ff7d8f');
  },
  coniglio(c) {
    for (const s of [-1, 1]) { ell(c, s * 17, -34, 11, 28, '#f5f0ff', s * .18); ell(c, s * 17, -34, 5, 19, '#ffb8cf', s * .18, false); }
    ell(c, 0, 10, 36, 32, '#f5f0ff'); eyes(c, 3); nose(c, 15, '#e0607a'); smile(c, 20);
    c.beginPath(); c.rect(-6, 26, 12, 10); c.fillStyle = '#fff'; c.fill(); c.stroke();
    c.beginPath(); c.moveTo(0, 26); c.lineTo(0, 36); c.stroke();
  },
  volpe(c) {
    for (const s of [-1, 1]) { tri(c, [s * 42, -2, s * 38, -46, s * 8, -26], '#e8672a'); tri(c, [s * 34, -18, s * 33, -36, s * 19, -27], INK, false); }
    tri(c, [-44, -2, -22, -30, 22, -30, 44, -2, 0, 42], '#e8672a');
    tri(c, [-42, 0, -10, 8, 0, 40], '#fff', false); tri(c, [42, 0, 10, 8, 0, 40], '#fff', false);
    eyes(c, -6, 15); nose(c, 34);
  },
  panda(c) {
    for (const s of [-1, 1]) ell(c, s * 28, -27, 14, 14, INK);
    ell(c, 0, 4, 40, 36, '#fff');
    for (const s of [-1, 1]) ell(c, s * 15, -2, 11, 14, INK, s * .5, false);
    for (const s of [-1, 1]) { ell(c, s * 14, -3, 4.5, 5, '#fff', 0, false); ell(c, s * 14, -2, 2.5, 3, INK, 0, false); }
    nose(c, 13); smile(c, 19);
  },
  rana(c) {
    for (const s of [-1, 1]) ell(c, s * 20, -24, 17, 17, '#6cc644');
    ell(c, 0, 8, 43, 32, '#6cc644');
    for (const s of [-1, 1]) { ell(c, s * 20, -24, 10, 10, '#fff'); ell(c, s * 20, -23, 5, 5.5, INK, 0, false); }
    c.beginPath(); c.arc(0, 4, 25, .25, Math.PI - .25); c.stroke();
    for (const s of [-1, 1]) ell(c, s * 30, 12, 6, 4, '#ff9d9d', 0, false);
  },
  pinguino(c) {
    ell(c, 0, 2, 38, 40, '#2f3b5c');
    for (const s of [-1, 1]) ell(c, s * 12, -1, 17, 20, '#fff', 0, false);
    ell(c, 0, 18, 24, 18, '#fff', 0, false);
    eyes(c, -3, 12); tri(c, [-12, 9, 12, 9, 0, 23], '#ffa51f');
  },
  leone(c) {
    for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2; ell(c, Math.cos(a) * 33, Math.sin(a) * 33 + 3, 15, 15, '#c8661d'); }
    ell(c, 0, 3, 34, 34, '#c8661d', 0, false);
    for (const s of [-1, 1]) ell(c, s * 21, -23, 9, 9, '#ffc94d');
    ell(c, 0, 4, 31, 30, '#ffc94d'); eyes(c, -3, 12); ell(c, 0, 16, 16, 12, '#fff0c4'); nose(c, 11); smile(c, 17, 7);
  },
  koala(c) {
    for (const s of [-1, 1]) { ell(c, s * 33, -18, 19, 19, '#9aa5b1'); ell(c, s * 33, -18, 10, 10, '#f3d6de', 0, false); }
    ell(c, 0, 6, 37, 34, '#9aa5b1'); eyes(c, -1, 17, 4.5);
    ell(c, 0, 12, 10, 14, INK, 0, false); c.beginPath(); c.arc(0, 30, 5, .1, Math.PI - .1); c.stroke();
  },
  maiale(c) {
    for (const s of [-1, 1]) tri(c, [s * 38, -10, s * 34, -42, s * 10, -30], '#ff9fb4');
    ell(c, 0, 4, 40, 36, '#ffb3c4'); eyes(c, -8);
    ell(c, 0, 12, 18, 13, '#ff8aa5');
    for (const s of [-1, 1]) ell(c, s * 6, 12, 3, 5, INK, 0, false);
    c.beginPath(); c.arc(0, 27, 6, .2, Math.PI - .2); c.stroke();
  },
};

export function drawAnimal(c, animal, x, y, size, color) {
  c.save();
  c.translate(x, y);
  c.scale(size / 100, size / 100);
  c.lineWidth = 3; c.lineJoin = 'round'; c.lineCap = 'round'; c.strokeStyle = INK;
  if (color) { ell(c, 0, 0, 58, 58, color, 0, false); c.lineWidth = 4; c.strokeStyle = '#fff'; c.stroke(); c.lineWidth = 3; c.strokeStyle = INK; }
  c.save(); if (color) c.scale(.9, .9); DRAW[animal]?.(c); c.restore();
  c.restore();
}

// Elemento <canvas> con l'animaletto, grande `size` pixel CSS.
export function avatar(animal, color, size = 48) {
  const el = document.createElement('canvas');
  const dpr = Math.min(3, window.devicePixelRatio || 1);
  el.width = el.height = Math.round(size * dpr);
  el.style.width = el.style.height = size + 'px';
  el.className = 'avatar';
  drawAnimal(el.getContext('2d'), animal, el.width / 2, el.height / 2, el.width * (100 / 120), color);
  return el;
}
