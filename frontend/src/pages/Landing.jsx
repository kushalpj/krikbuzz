import { Link } from "react-router-dom";
import { useMatch } from "../context/MatchContext.jsx";

function initials(name = "") {
  return name.split(/\s+/).map((part) => part[0]).join("").slice(0, 2).toUpperCase() || "—";
}

export default function Landing() {
  const { match, balls } = useMatch();
  const current = match?.innings?.[match.innings.length - 1];

  return (
    <div className="page">
      <div className="section-heading">
        <div>
          <div className="eyebrow">Live cricket</div>
          <h2>Matches</h2>
        </div>
        <Link to="/live">Match centre →</Link>
      </div>

      <div className="home-grid">
        <section>
          {match ? (
            <article className="featured-match">
              <div className="featured-head">
                <span>{match.title}</span>
                <span className="live-label">{match.status || "Live"}</span>
              </div>
              <div className="featured-body">
                <div>
                  <div className="team-line">
                    <span className="team-logo">{initials(match.team_a)}</span>
                    <span className="team-name">{match.team_a}</span>
                    <span className="team-score">{match.innings?.[0]?.batting_team === match.team_a ? `${match.innings[0].runs}/${match.innings[0].wickets}` : "—"}</span>
                  </div>
                  <div className="team-line">
                    <span className="team-logo">{initials(match.team_b)}</span>
                    <span className="team-name">{match.team_b}</span>
                    <span className="team-score">{current?.batting_team === match.team_b ? `${current.runs}/${current.wickets}` : "—"}</span>
                  </div>
                </div>
                <div>
                  <span className="eyebrow">Current innings</span>
                  <div className="team-score">{current ? `${current.runs}/${current.wickets}` : "—"}</div>
                  <div className="muted">{current ? `${current.overs} overs · RR ${current.run_rate}` : "Awaiting play"}</div>
                </div>
              </div>
              <div className="featured-meta">
                {current?.batting_team || "Teams"} batting
                {match.target ? ` · Target ${match.target}` : ""}
                {match.required_run_rate ? ` · RR required ${match.required_run_rate}` : ""}
              </div>
              <Link to="/live" className="button scoreboard-link">View scorecard</Link>
            </article>
          ) : (
            <div className="card" role="status">Connecting to live match data…</div>
          )}

          {balls.length > 0 && (
            <section className="match-list-section">
              <div className="section-title"><h2>Latest from the match</h2></div>
              <div className="match-list">
                {[...balls].reverse().slice(0, 3).map((ball) => (
                  <div className="match-list-item" key={ball.seq}>
                    <span className="eyebrow">Over {ball.over - 1}.{ball.ball}</span>
                    <h3>{ball.commentary || "Delivery recorded"}</h3>
                    <p>{ball.wicket ? "Wicket" : `${ball.runs} run${ball.runs === 1 ? "" : "s"}`}</p>
                  </div>
                ))}
              </div>
            </section>
          )}
        </section>

        <aside className="home-sidebar">
          <section className="card">
            <div className="section-title"><h2>Match schedule</h2></div>
            {match ? (
              <ul className="schedule-list">
                <li>
                  <strong>{match.team_a} vs {match.team_b}</strong>
                  <span>{match.title} · {match.status || "Schedule not supplied"}</span>
                </li>
              </ul>
            ) : <p className="muted">Schedule unavailable.</p>}
            <p className="muted">No additional fixtures are available from the current match feed.</p>
          </section>
          <section className="card">
            <div className="section-title"><h2>Match centre</h2></div>
            <div className="quick-links">
              <Link to="/commentary">Live commentary</Link>
              <Link to="/scorecard">Full scorecard</Link>
              <Link to="/predictions">Predictions</Link>
              <Link to="/chat">Fan chat</Link>
              <Link to="/assistant">Ask Match AI</Link>
            </div>
          </section>
        </aside>
      </div>

      {match?.result && (
        <section className="match-list-section">
          <div className="section-title"><h2>Recent result</h2></div>
          <div className="card">{match.result}</div>
        </section>
      )}
    </div>
  );
}
