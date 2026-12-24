// Holds the live match data, so every page shows the same thing.
import { createContext, useContext, useEffect, useReducer, useRef, useState } from "react";
import { connectMatch } from "../realtime/transport.js";

const MatchContext = createContext(null);
export const useMatch = () => useContext(MatchContext);

const empty = { match: null, balls: [], chat: [] };

function reducer(state, message) {
  switch (message.type) {
    case "ball": {
      // Ignore anything we already have: no duplicates, no going backwards.
      const last = state.balls[state.balls.length - 1];
      if (last && message.seq <= last.seq) return state;
      // A new game starts a fresh list.
      const same = last && last.game === message.game;
      return { ...state, balls: same ? [...state.balls, message] : [message] };
    }
    case "commentary":
      return {
        ...state,
        balls: state.balls.map((b) =>
          b.seq === message.seq ? { ...b, commentary: message.commentary } : b
        ),
      };
    case "chat":
      if (state.chat.some((m) => m.id === message.id)) return state;
      return { ...state, chat: [...state.chat, message].slice(-100) };
    case "score":
      return {
        ...state,
        match: message.match,
        balls: state.balls.filter((b) => b.game === message.match.generation),
      };
    default:
      return state;
  }
}

export function MatchProvider({ matchId, children }) {
  const [state, dispatch] = useReducer(reducer, empty);
  const [connection, setConnection] = useState("connecting");
  // The last ball received, used to ask for missed balls after reconnecting.
  const cursor = useRef({ seq: 0 });

  useEffect(() => {
    return connectMatch({
      matchId,
      getCursor: () => cursor.current,
      onStatus: setConnection,
      onMessage: (message) => {
        if (message.type === "ball") cursor.current.seq = Math.max(cursor.current.seq, message.seq);
        dispatch(message);
      },
    });
  }, [matchId]);

  return (
    <MatchContext.Provider value={{ ...state, matchId, connection }}>{children}</MatchContext.Provider>
  );
}
