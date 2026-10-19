"""LLM agents via `claude -p` (subscription, no API key). Agent: f(view, legal) -> (action, why)."""
import json
import subprocess
import tempfile
import time
from collections import defaultdict
from pathlib import Path

from rl import q_values

RULES = """You are playing the card game No Thanks! (4 players, one single scoring round).
Rules:
- Cards 3-35; 9 are removed unseen at setup, so 24 are played. Lowest score wins.
- Each player starts with 11 Pass tokens, kept secret.
- On your turn, either place 1 Pass token on the active card (pass, play moves left),
  or take the active card plus all tokens on it; then a new card is turned and you
  decide again. You may not pass with 0 tokens.
- The round ends when the last card is taken.
- Scoring: each card scores its face value, but in a run of consecutive cards only
  the lowest card counts (8,13,14,15,17 = 8+13+17 = 38). Then -1 per token left
  (38 points with 13 tokens = 25).
Tips from the rulebook:
- It is usually better to take a card with some tokens on it than to be stuck
  having to take a card because you have no tokens left.
- You may pass on a card you want, knowing others will not want it, to collect
  more tokens; but others may take it first.
- 9 cards are removed: bridging a gap may be impossible, more so the wider the gap."""

STRATEGY = """
Expert strategy:
- Net cost of taking = (score after taking - score before) - tokens on the card.
  A card adjacent to one of your runs costs 0 points (or less) before tokens.
- Tokens are worth 1 point each and are your only defence: below ~3 tokens you
  will be forced to take bad cards, so value tokens more when low.
- High cards (25+) with few tokens are bad unless they extend your run; let
  them circulate and collect tokens, take when net cost is small.
- A card that extends YOUR run but nobody else's: pass once or twice to milk
  tokens if opponents cannot use it (check their cards), then take it.
- A card that extends an opponent's run: they will want it, take it yourself
  only if cheap for you.
- Late in the round (few cards left) tokens matter less than avoiding cards:
  remaining tokens only subtract 1 each at the end."""

ASK = "Reply on one line: take or pass, a colon, then your reason in Italian (max 12 words)."

STRICT = False  # tournament_llm sets True: failure raises instead of falling back to take

# ponytail: in-memory stats per agent, persisted only by the G5 report
STATS = defaultdict(lambda: defaultdict(float))


def describe(view, legal):
    me = view["me"]
    lines = [
        f"You are player {me}.",
        f"Active card: {view['card']} with {view['pot']} tokens on it.",
        f"Cards left in the deck after this one: {view['deck_left']}.",
        f"Your tokens: {view['my_tokens']} (opponents' tokens are secret).",
        "Cards in play:",
    ]
    for p, cs in enumerate(view["cards"]):
        who = "you" if p == me else f"player {p}"
        lines.append(f"  {who}: {' '.join(map(str, cs)) or '-'}")
    lines.append(f"Legal moves: {', '.join(legal)}. {ASK}")
    return "\n".join(lines)


def parse(text, legal):
    """'take: reason' -> ("take", "reason"); None if move missing, ambiguous or illegal."""
    lines = text.strip().splitlines()
    if len(lines) > 1:  # opus sometimes reasons first and puts the answer on the last line
        r = parse(lines[-1], legal)
        if r:
            return r
    head, _, why = text.strip().partition(":")
    words = {w.strip(".!*\"'`") for w in head.lower().split()}
    hits = [a for a in ("take", "pass") if a in words]
    return (hits[0], why.strip()[:120]) if len(hits) == 1 and hits[0] in legal else None


def ask(name, model, system, prompt):
    """One `claude -p` call, stats tracked under name; returns the answer text or None."""
    s = STATS[name]
    s["calls"] += 1
    t0 = time.time()
    try:
        out = subprocess.run(
            ["claude", "-p", "--model", model, "--output-format", "json",
             "--setting-sources", "", "--strict-mcp-config", "--tools", "",
             "--no-session-persistence", "--system-prompt", system, prompt],
            capture_output=True, text=True, timeout=120, cwd=tempfile.gettempdir())
        d = json.loads(out.stdout)
        u = d["usage"]
        s["in_tokens"] += u["input_tokens"] + u["cache_creation_input_tokens"] + u["cache_read_input_tokens"]
        s["out_tokens"] += u["output_tokens"]
        s["cost_usd"] += d.get("total_cost_usd", 0)
        return None if d.get("is_error") else d["result"]
    except (subprocess.TimeoutExpired, json.JSONDecodeError, KeyError):
        return None
    finally:
        s["seconds"] += time.time() - t0


