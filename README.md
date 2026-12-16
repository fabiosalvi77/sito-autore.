# Sito autore di Fabio Salvi

Sito statico generato da `build.py` (Python, nessuna dipendenza esterna).

- `python3 build.py` genera `dist/`, che Netlify pubblica (vedi `netlify.toml`).
- `python3 build.py --preview` genera `preview/` con link relativi, per l'anteprima.
- Testi e dati sono in `build.py`; stile in `src/style.css`; immagini e font in `src/`.
- Gli ultimi articoli di Neolingua arrivano dal feed RSS di Substack a ogni build su Netlify.
  La GitHub Action `aggiorna-articoli` fa ogni lunedì mattina un piccolo commit
  (`data/ultima-rigenerazione.txt`) che fa ripartire la build. Se il feed non risponde,
  la build usa `data/posts.json` o la lista scritta in `build.py`.
