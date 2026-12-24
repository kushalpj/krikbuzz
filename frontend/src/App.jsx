// Which page shows for which web address.
import { Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar.jsx";
import ProtectedRoute from "./components/ProtectedRoute.jsx";
import Admin from "./pages/Admin.jsx";
import Assistant from "./pages/Assistant.jsx";
import Chat from "./pages/Chat.jsx";
import Commentary from "./pages/Commentary.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Landing from "./pages/Landing.jsx";
import Leaderboard from "./pages/Leaderboard.jsx";
import Login from "./pages/Login.jsx";
import Predictions from "./pages/Predictions.jsx";
import Profile from "./pages/Profile.jsx";
import Scorecard from "./pages/Scorecard.jsx";
import Signup from "./pages/Signup.jsx";

const protect = (page, adminOnly = false) => (
  <ProtectedRoute adminOnly={adminOnly}>{page}</ProtectedRoute>
);

export default function App() {
  return (
    <>
      <a className="skip" href="#content">Skip to content</a>
      <Navbar />
      <main id="content" className="container">
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/signup" element={<Signup />} />
          <Route path="/login" element={<Login />} />
          <Route path="/live" element={<Dashboard />} />
          <Route path="/scorecard" element={<Scorecard />} />
          <Route path="/commentary" element={<Commentary />} />
          <Route path="/leaderboard" element={<Leaderboard />} />
          <Route path="/chat" element={<Chat />} />
          <Route path="/predictions" element={protect(<Predictions />)} />
          <Route path="/assistant" element={protect(<Assistant />)} />
          <Route path="/profile" element={protect(<Profile />)} />
          <Route path="/admin" element={protect(<Admin />, true)} />
          <Route path="*" element={<h1>Page not found</h1>} />
        </Routes>
      </main>
    </>
  );
}
