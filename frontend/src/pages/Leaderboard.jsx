import { useEffect, useState } from "react";
import { api, errorText } from "../api/client.js";
import { useMatch } from "../context/MatchContext.jsx";

export default function Leaderboard() {
  const { matchId, balls, match } = useMatch();
  const [rows, setRows] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get(`/matches/${matchId}/leaderboard`)
      .then(({ data }) => {
        setRows(data.leaderboard);
        setError("");
      })
      .catch((e) => setError(errorText(e)))
      .finally(() => setLoading(false));
  }, [matchId, balls.length, match?.generation]);

  return (
    <section className="page">
      <div className="page-head"><div><div className="eyebrow">Fan standings</div><h1>Rankings</h1></div><span className="muted">Live table</span></div>
      {error && <p className="error">{error}</p>}
      <div className="table-wrap">
        <table className="rank-table">
          <thead>
            <tr><th>Rank</th><th>Fan</th><th>Points</th><th>Correct</th></tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.user_id}>
                <td>{r.rank}</td><td>{r.name}</td><td>{r.points}</td><td>{r.correct}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {loading && <p role="status">Loading…</p>}
      {!loading && !error && !rows.length && <p className="muted">No points yet. Predict an over!</p>}
    </section>
  );
}
