import { h, set, fill, keyed } from '../dom.js';
import { timerBar, chip, label, box, finger, drawAnimal } from './kit.js';
import { sensorBar, watchTilt } from '../sensors.js';

const INK = '#2b2233';
// `walls`: per ogni casella i bit N=1, E=2, S=4, O=8
function drawMaze(c, cols, rows, walls, x0, y0, k) {
  c.fillStyle = '#fff8ea'; c.fillRect(x0, y0, cols * k, rows * k);
  c.fillStyle = '#9be38a'; c.fillRect(x0 + (cols - 1) * k, y0 + (rows - 1) * k, k, k);
  label(c, '🏁', x0 + (cols - .5) * k, y0 + (rows - .5) * k, k * .55);
  c.strokeStyle = INK; c.lineWidth = Math.max(2, k * .09); c.lineCap = 'round';
  c.beginPath();
  for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
    const w = walls[y * cols + x], px = x0 + x * k, py = y0 + y * k;
    if (w & 1) { c.moveTo(px, py); c.lineTo(px + k, py); }
    if (w & 2) { c.moveTo(px + k, py); c.lineTo(px + k, py + k); }
    if (w & 4) { c.moveTo(px, py + k); c.lineTo(px + k, py + k); }
    if (w & 8) { c.moveTo(px, py); c.lineTo(px, py + k); }
  }
  c.stroke();
}

export default {
  demo(c, t) {
    const walls = [9, 1, 5, 3, 8, 6, 9, 2, 12, 5, 6, 14];
    drawMaze(c, 4, 3, walls, 250, 40, 100);
    const path = [[.5, .5], [1.5, .5], [2.5, .5], [3.5, .5], [3.5, 1.5], [3.5, 2.5]];
    const f = (t * 1.3) % 6, i = Math.min(4, Math.floor(f)), k = Math.min(1, f - i);
    const x = path[i][0] + (path[i + 1][0] - path[i][0]) * k, y = path[i][1] + (path[i + 1][1] - path[i][1]) * k;
    drawAnimal(c, 'gatto', 250 + x * 100, 40 + y * 100, 60, '#e6394a');
    c.save(); c.translate(780, 200); c.rotate(Math.sin(t * 2) * .35); box(c, -55, -100, 110, 200, '#5b6b7f', 18); c.restore();
  },
  tv(root) {
    const canvas = h('canvas', { width: 560, height: 720 });
    const list = h('div', { style: 'display:flex;flex-direction:column;gap:10px;width:900px' });
    root.append(h('div', { style: 'display:flex;gap:60px;align-items:center' }, canvas, list));
    const c = canvas.getContext('2d');
    return {
      update(d, { players }) {
        const k = 76;
        c.clearRect(0, 0, 560, 720);
        drawMaze(c, d.cols, d.rows, d.maze, 14, 18, k);
        for (const id of d.pids) {
          const p = players.get(id), b = d.balls[id];
          if (p && b) drawAnimal(c, p.animal, 14 + b[0] * k, 18 + b[1] * k, k * .55, p.color);
        }
        fill(list, d.pids.map(id => {
          const p = players.get(id);
          if (!p) return null;
          const done = d.finished[id] !== undefined;
          return h('div', { style: 'display:flex;align-items:center;gap:16px;font-size:28px;font-weight:bold' },
            h('span', { style: 'width:190px;overflow:hidden;white-space:nowrap' }, p.name),
            h('div', { style: 'flex:1;height:36px;background:#fff;border:4px solid #2b2233;border-radius:20px;overflow:hidden' },
              h('div', { style: `height:100%;width:${d.progress[id] * 100}%;background:${p.color}` })),
            h('span', { style: 'width:150px;text-align:right' }, done ? `🏁 ${d.finished[id]} s` : `${Math.round(d.progress[id] * 100)}%`));
        }));
      },
      destroy() {},
    };
  },
  phone(root, api) {
    const bar = timerBar(api), head = h('p', null, 'Porta la pallina alla 🏁');
    const canvas = h('canvas', { width: 490, height: 630, class: 'fit', style: 'max-height:46vh' });
    const knob = h('div', { style: 'position:absolute;left:50%;top:50%;width:64px;height:64px;margin:-32px;border-radius:50%;background:#ff7a1a;border:3px solid #2b2233;pointer-events:none' });
    const stick = h('div', { class: 'stick', style: 'position:relative;width:170px;height:170px;border-radius:50%;background:#fff;border:4px solid #2b2233;touch-action:none;flex:none' }, knob);
    let tilt = [0, 0], touch = null, stopTilt = null, raf = 0, d = null, me = null, shown = null, lastSent = 0, sentZero = false;
    const sensor = sensorBar(() => { stopTilt?.(); stopTilt = watchTilt((x, y) => { tilt = [x, y]; }); });
    root.append(bar.el, head, canvas, h('div', { class: 'grow' }, stick, sensor));
    const c = canvas.getContext('2d');

    function move(e) {
      const r = stick.getBoundingClientRect();
      let x = (e.clientX - r.left - r.width / 2) / (r.width * .4), y = (e.clientY - r.top - r.height / 2) / (r.height * .4);
      const len = Math.hypot(x, y);
      if (len > 1) { x /= len; y /= len; }
      touch = [x, y];
      knob.style.transform = `translate(${x * 52}px, ${y * 52}px)`;
    }
    const release = () => { touch = null; knob.style.transform = ''; };
    stick.addEventListener('pointerdown', e => { e.preventDefault(); stick.setPointerCapture?.(e.pointerId); move(e); });
    stick.addEventListener('pointermove', e => { if (touch) move(e); });
    stick.addEventListener('pointerup', release);
    stick.addEventListener('pointercancel', release);

    const frame = now => {
      raf = requestAnimationFrame(frame);
      if (!d) return;
      // il joystick, mentre lo tocchi, vince sul sensore
      const [x, y] = touch || tilt;
      if (now - lastSent > 60 && !d.done && (x || y || !sentZero)) {
        lastSent = now; sentZero = !x && !y;
        api.send({ a: 'tilt', x: +x.toFixed(2), y: +y.toFixed(2) });
      }
      shown = shown ? [shown[0] + (d.x - shown[0]) * .4, shown[1] + (d.y - shown[1]) * .4] : [d.x, d.y];
      const k = 68;
      c.clearRect(0, 0, 490, 630);
      drawMaze(c, d.cols, d.rows, d.maze, 7, 9, k);
      if (me) drawAnimal(c, me.animal, 7 + shown[0] * k, 9 + shown[1] * k, d.r * 2 * k * 1.1, me.color);
    };
    raf = requestAnimationFrame(frame);
    return {
      update(data, { players, you }) {
        d = data; me = players.get(you);
        bar.set(d.deadline);
        if (d.done) set(head, '🏁 Arrivato! Aspetta gli altri.');
      },
      destroy() { cancelAnimationFrame(raf); stopTilt?.(); bar.stop(); },
    };
  },
};
