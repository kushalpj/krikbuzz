import { useAuth } from "../context/AuthContext.jsx";

export default function Profile() {
  const { user } = useAuth();
  return (
    <div className="page">
      <div className="page-head"><div><div className="eyebrow">Member profile</div><h1>{user.name}</h1></div></div>
      <section className="card narrow">
        <p><span className="muted">Email</span><br />{user.email}</p>
        <p><span className="muted">Role</span><br />{user.role}</p>
      </section>
    </div>
  );
}
