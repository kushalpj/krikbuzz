import { CommentaryList } from "../components/Balls.jsx";

export default function Commentary() {
  return (
    <div className="page">
      <div className="page-head"><div><div className="eyebrow">Ball by ball</div><h1>Commentary.</h1></div></div>
      <CommentaryList />
    </div>
  );
}
