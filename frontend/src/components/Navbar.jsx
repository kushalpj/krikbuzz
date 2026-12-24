import { Link, NavLink, useNavigate } from "react-router-dom";
import { useState } from "react";
import { useAuth } from "../context/AuthContext.jsx";
import { useTheme } from "../context/ThemeContext.jsx";
import { useMatch } from "../context/MatchContext.jsx";

const links = [
  ["/", "Home"],
  ["/live", "Live Scores"],
  ["/scorecard", "Scorecard"],
  ["/commentary", "Commentary"],
  ["/predictions", "Predictions"],
  ["/leaderboard", "Leaderboard"],
];

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { theme, toggleTheme } = useTheme();
  const { match } = useMatch();
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <header className={`site-header ${menuOpen ? "menu-open" : ""}`}>
      <div className="topbar">
        <Link to="/" className="brand" aria-label="Krikbuzz Live home">
          <span className="brand-name">Krikbuzz</span>
          <span className="brand-live">Live</span>
        </Link>
        <nav className="primary-nav" onClick={() => setMenuOpen(false)}>
          {links.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === "/"}>{label}</NavLink>
          ))}
          {user?.role === "admin" && <NavLink to="/admin">Admin</NavLink>}
        </nav>
        <div className="header-actions">
          <button className="theme-toggle" type="button" onClick={toggleTheme} aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}>
            {theme === "dark" ? "☼" : "☾"}
          </button>
          {user ? (
            <>
              <NavLink className="account-link" to="/profile">{user.name}</NavLink>
              <button className="ghost" onClick={async () => { await logout(); navigate("/"); }}>Log out</button>
            </>
          ) : (
            <>
              <NavLink className="header-login" to="/login">Log in</NavLink>
              <Link to="/signup" className="button">Sign up</Link>
            </>
          )}
          <button className="menu-toggle" type="button" aria-expanded={menuOpen} aria-label="Toggle navigation" onClick={() => setMenuOpen((open) => !open)}>☰</button>
        </div>
      </div>
      <div className="live-strip" aria-label="Live match navigation">
        <div className="live-strip-inner">
          {match ? (
            <>
              <div className="live-strip-label">Live</div>
              <Link className="live-strip-match" to="/live">
                <strong>{match.team_a} vs {match.team_b}</strong>
                <span>{match.title}</span>
              </Link>
            </>
          ) : <div className="live-strip-empty">Connecting to live scores…</div>}
        </div>
      </div>
    </header>
  );
}
