import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api, errorText } from "../api/client.js";
import { useAuth } from "../context/AuthContext.jsx";
import { useMatch } from "../context/MatchContext.jsx";

export default function Chat() {
  const { user } = useAuth();
  const { matchId, chat } = useMatch();
  const [text, setText] = useState("");
  const [error, setError] = useState("");
  const bottom = useRef(null);

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "nearest" });
  }, [chat.length]);

  async function send(event) {
    event.preventDefault();
    if (!text.trim()) return;
    setError("");
    try {
      await api.post(`/matches/${matchId}/chat`, { text });
      setText("");
    } catch (e) {
      setError(errorText(e));
    }
  }

  return (
    <section className="page">
      <div className="page-head"><div><div className="eyebrow">The fan terrace</div><h1>Match talk.</h1></div></div>
      <div className="chat-layout">
        <div>
          <div className="chat" role="log" aria-label="Chat messages" tabIndex={0}>
            {!chat.length && <p className="muted">No messages yet.</p>}
            {chat.map((m) => (
              <div className="chat-message" key={m.id}>
                <b>{m.name}</b>{" "}
                <span className="muted">{new Date(m.created_at).toLocaleTimeString()}</span>
                <p>{m.text}</p>
              </div>
            ))}
            <div ref={bottom} />
          </div>
          {user ? (
            <form className="ask-input" onSubmit={send}>
              <input value={text} maxLength={300} aria-label="Chat message" placeholder="Add to the conversation" onChange={(e) => setText(e.target.value)} />
              <button>Send</button>
            </form>
          ) : <p><Link to="/login">Log in</Link> to chat.</p>}
          {error && <p className="error">{error}</p>}
        </div>
        <aside className="chat-side">
          <div className="eyebrow">Match room</div>
          <p className="muted">Keep it about cricket. The conversation follows the same live match as every other Krikbuzz view.</p>
        </aside>
      </div>
    </section>
  );
}
