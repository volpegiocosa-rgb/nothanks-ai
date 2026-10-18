"""Local webapp: python3 server.py, then open http://127.0.0.1:8765"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from agents import AGENTS, finish
from game import Game

PORT = 8765
INDEX = Path(__file__).with_name("index.html")

# ponytail: one global game, single local user; per-session games if ever shared
state = {"game": None, "seats": None}


def snapshot():
    g, seats = state["game"], state["seats"]
    if g is None:
        return {"game": None, "agents": list(AGENTS)}
    human = seats.index("human") if "human" in seats else None
    return {
        "agents": list(AGENTS),
        "seats": seats,
        "human": human,
        **g.view(human if human is not None else 0),
        "tokens": g.tokens,  # human UI only; AI agents get g.view(p), never this
        "scores": g.scores() if g.over else None,
        "legal": g.legal(),
        "log": g.log[-12:],
    }


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self.reply(200, INDEX.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/state":
            self.reply(200, snapshot())
        else:
            self.reply(404, {"error": "not found"})

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}")
            g, seats = state["game"], state["seats"]
            if self.path == "/new":
                seats = body["seats"]
                if len(seats) != 4 or seats.count("human") > 1 or \
                        any(s != "human" and s not in AGENTS for s in seats):
                    raise ValueError("seats: 4 entries, max 1 human, known agents only")
                state.update(game=Game(body.get("seed")), seats=seats)
            elif self.path == "/move":  # human move
                if g is None or seats[g.player] != "human":
                    raise ValueError("not the human's turn")
                g.step(body["action"])
            elif self.path == "/step":  # one AI move
                if g is None or g.over or seats[g.player] == "human":
                    raise ValueError("not an AI's turn")
                p = g.player
                g.step(*AGENTS[seats[p]](g.view(p), g.legal()))
            else:
                return self.reply(404, {"error": "not found"})
            if state["game"].over and self.path != "/new":
                finish(state["game"], seats)
            self.reply(200, snapshot())
        except (ValueError, KeyError, TypeError) as e:
            self.reply(400, {"error": str(e)})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"No Thanks! on http://127.0.0.1:{PORT}")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
