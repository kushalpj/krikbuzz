import { useEffect, useState } from "react";
import { api, errorText } from "../api/client.js";
import ScoreHeader from "../components/ScoreCardHeader.jsx";
import { useMatch } from "../context/MatchContext.jsx";

function Table({ head, rows }) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>{head.map((h) => <th key={h}>{h}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((cells) => (
            <tr key={cells[0]}>{cells.map((c, i) => <td key={i}>{c}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function Scorecard() {
  const { matchId, balls, match } = useMatch();
  const [cards, setCards] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [summaries, setSummaries] = useState([]);

  // Summaries change only when an innings ends.
  const finished = match?.innings.filter((i) => i.completed).length;
  useEffect(() => {
    api
      .get(`/matches/${matchId}/summary`)
      .then(({ data }) => setSummaries(data.summaries))
      .catch(() => {});
  }, [matchId, finished, match?.generation]);

  // Load again whenever a new ball arrives or the match is reset.
  useEffect(() => {
    api
      .get(`/matches/${matchId}`)
      .then(({ data }) => {
        setCards(data.scorecard);
        setError("");
      })
      .catch((e) => setError(errorText(e)))
      .finally(() => setLoading(false));
  }, [matchId, balls.length, match?.generation]);

  return (
    <div className="page">
      <ScoreHeader />
      <div className="page-head"><div><div className="eyebrow">Innings ledger</div><h1>Scorecard.</h1></div></div>
      {error && <p className="error" role="alert">{error}</p>}
      {loading && <p role="status">Loading scorecard…</p>}
      {!loading && !error && !cards.length && <p className="muted">No balls bowled yet.</p>}
      {summaries.map((s) => (
        <section className="card" key={`${s.game}-${s.innings}`}>
          <h2>Game {s.game}, innings {s.innings} summary</h2>
          <p>{s.summary}</p>
          <ul>{s.highlights.map((h) => <li key={h}>{h}</li>)}</ul>
        </section>
      ))}
      {cards.map((c) => (
        <section className="card" key={c.number}>
          <h2>{c.batting_team} batting</h2>
          <Table
            head={["Batter", "Runs", "Balls", "4s", "6s", "Status"]}
            rows={c.batting.map((b) => [b.batter, b.runs, b.balls, b.fours, b.sixes, b.outs ? "out" : "not out"])}
          />
          <h3>Bowling</h3>
          <Table
            head={["Bowler", "Overs", "Runs", "Wickets"]}
            rows={c.bowling.map((b) => [b.bowler, b.overs, b.runs, b.wickets])}
          />
        </section>
      ))}
    </div>
  );
}
