"""A7: PPO (stable-baselines3) on a gymnasium env wrapping game.Game. Needs .venv (see README).
Opponents: 3 zero-token agents drawn per round from Euristica, RL, CFR, Casuale.
Train: .venv/bin/python source/ppo.py [timesteps]  -> output/a7_ppo.zip"""
import random
import sys
from pathlib import Path

import gymnasium as gym
import numpy as np

from game import CARDS, N_PLAYERS, Game, score

MODEL_FILE = Path(__file__).resolve().parent.parent / "output" / "a7_ppo.zip"
ACTIONS = ("take", "pass")
N_OBS = 5 + len(CARDS) * N_PLAYERS


def obs(view):
    """Flat vector: card, pot, own tokens, deck left, net cost, then own and each opponent's cards
    (seat order from me), one bit per card value."""
    me, card = view["me"], view["card"] or 0  # None at round end
    mine = view["cards"][me]
    net = score(mine + [card], 0) - score(mine, 0) - view["pot"]
    v = np.zeros(N_OBS, dtype=np.float32)
    v[:5] = card / 35, view["pot"] / 20, view["my_tokens"] / 20, view["deck_left"] / 23, net / 35
    for i in range(N_PLAYERS):
        for c in view["cards"][(me + i) % N_PLAYERS]:
            v[5 + i * len(CARDS) + c - CARDS[0]] = 1
    return v


class NoThanksEnv(gym.Env):
    """One episode = one round from the seat of the learner; opponents play in between."""
    action_space = gym.spaces.Discrete(2)  # 0 take, 1 pass
    observation_space = gym.spaces.Box(-1, 2, (N_OBS,), np.float32)

    def __init__(self):
        from agents import heuristic, rand  # late import: agents imports this module
        from cfr import cfr_agent
        from rl import rl_agent
        self.pool = [heuristic, rl_agent, cfr_agent, rand]

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        rng = random.Random(int(self.np_random.integers(2**31)))
        self.g = Game(rng.random())
        self.seat = rng.randrange(N_PLAYERS)
        self.opp = [rng.choice(self.pool) for _ in range(N_PLAYERS)]
        self._advance()
        return obs(self.g.view(self.seat)), {}

    def _advance(self):
        """Play opponents and the learner's forced takes until the learner has a real choice."""
        g = self.g
        while not g.over and (g.player != self.seat or len(g.legal()) == 1):
            p = g.player
            g.step("take" if p == self.seat else self.opp[p](g.view(p), g.legal())[0])

    def step(self, action):
        g = self.g
        g.step(ACTIONS[action] if ACTIONS[action] in g.legal() else "take")
        self._advance()
        reward = 0.0
        if g.over:
            sc = g.scores()
            reward = ((sum(sc) - sc[self.seat]) / (N_PLAYERS - 1) - sc[self.seat]) / 10  # margin, scaled
        return obs(g.view(self.seat)), reward, g.over, False, {}


_model = None


def ppo_agent(view, legal):
    global _model
    if legal == ["take"]:
        return "take", "obbligato: 0 gettoni"
    if _model is None:
        from stable_baselines3 import PPO
        _model = PPO.load(MODEL_FILE, device="cpu")
    o, _ = _model.policy.obs_to_tensor(obs(view))
    pt = float(_model.policy.get_distribution(o).distribution.probs[0, 0].detach())
    return ("take" if pt >= 0.5 else "pass"), f"rete PPO: prendo {pt:.0%}"


def train(timesteps, seed=0):
    from stable_baselines3 import PPO
    from stable_baselines3.common.env_checker import check_env
    check_env(NoThanksEnv())
    model = PPO("MlpPolicy", NoThanksEnv(), seed=seed, device="cpu", verbose=0)
    model.learn(total_timesteps=timesteps, progress_bar=False)
    MODEL_FILE.parent.mkdir(exist_ok=True)
    model.save(MODEL_FILE)


if __name__ == "__main__":
    import torch
    from agents import heuristic, rand
    from cfr import cfr_agent
    from rl import margin, rl_agent
    torch.set_num_threads(1)  # small MLP: threads cost more than they give
    train(int(sys.argv[1]) if len(sys.argv) > 1 else 1_000_000)
    random.seed(1)
    ms = {n: margin(ppo_agent, f) for n, f in
          (("Casuale", rand), ("Euristica", heuristic), ("RL", rl_agent), ("CFR", cfr_agent))}
    print("A7 margin vs 3 " + ", vs 3 ".join(f"{n} {m:+.1f}" for n, m in ms.items()))
    assert ms["Casuale"] > 0, "PPO must beat random"
    print("ppo.py OK")
