# CLAUDE.md — No Thanks! AI

Read `docs/contratto.md` first (decisions, agents, gates). Spec: `istruzioni.md` (do not edit).

## Rules of the user (from istruzioni.md)
- Ask questions with AskUserQuestion on contradictions, quick wins, missing context.
- Do not waste tokens; say when `/compact` is useful and write its prompt.
- Propose `superpowers` only if useful, start it only if authorized.
- Use `ponytail` against over-engineering.
- With subagents, check whether Haiku is enough.
- Answer in Italian.

## Fixed decisions
- One single round per game, always (training, tournament, UI).
- LLM backend: `claude -p` CLI (subscription), see `llm.ask`.
- Python stdlib + vanilla HTML/JS, no dependencies. Only exceptions: A7 `ppo.py` (gymnasium, stable-baselines3, torch CPU) and A10 `distill.py` (torch + numpy, already in the venv) in `.venv`, optional import in `agents.py`.

## Code conventions
- Agent = `f(view, legal) -> (action, why)`, registered in `AGENTS` (`source/agents.py`).
  `why` is a short Italian rationale shown in the UI log.
- Agents get only `Game.view(p)`: never other players' tokens.
- Learning agents add an end-of-round hook in `END_HOOKS` (called by `agents.finish`).
- Each module keeps an `assert`-based `__main__` self-check; run it after changes.
- Shortcuts with a known limit carry a `ponytail:` comment.

## Gates
G1 engine · G2 heuristic + webapp · G3 A1/A3 · G4 A4 + A2 · G5 tournament + report in `output/` · G5.1-G5.3 LLM tournaments (`tournament_llm.py`).
