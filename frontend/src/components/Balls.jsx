// Coloured circles for recent deliveries, and the commentary list.
import { useMatch } from "../context/MatchContext.jsx";

export function ballLabel(ball) {
  if (ball.wicket) return "W";
  if (ball.kind === "wide") return "Wd";
  if (ball.kind === "noball") return `Nb${ball.runs_bat || ""}`;
  if (ball.kind === "bye") return `B${ball.extras}`;
  if (ball.kind === "legbye") return `Lb${ball.extras}`;
  return String(ball.runs);
}

const tone = (ball) =>
  ball.wicket ? "wicket" : ball.runs_bat === 6 ? "six" : ball.runs_bat === 4 ? "four" : "";

export function RecentBalls() {
  const { balls } = useMatch();
  return (
    <section className="timeline">
      <div className="section-title"><div><div className="eyebrow">Delivery trace</div><h2>Recent balls</h2></div></div>
      <div className="delivery-strip">
        {balls.slice(-12).map((b) => (
          <span key={b.seq} className={`ball ${tone(b)}`} role="img" aria-label={b.commentary}>
            {ballLabel(b)}
          </span>
        ))}
        {!balls.length && <p className="muted">No balls yet.</p>}
      </div>
    </section>
  );
}

export function CommentaryList({ limit }) {
  const { balls } = useMatch();
  const newestFirst = [...balls].reverse().slice(0, limit);
  return (
    <section className="timeline">
      <div className="section-title"><div><div className="eyebrow">From the ground</div><h2>Live commentary</h2></div></div>
      <ul className="commentary">
        {newestFirst.map((b) => (
          <li key={b.seq}>
            <span className={`ball ${tone(b)}`}>{ballLabel(b)}</span>
            <span className="muted">
              Inn {b.innings} · {b.over - 1}.{b.ball}
            </span>
            <span>{b.commentary}</span>
          </li>
        ))}
      </ul>
      {!balls.length && <p className="muted">Commentary appears when play starts.</p>}
    </section>
  );
}
