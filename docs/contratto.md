# Contratto operativo — No Thanks! AI (da istruzioni.md, 2026-10-18)

## Decisioni utente (G0)
- Backend LLM: CLI `claude -p` (abbonamento, niente API key).
- Modello per personalità (Sonnet/Opus), selezionabile in UI.
- Rinforzo = cold training RL classico self-play + warm training LLM con memoria lezioni premiate dal risultato.

## Agenti (5, l'utente sceglie 4 posti)
| # | Agente | Metodo | Modello default |
|---|---|---|---|
| A1 | Regolamento (nome UI `Regolamento`) | LLM, prompt = solo regolamento | Sonnet |
| A2 | Rinforzo ibrido | Q-values da RL self-play (cold) + lezioni in memoria (warm) nel prompt | Opus |
| A3 | Strategia esperta (`Esperto`) | LLM, regolamento + tips/strategie | Sonnet (ASM) |
| A4 | RL puro | Q-learning self-play, zero token | — |
| A6 | CFR (`CFR`) | Monte Carlo CFR+ self-play, stesse feature di A4, strategia mista, zero token | — |
| A7 | PPO (`PPO`) | gymnasium + stable-baselines3 PPO vs avversari misti zero-token (Euristica/RL/CFR/Casuale); unica eccezione stdlib, in `.venv` | — |
| A8 | Monte Carlo (`MC`) | nessun training: a ogni mossa campiona le carte non viste (determinizzazione) e simula il round con avversari A5/A4/A6, zero token | — |
| A9 | Ricerca (`Ricerca`) | stile Pluribus: blueprint A6 + ricerca Monte Carlo di A8; avversari simulati come varianti del blueprint (normale, sbilanciato a prendere, a passare) o A5, zero token | — |
| A10 | Autodidatta (`Autodidatta`) | rete MLP (torch per l'addestramento, inferenza numpy) addestrata a imitare la ricerca di A9 su ~180.000 stati e raffinata con un ciclo stile AlphaZero; lookahead breve con la rete in foglia; primo in G5; A11 (Haiku con il consiglio della rete) provato in G5.3 e scartato: −0,06 ±2,60 vs A10 su 133 round, 167 su 300 falliti per formato; zero token, nessuna simulazione in gioco; seconda eccezione stdlib dopo A7. Variante con autoencoder non supervisionato provata e scartata (peggiore) | — |
| A5 | Euristica (`Euristica`) | regole fisse, baseline | — |

## Requisiti chiave
- FR: motore conforme a `mfg5715-rules-en.pdf`, 4 giocatori, 11 gettoni, carte 3–35, 9 scartate coperte.
- FR: modalità 4 AI e 3 AI + umano, webapp.
- CON: no pass con 0 gettoni; chi prende continua il turno; gettoni segreti, carte pubbliche.
- Scoring: per ogni sequenza conta solo la carta minima; −1 per gettone (esempio Brad = 25).

## Assunzioni
- ASM-001: stack Python stdlib (`http.server`) + HTML/JS vanilla, nessuna dipendenza.
- CON-004 (decisione utente): partita = 1 solo round, sempre (training, torneo, UI). Ammesso dal regolamento ("single scoring round").
- ASM-003: niente varianti Hidden Tiger/Amigo.
- ASM-004 (PROPOSTA): fattibilità = 100% mosse legali + win-rate vs A5 su N partite + token/partita.

## Gate
G1 motore+assert · G2 A5 + webapp umano · G3 A1/A3 · G4 A4 + A2 · G5 torneo + report in `output/`.
