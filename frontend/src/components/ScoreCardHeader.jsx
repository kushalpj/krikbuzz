import { useMatch } from "../context/MatchContext.jsx";

export default function ScoreHeader() {
  const { match, connection } = useMatch();
  if (!match) return <div className="match-page"><div className="skeleton" style={{height:"420px"}} /></div>;
  const current = match.innings[match.innings.length - 1];
  const first = match.innings.length === 2 ? match.innings[0] : null;

  return (
    <section className="match-page">
      <div className="match-identity">
        <div>
          <div className="eyebrow">{match.title}</div>
          <h1>{match.team_a} <span className="muted">vs</span> {match.team_b}</h1>
        </div>
        <span className="live-dot">{match.status} · {connection === "live" ? "Live feed" : "Reconnecting"}</span>
      </div>
      {current ? (
        <div className="match-stage">
          <div className="score-stage">
            <div className="score-stage-top"><span>{current.batting_team} batting</span><span>{match.overs_limit} overs</span></div>
            <div className="score-team">Current innings</div>
            <div className="score-giant score-change" role="status" aria-label={`${current.runs} runs for ${current.wickets} wickets`}>
              {current.runs}<span>/{current.wickets}</span>
            </div>
            <dl className="score-context">
              <div><dt>Overs</dt><dd>{current.overs}</dd></div>
              <div><dt>Run rate</dt><dd>{current.run_rate}</dd></div>
              <div><dt>{match.target ? "Target" : "Innings"}</dt><dd>{match.target || current.innings_number || "—"}</dd></div>
            </dl>
            {first && <p className="muted">{first.batting_team}: {first.runs}/{first.wickets} ({first.overs})</p>}
          </div>
          <aside className="match-rail">
            <div className="rail-block"><h3>Match situation</h3><div className="rail-stat"><span>Required rate</span><strong>{match.required_run_rate || "—"}</strong></div></div>
            <div className="rail-block"><h3>At the crease</h3><p>{match.striker || "Data pending"}</p><p className="muted">{match.non_striker || "Data pending"}</p></div>
            <div className="rail-block"><h3>Progress</h3><p>{current.overs} of {match.overs_limit} overs</p></div>
          </aside>
        </div>
      ) : <p>The match has not started yet.</p>}
      {match.result && <p className="result">{match.status === "completed" ? "" : "Previous game: "}{match.result}</p>}
    </section>
  );
}
