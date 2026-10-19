"""AI players. Each agent: f(view, legal) -> (action, why), action "take" | "pass"."""
import random

from cfr import cfr_agent
from game import Game, score
from llm import END_HOOKS, LLM_AGENTS
from mc import mc_agent, search_agent
from rl import rl_agent

# Calibration knobs for A5: max net cost accepted with plenty / few tokens.
A5_THRESH = 2
A5_THRESH_LOW = 8
A5_LOW_TOKENS = 3


def heuristic(view, legal):
    """A5: take when the card's net cost (score delta minus pot) is low enough."""
    if legal == ["take"]:
        return "take", "obbligato: 0 gettoni"
    mine = view["cards"][view["me"]]
    net = score(mine + [view["card"]], 0) - score(mine, 0) - view["pot"]
    thresh = A5_THRESH_LOW if view["my_tokens"] <= A5_LOW_TOKENS else A5_THRESH
    if net <= thresh:
        return "take", f"costo netto {net} <= soglia {thresh}"
    return "pass", f"costo netto {net} > soglia {thresh}"


def rand(view, legal):
    return random.choice(legal), "casuale"


AGENTS = {**LLM_AGENTS, "RL": rl_agent, "CFR": cfr_agent, "MC": mc_agent, "Ricerca": search_agent, "Euristica": heuristic, "Casuale": rand}
try:  # A7 only when run from .venv (gymnasium, stable-baselines3) and trained
    from ppo import MODEL_FILE, ppo_agent
    if MODEL_FILE.exists():
        AGENTS["PPO"] = ppo_agent
except ImportError:
    pass
from distill import MODEL as A10_MODEL, az_agent  # A10: numpy only at play time (torch only to train)
if A10_MODEL.exists():
    AGENTS["Autodidatta"] = az_agent


def finish(g, seats):
    """Round over: let learning agents update their memory."""
    for p, s in enumerate(seats):
        if s in END_HOOKS:
            END_HOOKS[s](g, p)


def play(seats, seed=None):
    """Play one round with agent names in seats; return scores."""
    g = Game(seed)
    while not g.over:
        p = g.player
        g.step(*AGENTS[seats[p]](g.view(p), g.legal()))
    finish(g, seats)
    return g.scores()


if __name__ == "__main__":
    random.seed(0)
    a5 = rnd = 0
    for s in range(500):
        sc = play(["Euristica", "Casuale", "Casuale", "Casuale"], s)
        a5 += sc[0]
        rnd += sum(sc[1:]) / 3
    print(f"avg score over 500 rounds: A5 {a5 / 500:.1f}, random {rnd / 500:.1f}")
    assert a5 < rnd, "heuristic must beat random"
    print("agents.py OK")
