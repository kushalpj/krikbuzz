// How live updates arrive. The rest of the app only uses connectMatch(), so the
// transport can be changed here without touching any page.
import { API_URL, api } from "../api/client.js";

function webSocketTransport({ matchId, getCursor, onMessage, onStatus }) {
  let socket;
  let timer;
  let attempts = 0;
  let stopped = false;

  function open() {
    const { seq } = getCursor();
    const base = API_URL
      ? API_URL.replace(/^http/, "ws")
      : `${window.location.protocol === "https:" ? "wss" : "ws"}://${window.location.host}`;
    socket = new WebSocket(`${base}/ws?matchId=${matchId}&since=${seq}`);
    socket.onopen = () => {
      attempts = 0;
      onStatus("live");
    };
    socket.onmessage = (event) => onMessage(JSON.parse(event.data));
    socket.onclose = () => {
      if (stopped) return;
      onStatus("reconnecting");
      // Wait a little longer after each failure, up to 10 seconds.
      attempts += 1;
      timer = setTimeout(open, Math.min(500 * 2 ** attempts, 10000));
    };
  }

  open();
  return () => {
    stopped = true;
    clearTimeout(timer);
    socket.close();
  };
}

function pollingTransport({ matchId, getCursor, onMessage, onStatus }) {
  let stopped = false;
  let timer;

  async function poll() {
    try {
      const balls = await api.get(`/matches/${matchId}/balls?since=${getCursor().seq}`);
      const match = await api.get(`/matches/${matchId}`);
      const chat = await api.get(`/matches/${matchId}/chat`);
      if (stopped) return;
      balls.data.balls.forEach(onMessage);
      chat.data.messages.forEach((m) => onMessage({ type: "chat", ...m }));
      onMessage({ type: "score", match: match.data });
      onStatus("live");
    } catch {
      onStatus("reconnecting");
    }
    if (!stopped) timer = setTimeout(poll, 2000);
  }

  poll();
  return () => {
    stopped = true;
    clearTimeout(timer);
  };
}

export const connectMatch =
  import.meta.env.VITE_REALTIME === "polling" ? pollingTransport : webSocketTransport;
