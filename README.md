# No Thanks! AI

AI agents trained in different ways play the card game *No Thanks!*
(4 players, one single scoring round). Goal: check feasibility.
Webapp for 4 AI or 3 AI + 1 human.

## Requirements
- Python 3 (stdlib only, no dependencies).
- `claude` CLI logged in (subscription) for the LLM agents.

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
| `Euristica` | A5 | fixed rule: take if net cost is low | none |
| `Casuale` | - | random baseline | none |

## Training and checks
```bash
cd source
python3 game.py            # engine self-check
python3 agents.py          # heuristic beats random
python3 rl.py 300000       # cold training A4 (continues from output/a4_q.json)
python3 llm.py             # LLM agents smoke test (real claude -p calls)
```
A2 warm training happens automatically at the end of every round it plays.

## Layout
- `source/` code: `game.py` engine, `agents.py` registry + heuristic, `rl.py` A4, `llm.py` A1/A2/A3, `server.py` + `index.html` webapp.
- `docs/contratto.md` operative contract (requirements, decisions, gates).
- `output/` trained models and reports.
- `istruzioni.md`, `mfg5715-rules-en.pdf` original spec and rules.
