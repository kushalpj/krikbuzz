import { useState } from "react";
import { api, errorText } from "../api/client.js";
import ScoreHeader from "../components/ScoreCardHeader.jsx";
import { useMatch } from "../context/MatchContext.jsx";

export default function Admin() {
  const { matchId } = useMatch();
  const [message, setMessage] = useState("");

  async function run(action) {
    if (action === "reset" && !window.confirm("Abandon this game and start a new one?")) return;
    try {
      await api.post(`/matches/${matchId}/simulate`, { action });
      setMessage(`Done: ${action}`);
    } catch (e) {
      setMessage(errorText(e));
    }
  }

  return (
    <div className="page">
      <div className="page-head"><div><div className="eyebrow">Restricted operations</div><h1>Match room.</h1></div></div>
      <section className="card">
        <h2>Simulator controls</h2>
        <div className="row">
          <button onClick={() => run("start")}>Start / resume</button>
          <button onClick={() => run("pause")}>Pause</button>
          <button onClick={() => run("step")}>Bowl one ball</button>
          <button className="danger" onClick={() => run("reset")}>New game</button>
        </div>
        {message && <p className="muted">{message}</p>}
      </section>
      <ScoreHeader />
    </div>
  );
}
