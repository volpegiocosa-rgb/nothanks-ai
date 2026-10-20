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

## Esiti dei tornei
- G5 (zero token, 70 tavoli, 28000 round duplicati): 1° Autodidatta (+20,38; senza Casuale +8,76 ±0,27), 2° PPO e 3° Ricerca. Autodidatta batte ogni agente a coppie, Ricerca di +2,1. PPO è secondo solo grazie a Casuale (senza: +0,99).
- G5.1-G5.3 (agenti LLM a tavoli misti, setup accoppiati, formato risposta `STRICT`): tutti gli LLM battono Euristica di 13-21 punti ma nessuna coppia è separabile (errore ±3-5 a 30-60 round). Rinforzo a 60 round: +9,1 (diff +17,9 ±3,1), nessun guadagno visibile dall'apprendimento persistente.
- G5.3 (A11 Haiku con il consiglio di A10, 300 round previsti, 133 completati; 167 falliti per formato): diff vs Autodidatta −0,06 ±2,60. Regola fissata in anticipo: tenere Haiku solo con almeno +2,6. Scartato.
- G6b (classifica unica, formato G5.1, 300 setup accoppiati, diff di margine vs Euristica): Autodidatta +21,52 ±2,05 e Ricerca +20,22 ±2,04 in testa, indistinguibili (−1,30 ±1,80). Dietro di 6-12 punti, nello stesso gruppo: PPO +13,73, RL +11,57, CFR +10,23, MC +8,27 (solo PPO vs MC si separa, 2,6 errori standard). Euristica 0, Casuale −89,69. LLM incompleti per 49 round falliti (`STRICT`, causa non verificata): Rinforzo +17,76 ±2,96 (69 round) non separabile da nessuno; Regolamento +15,68 ±3,66 (82 round) sotto Autodidatta e Ricerca di circa 2,2-2,3 errori standard, non separabile da PPO. Rinforzo e Regolamento non si distinguono tra loro (−0,5 errori standard). Chiuso così per scelta: completare i 49 round non cambierebbe la lettura. Report: `output/g6b_report.md`.
- Costi reali: calibrazione 30 round = 4% del piano Pro; Regolamento 0,12%/round, Esperto 0,08%, Rinforzo 0,19%.