def llm_agent(name, model, system, extra=lambda view: ""):
    """system: str or callable() -> str; extra(view) adds context before the state."""
    def agent(view, legal):
        if legal == ["take"]:  # forced move, no tokens spent
            return "take", "obbligato: 0 gettoni"
        sysp = system() if callable(system) else system
        text = ask(name, model, sysp, extra(view) + describe(view, legal))
        if text is None:  # call failed (limit, timeout): one retry
            text = ask(name, model, sysp, extra(view) + describe(view, legal))
        action = text and parse(text, legal)
        if not action and STRICT:  # tournaments must not score a failed call as "take"
            raise RuntimeError(f"{name}: no valid answer from claude -p")
        if not action:  # invalid or failed answer: count it, fall back to always-legal take
            STATS[name]["invalid"] += 1
            return "take", "risposta non valida, prendo"
        return action
    return agent


# --- A2 Rinforzo: RL Q-values (cold) + lessons rewarded by results (warm) ---
LESSONS_FILE = Path(__file__).resolve().parent.parent / "output" / "a2_lessons.json"
LESSONS_IN_PROMPT = 5
LESSONS_KEPT = 20


def load_lessons():
    return json.loads(LESSONS_FILE.read_text()) if LESSONS_FILE.exists() else []  # [{text, avg, n}]


def top_lessons():
    return sorted(load_lessons(), key=lambda l: -l["avg"])[:LESSONS_IN_PROMPT]


def a2_system():
    ls = top_lessons()
    if not ls:
        return RULES
    return RULES + "\nLessons from your past rounds (best results first):\n" + \
        "\n".join(f"- {l['text']}" for l in ls)


def a2_extra(view):
    qt, qp = q_values(view)
    fmt = lambda q: "unknown" if q is None else f"{q:+.1f}"
    return ("RL advisor (self-play Q-learning), expected final margin vs opponents' mean, "
            f"higher is better: take {fmt(qt)}, pass {fmt(qp)}.\n")


def a2_learn(g, p):
    """End of round: reward lessons used this round, then distil one new lesson."""
    sc = g.scores()
    reward = (sum(sc) - sc[p]) / (len(sc) - 1) - sc[p]
    lessons, used = load_lessons(), {l["text"] for l in top_lessons()}
    for l in lessons:
        if l["text"] in used:
            l["n"] += 1
            l["avg"] += (reward - l["avg"]) / l["n"]
    moves = "\n".join(f"card {c}, {pot} tokens on it: {a} ({why})" for q, c, pot, a, why in g.log if q == p)
    text = ask("Rinforzo", "opus", "You coach a No Thanks! player. Answer with one lesson only.",
               f"{RULES}\n\nYour moves as player {p}:\n{moves}\nFinal cards: {g.cards}\n"
               f"Scores: {sc} (you: {sc[p]}, margin vs others' mean {reward:+.1f}).\n"
               "Write ONE concrete lesson for future rounds, max 25 words, English.")
    if text:
        lessons.append({"text": text.strip()[:300], "avg": reward, "n": 1})
    lessons = sorted(lessons, key=lambda l: -l["avg"])[:LESSONS_KEPT]
    LESSONS_FILE.parent.mkdir(exist_ok=True)
    LESSONS_FILE.write_text(json.dumps(lessons, indent=1, ensure_ascii=False))


LLM_AGENTS = {
    "Regolamento": llm_agent("Regolamento", "sonnet", RULES),
    "Esperto": llm_agent("Esperto", "sonnet", RULES + STRATEGY),
    "Rinforzo": llm_agent("Rinforzo", "opus", a2_system, a2_extra),
}
END_HOOKS = {"Rinforzo": a2_learn}


if __name__ == "__main__":
    assert parse("Take: corre con il 5", ["take", "pass"]) == ("take", "corre con il 5")
    assert parse("**pass**", ["take", "pass"]) == ("pass", "")
    assert parse("take or pass: boh", ["take", "pass"]) is None
    assert parse("It fits their run, they will take it.\n\npass: costa troppo", ["take", "pass"]) == ("pass", "costa troppo")
    assert parse("pass", ["take"]) is None
    v = {"me": 1, "player": 1, "card": 34, "pot": 0, "deck_left": 20, "my_tokens": 11,
         "cards": [[], [5], [], []], "over": False}
    print(describe(v, ["take", "pass"]))
    for n, f in LLM_AGENTS.items():
        print(n, f(v, ["take", "pass"]), dict(STATS[n]))  # 34 for free: expect pass
    print("llm.py OK")
