// Disegno del tabellone, usato dalla TV e dalla mini-mappa del telefono.
export const SQUARES = {
  empty: { color: '#f3e7c9', icon: '' },
  coins: { color: '#ffd23f', icon: '🪙' },
  damage: { color: '#ff6b6b', icon: '💥' },
  item: { color: '#b98cff', icon: '🎁' },
  heal: { color: '#7ddc7a', icon: '❤️' },
  event: { color: '#5ec8ff', icon: '❓' },
  duel: { color: '#ff9f43', icon: '⚔️' },
};
const INK = '#2b2233';

// Trasformazione che fa stare tutta la mappa nel rettangolo dato.
export function fitBoard(board, x, y, w, h, stretch = 1) {
  const xs = board.map(s => s.x), ys = board.map(s => s.y);
  let near = Infinity;
  for (const a of board) for (const b of board) if (a.id < b.id) near = Math.min(near, Math.hypot(a.x - b.x, a.y - b.y));
  const pad = near * .5;
  const x0 = Math.min(...xs) - pad, y0 = Math.min(...ys) - pad;
  const bw = Math.max(...xs) + pad - x0, bh = Math.max(...ys) + pad - y0;
  const k = Math.min(w / bw, h / bh);
  // le distanze si allungano fino a riempire lo spazio; le caselle restano tonde
  const kx = Math.min(w / bw, k * stretch), ky = Math.min(h / bh, k * stretch);
  const ox = x + (w - bw * kx) / 2, oy = y + (h - bh * ky) / 2;
  const points = board.map(s => [ox + (s.x - x0) * kx, oy + (s.y - y0) * ky]);
  return { points, r: near * k * .39 };
}

export function drawBoard(c, board, view) {
  const { points: p, r } = view;
  c.lineCap = 'round';
  for (const pass of [[r * .95, INK], [r * .72, '#e8c98f']]) {
    c.lineWidth = pass[0]; c.strokeStyle = pass[1];
    for (const s of board) for (const n of s.next) {
      c.beginPath(); c.moveTo(...p[s.id]); c.lineTo(...p[n]); c.stroke();
    }
  }
  // frecce del verso di marcia
  c.fillStyle = '#8a6a3b';
  for (const s of board) for (const n of s.next) {
    const [ax, ay] = p[s.id], [bx, by] = p[n], a = Math.atan2(by - ay, bx - ax);
    c.save(); c.translate((ax + bx) / 2, (ay + by) / 2); c.rotate(a);
    c.beginPath(); c.moveTo(r * .22, 0); c.lineTo(-r * .16, -r * .22); c.lineTo(-r * .16, r * .22); c.fill();
    c.restore();
  }
  c.textAlign = 'center'; c.textBaseline = 'middle';
  for (const s of board) {
    const [x, y] = p[s.id], kind = SQUARES[s.type] || SQUARES.empty;
    c.fillStyle = 'rgba(43,34,51,.35)'; c.beginPath(); c.arc(x, y + r * .16, r, 0, 7); c.fill();
    c.fillStyle = s.id === 0 ? '#fff' : kind.color; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill();
    c.lineWidth = Math.max(2, r * .1); c.strokeStyle = INK; c.stroke();
    const icon = s.id === 0 ? '🏁' : kind.icon;
    if (icon) { c.font = `${r * 1.05}px system-ui`; c.fillStyle = INK; c.fillText(icon, x, y + r * .06); }
  }
}

export function drawChest(c, x, y, s) {
  c.save(); c.translate(x, y); c.lineWidth = s * .07; c.strokeStyle = INK; c.lineJoin = 'round';
  c.fillStyle = '#a5632b'; c.beginPath(); c.roundRect(-s * .6, -s * .1, s * 1.2, s * .6, s * .08); c.fill(); c.stroke();
  c.fillStyle = '#c47d3a'; c.beginPath(); c.moveTo(-s * .6, -s * .1); c.quadraticCurveTo(-s * .55, -s * .6, 0, -s * .6);
  c.quadraticCurveTo(s * .55, -s * .6, s * .6, -s * .1); c.closePath(); c.fill(); c.stroke();
  c.fillStyle = '#ffd23f';
  for (const dx of [-.38, .3]) { c.fillRect(dx * s, -s * .52, s * .1, s * 1); c.strokeRect(dx * s, -s * .52, s * .1, s * 1); }
  c.beginPath(); c.arc(0, s * .03, s * .14, 0, 7); c.fill(); c.stroke();
  c.restore();
}

export function drawTrap(c, x, y, s) {
  c.save(); c.translate(x, y); c.lineWidth = s * .08; c.strokeStyle = INK;
  c.fillStyle = '#aab2bd'; c.beginPath(); c.ellipse(0, s * .25, s * .6, s * .24, 0, 0, 7); c.fill(); c.stroke();
  for (let i = -2; i <= 2; i++) {
    c.beginPath(); c.moveTo(i * s * .22 - s * .11, s * .22); c.lineTo(i * s * .22, -s * .25); c.lineTo(i * s * .22 + s * .11, s * .22);
    c.closePath(); c.fillStyle = '#e8edf2'; c.fill(); c.stroke();
  }
  c.restore();
}
