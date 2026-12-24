// Shared by the Login and Signup pages.
import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { errorText } from "../api/client.js";
import { useAuth } from "../context/AuthContext.jsx";

export default function AuthForm({ mode }) {
  const isSignup = mode === "signup";
  const auth = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const field = (key, label, type) => (
    <label>
      {label}
      {key === "password" ? (
        <span className="password-field">
          <input
            type={showPassword ? "text" : "password"}
            value={form[key]}
            required
            minLength={isSignup ? 8 : undefined}
            onChange={(e) => setForm({ ...form, [key]: e.target.value })}
          />
          <button type="button" className="password-toggle" onClick={() => setShowPassword((shown) => !shown)} aria-label={showPassword ? "Hide password" : "Show password"}>
            {showPassword ? "Hide" : "Show"}
          </button>
        </span>
      ) : (
        <input
          type={type}
          value={form[key]}
          required
          onChange={(e) => setForm({ ...form, [key]: e.target.value })}
        />
      )}
    </label>
  );

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await (isSignup ? auth.signup(form) : auth.login(form));
      navigate(location.state?.from || "/live");
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
    }
  }

  return (
    <div className="auth-page">
    <form className="auth-form" onSubmit={submit}>
      <div className="eyebrow">Krikbuzz member access</div>
      <h1>{isSignup ? "Join the terrace." : "Welcome back."}</h1>
      {isSignup && field("name", "Name", "text")}
      {field("email", "Email", "email")}
      {field("password", "Password", "password")}
      {error && <p className="error">{error}</p>}
      <button disabled={busy}>{isSignup ? "Sign up" : "Log in"}</button>
      <p className="muted">
        {isSignup ? (
          <>Have an account? <Link to="/login">Log in</Link></>
        ) : (
          <>New here? <Link to="/signup">Sign up</Link></>
        )}
      </p>
    </form>
    </div>
  );
}
