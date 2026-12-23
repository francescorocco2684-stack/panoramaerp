// Connessione WebSocket con riconnessione automatica e orologio del server.
export function connect({ role, onState, onMessage, onStatus }) {
  let ws = null, retry = 0, speed = 1, offset = null, best = Infinity, timer = null;
  const store = {
    get: () => { try { return localStorage.getItem('party-token'); } catch { return null; } },
    set: v => { try { v ? localStorage.setItem('party-token', v) : localStorage.removeItem('party-token'); } catch { /* navigazione privata */ } },
  };

  function send(msg) {
    if (ws && ws.readyState === 1) ws.send(JSON.stringify(msg));
  }
  const ping = () => send({ t: 'ping', c: performance.now() });

  function open() {
    ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`);
    ws.onopen = () => {
      retry = 0; best = Infinity;
      send({ t: 'hello', role, token: role === 'phone' ? store.get() : null });
      ping(); setTimeout(ping, 500); setTimeout(ping, 1500);
      clearInterval(timer); timer = setInterval(() => { best += 5; ping(); }, 5000);
      onStatus?.(true);
    };
    ws.onmessage = ev => {
      const msg = JSON.parse(ev.data);
      if (msg.t === 'pong') {
        const now = performance.now(), rtt = now - msg.c;
        speed = msg.speed || 1;
        if (rtt <= best) { best = rtt; offset = msg.s + (rtt / 2) * speed - now * speed; }
      } else if (msg.t === 'welcome') store.set(msg.token);
      else if (msg.t === 'kicked') { store.set(null); onMessage?.(msg); }
      else if (msg.t === 'state') onState(msg);
      else onMessage?.(msg);
    };
    ws.onclose = () => {
      clearInterval(timer);
      onStatus?.(false);
      setTimeout(open, Math.min(3000, 300 * ++retry));
    };
  }
  open();
  // al ritorno in primo piano il telefono si ricollega subito
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && ws.readyState === 1) ping();
  });
  return {
    send,
    now: () => offset === null ? 0 : performance.now() * speed + offset,   // ms del server
    speed: () => speed,
  };
}
