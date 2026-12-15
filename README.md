# Sito autore di Fabio Salvi

Sito statico generato da `build.py` (Python, nessuna dipendenza esterna).

- `python3 build.py` genera `dist/`, che Netlify pubblica (vedi `netlify.toml`).
- `python3 build.py --preview` genera `preview/` con link relativi, per l'anteprima.
- Testi e dati sono in `build.py`; stile in `src/style.css`; immagini e font in `src/`.
- Gli ultimi articoli di Neolingua arrivano dal feed RSS a ogni build. La GitHub Action
  `aggiorna-articoli` controlla il feed ogni mattina e, se ci sono pezzi nuovi,
  aggiorna `data/posts.json`: il commit fa ripartire la pubblicazione su Netlify.
