# No Thanks! AI

AI agents trained in different ways play the card game *No Thanks!*
(4 players, one single scoring round). Goal: check feasibility.
Webapp for 4 AI or 3 AI + 1 human.

## Requirements
- Python 3 (stdlib only, no dependencies).
- `claude` CLI logged in (subscription) for the LLM agents.
- Only for A7 `PPO` and A10 `Autodidatta`: a venv with gymnasium + stable-baselines3 (torch CPU).
  ```bash
  python3 -m venv .venv
  .venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu
  .venv/bin/pip install gymnasium stable-baselines3
  ```
  Run `server.py` with `.venv/bin/python` to get `PPO` in the UI; plain `python3` hides it.

## Run
```bash
cd source
python3 server.py          # open http://127.0.0.1:8765
```
Pick 4 seats (`human` at most once), press "Nuova partita".
"Mostra gettoni avversari" shows opponents' tokens to the human only:
AI agents always see only their own tokens (`Game.view(p)`).
The log shows each move with the agent's short rationale.

## Agents
| UI name | Id | Training | Tokens |
|---|---|---|---|
| `Regolamento` | A1 | LLM (Sonnet), rulebook only | yes |
| `Rinforzo` | A2 | LLM (Opus) + RL Q-values (cold) + lessons rewarded by results (warm, `output/a2_lessons.json`) | yes |
| `Esperto` | A3 | LLM (Sonnet), rulebook + expert strategy | yes |
| `RL` | A4 | Monte Carlo Q-learning by self-play (`output/a4_q.json`) | none |
| `CFR` | A6 | Monte Carlo CFR+ by self-play, mixed strategy (`output/a6_cfr.json`) | none |
| `PPO` | A7 | PPO (gymnasium + stable-baselines3) vs mixed zero-token opponents (`output/a7_ppo.zip`), needs `.venv` | none |
| `MC` | A8 | none: Monte Carlo determinization (samples unseen cards, rollouts vs A5/A4/A6 opponents) at every move | none |
| `Autodidatta` | A10 | MLP trained on A9's search, then refined by an AlphaZero-like self-play loop; numpy inference + short lookahead (`output/a10.npz`) | none |
| `Ricerca` | A9 | none: Pluribus-like search, A6 blueprint for itself, opponents as blueprint variants (plain / biased to take / to pass) or A5 | none |
| `Euristica` | A5 | fixed rule: take if net cost is low | none |
| `Casuale` | - | random baseline | none |

## Training and checks
```bash
cd source
python3 game.py            # engine self-check
python3 agents.py          # heuristic beats random
python3 rl.py 300000       # cold training A4 (continues from output/a4_q.json)
python3 cfr.py 50000       # training A6 (continues from output/a6_cfr.json)
python3 mc.py [A9]         # A8 (or A9) check + margins (no training, ~10 min)
../.venv/bin/python distill.py gen 1500 && ../.venv/bin/python distill.py train  # A10: ~20 min + 2 min
../.venv/bin/python distill.py az 2  # A10: AlphaZero-like refinement loop (promotes a net only if it beats the previous one)
../.venv/bin/python ppo.py 1000000  # training A7 (from scratch; after A4/A6, used as opponents)
python3 llm.py             # LLM agents smoke test (real claude -p calls)
../.venv/bin/python tournament.py          # G5: zero-token agents, all 70 tables of 4, duplicate decks -> output/g5_report.md
../.venv/bin/python tournament_llm.py 60 Rinforzo g52   # G5.1+: LLM agents on paired setups (costs tokens, cached) -> output/g52_report.md
```
A2 warm training happens automatically at the end of every round it plays.

## Layout
- `source/` code: `game.py` engine, `agents.py` registry + heuristic, `rl.py` A4, `cfr.py` A6, `ppo.py` A7, `mc.py` A8 + A9, `distill.py` A10, `llm.py` A1/A2/A3, `tournament.py` G5, `tournament_llm.py` G5.1-G5.3, `server.py` + `index.html` webapp.
- `docs/contratto.md` operative contract (requirements, decisions, gates).
- `output/` trained models and reports. G5: A10 `Autodidatta` first (+8.8 margin without Casuale, beats every agent head to head). G5.1-G5.3: every LLM agent beats Euristica by 13-21 points but none separates from the others. G6b (300 paired setups, diff vs Euristica): Autodidatta +21.5 and Ricerca +20.2 lead and are tied; PPO, RL, CFR, MC follow 6-12 points behind as one group; LLM agents sit in the middle (Regolamento and Rinforzo incomplete at 82 and 69 rounds, not separable from each other); Haiku advised by A10 adds nothing over A10 alone and was dropped.
- `istruzioni.md` original spec. The official rulebook (`mfg5715-rules-en.pdf`) is used locally but not distributed (copyright of the publisher).
