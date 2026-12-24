import { useEffect, useState } from "react";
import { api, errorText } from "../api/client.js";
import { useMatch } from "../context/MatchContext.jsx";

export default function Predictions() {
  const { matchId, match, balls } = useMatch();
  const [mine, setMine] = useState([]);
  const [message, setMessage] = useState("");
  const open = match?.open_prediction;

  const load = () =>
    api
      .get(`/matches/${matchId}/predictions`)
      .then(({ data }) => setMine(data.predictions))
      .catch((e) => setMessage(errorText(e)));

  // Refresh after each ball, so points appear when an over ends.
  useEffect(() => {
    load();
  }, [matchId, balls.length, match?.generation]);

  const already = open && mine.find((p) => p.game === open.game && p.innings === open.innings && p.over === open.over);

  async function predict(bucket) {
    try {
      await api.post(`/matches/${matchId}/predictions`, { ...open, bucket });
      setMessage(`Saved: ${bucket} runs.`);
    } catch (e) {
      setMessage(errorText(e));
    }
    load();
  }

  return (
    <div className="page">
      <div className="page-head"><div><div className="eyebrow">Fan forecast</div><h1>Call the over.</h1></div></div>
      <div className="predictions-layout">
        <section className="prediction-stage">
          <span className="eyebrow" style={{color:"var(--ink)"}}>Open window</span>
          {open ? (
            <>
              <h2 style={{fontFamily:"var(--display)",fontSize:"2.6rem",margin:".7rem 0"}}>Innings {open.innings} · Over {open.over}</h2>
              <p>Choose a run band. The window locks when the first ball is bowled.</p>
              <div className="bucket-options">
              {["0-5", "6-10", "11+"].map((b) => (
                <button key={b} disabled={Boolean(already)} onClick={() => predict(b)}>
                  {b}<small style={{display:"block",fontFamily:"var(--sans)",fontSize:".65rem"}}>runs</small>
                </button>
              ))}
              </div>
              {already && <p>Your pick: <b>{already.bucket}</b> · locked in</p>}
            </>
          ) : <p>No over is open for predictions.</p>}
          {message && <p role="status">{message}</p>}
          <p className="muted" style={{marginTop:"2rem"}}>Exact 10 pts · Adjacent 3 pts · Else 0 pts</p>
        </section>
        <aside>
          <div className="section-title"><div><div className="eyebrow">Your slips</div><h2>History</h2></div></div>
          {!mine.length && <p className="muted">No predictions yet.</p>}
          <ul className="prediction-history">
          {mine.map((p) => (
            <li key={`${p.game}-${p.innings}-${p.over}`}>
              <span>G{p.game} · I{p.innings} · O{p.over}<br/><small className="muted">{p.bucket} runs</small></span>
              <b>{p.points === null ? "waiting" : `${p.points} pts`}</b>
            </li>
          ))}
          </ul>
        </aside>
      </div>
    </div>
  );
}
