import AskBox from "../components/AskBox.jsx";
import { CommentaryList, RecentBalls } from "../components/Balls.jsx";
import ScoreHeader from "../components/ScoreCardHeader.jsx";
import { NavLink } from "react-router-dom";

export default function Dashboard() {
  return (
    <div className="page">
      <ScoreHeader />
      <nav className="match-tabs" aria-label="Match centre sections">
        <NavLink to="/live">Live</NavLink>
        <NavLink to="/scorecard">Scorecard</NavLink>
        <NavLink to="/commentary">Commentary</NavLink>
        <NavLink to="/predictions">Predictions</NavLink>
        <NavLink to="/leaderboard">Leaderboard</NavLink>
        <NavLink to="/chat">Chat</NavLink>
        <NavLink to="/assistant">Ask AI</NavLink>
      </nav>
      <RecentBalls />
      <div className="grid two" style={{marginTop:"18px"}}>
        <CommentaryList limit={8} />
        <AskBox />
      </div>
    </div>
  );
}
