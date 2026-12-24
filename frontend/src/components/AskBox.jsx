// The "Ask the Match" assistant.
import { useState } from "react";
import { Link } from "react-router-dom";
import { api, errorText } from "../api/client.js";
import { useAuth } from "../context/AuthContext.jsx";
import { useMatch } from "../context/MatchContext.jsx";

const examples = [
  "What is the current score?",
  "What is the current run rate?",
  "Who scored the most runs?",
  "How many runs were scored in the last over?",
];

export default function AskBox() {
  const { user } = useAuth();
  const { matchId } = useMatch();
  const [question, setQuestion] = useState("");
  const [history, setHistory] = useState([]);
  const [busy, setBusy] = useState(false);

  async function ask(text) {
    if (busy || text.trim().length < 3) return;
    setBusy(true);
    let answer;
    try {
      answer = (await api.post(`/matches/${matchId}/ask`, { question: text })).data.answer;
    } catch (err) {
      answer = errorText(err);
    }
    setHistory((old) => [{ text, answer, id: Date.now() }, ...old]);
    setQuestion("");
    setBusy(false);
  }

  return (
    <section className="timeline">
      <div className="section-title"><div><div className="eyebrow">Match intelligence</div><h2>Ask the Match</h2></div></div>
      {!user ? (
        <p><Link to="/login">Log in</Link> to ask questions using live match data.</p>
      ) : (
        <>
          <div className="chips" style={{marginBottom:"1rem"}}>
            {examples.map((e) => (
              <button key={e} className="ghost" onClick={() => ask(e)}>
                {e}
              </button>
            ))}
          </div>
          <form
            className="ask-input"
            onSubmit={(e) => {
              e.preventDefault();
              ask(question);
            }}
          >
            <input
              value={question}
              maxLength={300}
              aria-label="Your question" placeholder="Ask about this match"
              onChange={(e) => setQuestion(e.target.value)}
            />
            <button disabled={busy}>{busy ? "…" : "Ask"}</button>
          </form>
          <div aria-live="polite">
          {history.map((item) => (
            <div key={item.id} className="ask-answer">
              <b>{item.text}</b>
              <p>{item.answer}</p>
            </div>
          ))}
          </div>
        </>
      )}
    </section>
  );
}
