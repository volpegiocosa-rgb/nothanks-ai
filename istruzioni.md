# Obiettivo: far giocare agenti AI a un gioco da tavolo e verificarne fattibilità
- creare agenti AI che giochi a `No Thanks!`
- ogni agente è addestrato in modo diverso

## Modalità di gioco
- 4 giocatori
-- possibilità di gioco fra sole AI o 3 AI + human
- regolamento è in `mfg5715-rules-en.pdf`

## Implementazione
- Crea una webapp

### Modalità di addestramento
- 1 personalità agentica si basa solo sul regolamento
- 1 personalità agentica è addestrata attraverso rinforzo positivo
- usa sia Sonnet che Opus
- proponi tu altri metodi di addestramento conformi alla task

## Regole d'oro
- fai domande se: trova contraddizioni, trovi soluzioni rapide, serve contesto.
- usa `QuestionUserAnswer` per farmi domande
- non sprecare token
- indicami quando è utile fare `/compact` e scrivi il prompt
- proponi `superpowers` solo se utile e avvialo solo se io autorizzo
- usa `ponytails` per evitare sovra ingegnerizzazione
- se usi agenti valuta se la task può essere affidata a Haiku
