# G6b: classifica unica di tutti gli agenti

Stato: **eseguito e chiuso.** 49 round LLM falliti (Regolamento 82/100, Rinforzo 69/100), non rifatti per scelta. Esito in `docs/contratto.md`, report in `output/g6b_report.md`.

## Obiettivo
Una sola tabella con tutti gli agenti sulla stessa scala, al costo più basso: **differenza accoppiata di margine contro Euristica, sugli stessi setup** (formato G5.1). Livello di affidabilità cercato: errore standard di circa ±2,5 punti o meno per ogni agente.

## Perché serve
G5 classifica 8 agenti zero-token ma non contiene gli LLM. G5.1-G5.3 misurano gli LLM in un altro formato, con 30-60 round (errore ±3-6). Autodidatta compare in entrambi e fa da ponte, ma RL, CFR, PPO, MC, Ricerca e Casuale non hanno mai giocato i setup di G5.1 come agente al posto.

## Regole
1. **Formato:** quello di G5.1. Round k: l'agente siede al posto k%4 con 3 avversari scelti tra Euristica, RL, CFR, PPO, MC, Ricerca (20 terne in ciclo); mazzo dal seme `3*10**6+k`. Tutti gli agenti giocano gli stessi setup (accoppiati).
2. **Scala:** diff vs Euristica (accoppiata) e diff vs Autodidatta. Colonna principale: diff vs Euristica.
3. **Agenti e round:**
   | agente | round | token |
   |---|---|---|
   | Euristica, Autodidatta | 300 (già in cache) | no |
   | RL, CFR, PPO, MC, Ricerca, Casuale | 300 | no |
   | Regolamento | 100 (ora 30) | sì |
   | Rinforzo | 100 (ora 60) | sì |
4. **Esclusi:** Esperto (resta ai 30 round di G5.1, segnato come poco affidabile) e Haiku (scartato in G5.3, 133 round nella cache). Le loro righe compaiono nel report ma non entrano nella classifica finale.
5. **Soglia di lettura:** due agenti sono separati solo se la differenza accoppiata è almeno 2 errori standard. Altrimenti stanno nello stesso gruppo. Regolamento e Rinforzo non saranno separabili tra loro: è un limite accettato.
6. **Sequenza e cache:** una sola invocazione (la cache `output/g51_rounds.json` si riscrive per intero, due processi insieme perdono righe). I round falliti (`STRICT`) non si salvano; un secondo lancio li rifà.
7. **Rinforzo:** gira da solo in un processo (modifica `output/a2_lessons.json`). Prima del lancio copiare le lezioni in `output/a2_lessons_g53.json` come punto di partenza.
8. **Avversario uguale a sé stesso:** se l'agente è anche nella terna, gioca contro una copia di sé. Distorsione piccola, accettata.

## Comando
```bash
cd source
../.venv/bin/python tournament_llm.py 300 Regolamento:100,Rinforzo:100,RL,CFR,PPO,MC,Ricerca,Casuale,Autodidatta g6b > ../output/g6b.log 2>&1
```
Riprende dalla cache. Il report finale è `output/g6b_report.md`.

## Costo e tempo (stime)
- Token: circa 16% del piano Pro (Regolamento 70 round nuovi, circa 8%; Rinforzo 40 round nuovi, circa 8%). Gli altri agenti non costano.
- Tempo: circa 2,5 ore. Rinforzo (un round alla volta, circa 3 minuti) è il collo di bottiglia; gli zero-token girano in parallelo.
- Incertezza: i tempi di Ricerca e MC sono le stime meno sicure.

## Dopo il lancio
- Leggere `g6b_report.md`, applicare la regola 5, scrivere l'esito in `docs/contratto.md` (sezione "Esiti dei tornei") e in README.
- Commit e push solo con conferma dell'utente.
