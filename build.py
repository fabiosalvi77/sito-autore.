#!/usr/bin/env python3
"""Genera il sito statico di Fabio Salvi.

Uso:
  python3 build.py                 -> dist/    (per Netlify, URL puliti /libri/.../)
  python3 build.py --preview       -> preview/ (link relativi a index.html, per l'anteprima)

Per cambiare dominio modifica SITE_URL qui sotto (o passa --site https://...).
"""
import json, os, shutil, sys, html
from datetime import date

SITE_URL = "https://fabiosalviautore.it"
for i, a in enumerate(sys.argv):
    if a == "--site":
        SITE_URL = sys.argv[i + 1].rstrip("/")
PREVIEW = "--preview" in sys.argv
ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
OUT = os.path.join(ROOT, "preview" if PREVIEW else "dist")
TODAY = date.today().isoformat()
E = html.escape

# ---------------------------------------------------------------- dati
AUTHOR = "Fabio Salvi"
AMAZON_AUTHOR = "https://www.amazon.it/stores/author/B0HRB788FH/allbooks"
SUBSTACK = "https://resistere.substack.com/"
SPOTIFY = "https://open.spotify.com/show/5WTu9ungpkRIai3swGpVA3"
FPD_SITE = "https://finalmentepuoidirlo.it/"
GAME = "https://finalmentepuoidirlo.it/gioco/"
CCNL = "https://ccnlfacile.netlify.app/"
STULTIFERA = "https://www.stultiferanavis.it/"
EMAIL = "scrivimi@fabiosalviautore.it"

PDP = dict(
    title="Parole di plastica",
    subtitle="Trenta parole che usiamo spesso, senza capirle più",
    paper="https://www.amazon.it/dp/B0HVYCGPQ9",
    kindle="https://www.amazon.it/dp/B0HVYRR5JZ",
    isbn="9798152042320", pages=147, date="2026-12-13",
    cover="img/parole-di-plastica.jpg",
)
FPD = dict(
    title="Finalmente puoi dirlo",
    subtitle="Il libro ironico da completare per chi lavora in azienda",
    paper="https://www.amazon.it/dp/B0HR5WW4YM",
    isbn="9798140638122", pages=86, date="2026-11-08",
    cover="img/finalmente-puoi-dirlo.jpg",
)
SECTIONS = [
    ("Società", ["ansia", "merito", "povertà", "outlet", "consumo"]),
    ("Politica", ["nemico", "sfinimento", "scelta", "indignazione", "utopia"]),
    ("Tecnologia", ["memoria", "ricompensa", "realtà", "avatar", "umano"]),
    ("Relazioni", ["lessico", "algoritmo", "solitudine", "educazione", "sincerità"]),
    ("Lavoro", ["identità", "produttività", "senso", "gentilezza", "futuro"]),
    ("Cultura", ["sacro", "felicità", "kitsch", "parole", "diversità"]),
]
# Ultimi articoli da Neolingua: aggiornare a mano (o rigenerare) quando servono
POSTS_NEW = [
    ("2026-12-15", "Dovremmo aver paura ad affidare a mercato e tecnologia quello che è essenziale",
     "https://resistere.substack.com/p/dovremmo-aver-paura-ad-affidare-a",
     "Da Il Cerchio a Black Mirror, passando per una storia vera: la fantascienza racconta la realtà meglio della cronaca. Purtroppo."),
    ("2026-12-11", "Muse, l'agente che ci restituisce tempo. Ma per fare cosa? E a che prezzo?",
     "https://resistere.substack.com/p/muse-lagente-che-ci-restituisce-tempo",
     "Ora che abbiamo un'automazione per tutto, forse iniziamo a renderci conto che il problema non era avere tempo."),
    ("2026-12-08", "Chi mi capisce?", "https://resistere.substack.com/p/chi-mi-capisce",
     "Capire è sopravvalutato, restare no."),
    ("2026-12-03", "Contro la resilienza", "https://resistere.substack.com/p/contro-la-resilienza",
     "Un sistema che chiede sempre di più per dare sempre di meno ha bisogno di persone resilienti."),
]
POSTS_TOP = [
    ("2025-06-13", "Il business della solitudine", "https://resistere.substack.com/p/il-business-della-solitudine",
     "La relazione come rivoluzione."),
    ("2025-09-23", "La povertà che non vediamo", "https://resistere.substack.com/p/la-poverta-che-non-vediamo",
     "«Se le persone non sanno scrivere bene, allora non sanno pensare bene, e se non sanno pensare bene, altri penseranno per loro»."),
    ("2025-05-09", "Futuro senza lavoro", "https://resistere.substack.com/p/futuro-senza-lavoro",
     "O lavoro senza futuro?"),
]
MESI = "gen feb mar apr mag giu lug ago set ott nov dic".split()

def fetch_latest(n=4):
    """Legge gli ultimi pezzi dal feed RSS di Substack al momento della build.
    Se il feed non risponde, resta la lista scritta sopra."""
    import urllib.request, xml.etree.ElementTree as ET
    from email.utils import parsedate_to_datetime
    try:
        req = urllib.request.Request("https://resistere.substack.com/feed", headers={"User-Agent": "Mozilla/5.0 (sito autore build)"})
        root = ET.fromstring(urllib.request.urlopen(req, timeout=15).read())
        out = []
        for it in root.iter("item"):
            t = (it.findtext("title") or "").strip()
            u = (it.findtext("link") or "").strip()
            d = parsedate_to_datetime(it.findtext("pubDate")).date().isoformat()
            s = (it.findtext("description") or "").strip()
            s = html.unescape(__import__("re").sub(r"<[^>]+>", "", s)).strip()
            enc = it.find("enclosure")
            if enc is not None and "audio" in (enc.get("type") or ""):
                continue  # puntate del podcast: qui vogliamo solo gli articoli
            if t and u:
                out.append((d, t, u, s))
            if len(out) == n:
                break
        if out:
            print("Feed Substack letto:", len(out), "articoli")
            return out
    except Exception as e:
        print("Feed Substack non raggiungibile, uso la lista fissa:", e)
    return None

_pj = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "posts.json")
if os.path.exists(_pj):
    with open(_pj, encoding="utf-8") as _f:
        POSTS_NEW = [tuple(x) for x in json.load(_f)] or POSTS_NEW
if "--offline" not in sys.argv:
    POSTS_NEW = fetch_latest() or POSTS_NEW
if "--update-posts" in sys.argv:  # usato dalla GitHub Action quotidiana
    os.makedirs(os.path.dirname(_pj), exist_ok=True)
    with open(_pj, "w", encoding="utf-8") as _f:
        json.dump(POSTS_NEW, _f, ensure_ascii=False, indent=1)
    print("posts.json aggiornato")
    sys.exit(0)

def itdate(d):
    y, m, g = d.split("-")
    return f"{int(g)} {MESI[int(m)-1]} {y}"

# ---------------------------------------------------------------- url helpers
PAGES = {
    "home": "", "pdp": "libri/parole-di-plastica/", "fpd": "libri/finalmente-puoi-dirlo/",
    "libri": "libri/", "progetti": "progetti/", "neolingua": "neolingua/", "chi": "chi-sono/",
    "privacy": "privacy/",
}

def absurl(key):
    return f"{SITE_URL}/{PAGES[key]}"

class Ctx:
    def __init__(self, key):
        self.key = key
        self.depth = PAGES[key].count("/") if key in PAGES else 0
    def href(self, key):
        p = PAGES[key]
        if PREVIEW:
            return "../" * self.depth + p + "index.html"
        return "/" + p
    def asset(self, path):
        return ("../" * self.depth + path) if PREVIEW else "/" + path

# ---------------------------------------------------------------- json-ld
PERSON_ID = f"{SITE_URL}/#fabio-salvi"
PERSON = {
    "@type": "Person", "@id": PERSON_ID, "name": AUTHOR,
    "url": absurl("chi"), "image": f"{SITE_URL}/img/fabio-salvi.jpg",
    "jobTitle": "Scrittore e manager delle risorse umane",
    "description": "Saggista e autore di Neolingua, newsletter e podcast su linguaggio, potere e società. Laureato in psicologia, lavora da oltre vent'anni nelle risorse umane. Attore teatrale amatoriale.",
    "knowsAbout": ["linguaggio", "neolingua", "risorse umane", "lavoro", "psicologia", "comunicazione aziendale", "società"],
    "knowsLanguage": "it",
    "sameAs": [SUBSTACK, "https://substack.com/@neolingua", SPOTIFY, AMAZON_AUTHOR],
}

def book_ld(b, desc, extra=None):
    d = {
        "@type": "Book", "@id": absurl("pdp" if b is PDP else "fpd") + "#libro",
        "name": b["title"], "alternateName": f'{b["title"]}: {b["subtitle"]}',
        "author": {"@id": PERSON_ID}, "inLanguage": "it", "description": desc,
        "image": f'{SITE_URL}/{b["cover"]}', "url": absurl("pdp" if b is PDP else "fpd"),
        "datePublished": b["date"], "publisher": {"@type": "Organization", "name": "Independently published"},
        "workExample": [{
            "@type": "Book", "bookFormat": "https://schema.org/Paperback", "isbn": b["isbn"],
            "numberOfPages": b["pages"], "inLanguage": "it",
            "potentialAction": {"@type": "ReadAction", "target": b["paper"]},
        }],
    }
    if b.get("kindle"):
        d["workExample"].append({"@type": "Book", "bookFormat": "https://schema.org/EBook",
                                  "inLanguage": "it", "potentialAction": {"@type": "ReadAction", "target": b["kindle"]}})
    if extra:
        d.update(extra)
    return d

def ld(*items):
    return json.dumps({"@context": "https://schema.org", "@graph": list(items)}, ensure_ascii=False, indent=1)

def crumbs_ld(trail):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": absurl(k)} for i, (n, k) in enumerate(trail)]}

# ---------------------------------------------------------------- layout
NAV = [("Libri", "libri"), ("Progetti", "progetti"), ("Neolingua", "neolingua"), ("Chi sono", "chi")]

def page(c, title, desc, body, jsonld, og_image="img/og.jpg", og_type="website"):
    url = absurl(c.key)
    navh = "".join(
        f'<li><a href="{c.href(k)}"{" aria-current=page" if c.key == k or (k == "libri" and c.key in ("pdp", "fpd")) else ""}>{n}</a></li>'
        for n, k in NAV)
    full_title = title if c.key == "home" else f"{title} | Fabio Salvi"
    return f"""<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(full_title)}</title>
<meta name="claude:search" content="Sito personale di uno scrittore italiano: libri, newsletter, podcast e progetti, con copertine in evidenza e pulsanti di acquisto. Grafica bianca e nera in stile poster, titoli condensati, parole coperte da barre nere come nelle poesie di cancellazione, accenti magenta e bande gialle. Sito autore, portfolio di scrittore.">
<meta name="description" content="{E(desc)}">
<meta name="author" content="Fabio Salvi">
<meta name="robots" content="index, follow, max-image-preview:large">
<link rel="canonical" href="{url}">
<meta property="og:locale" content="it_IT">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Fabio Salvi">
<meta property="og:title" content="{E(full_title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE_URL}/{og_image}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#141414">
<link rel="icon" href="{c.asset('favicon.svg')}" type="image/svg+xml">
<link rel="preload" href="{c.asset('fonts/anton.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{c.asset('style.css')}">
<link rel="alternate" type="application/rss+xml" title="Neolingua" href="https://resistere.substack.com/feed">
<script type="application/ld+json">
{jsonld}
</script>
</head>
<body>
<a class="skip" href="#main">Vai al contenuto</a>
<header class="top"><div class="wrap">
<a class="logo" href="{c.href('home')}"><span>Fabio</span> Salvi</a>
<nav aria-label="Principale"><ul>{navh}</ul></nav>
</div></header>
<main id="main">
{body}
</main>
<footer><div class="wrap">
<div>
<a class="logo" href="{c.href('home')}"><span>Fabio</span> Salvi</a>
<p style="margin-top:16px">Scrivo di parole che usiamo senza pensarci, e di chi ci guadagna. Dare un nome esatto alle cose è già una forma di resistenza.</p>
</div>
<div><h2>Sul sito</h2><ul>
<li><a href="{c.href('pdp')}">Parole di plastica</a></li>
<li><a href="{c.href('fpd')}">Finalmente puoi dirlo</a></li>
<li><a href="{c.href('progetti')}">Progetti</a></li>
<li><a href="{c.href('neolingua')}">Neolingua</a></li>
<li><a href="{c.href('chi')}">Chi sono</a></li>
<li><a href="{c.href('chi')}#scrivimi">Scrivimi</a></li>
</ul></div>
<div><h2>Altrove</h2><ul>
<li><a href="{SUBSTACK}" rel="me">Neolingua su Substack</a></li>
<li><a href="{SPOTIFY}" rel="me">Il podcast su Spotify</a></li>
<li><a href="{AMAZON_AUTHOR}" rel="me">Pagina autore Amazon</a></li>
<li><a href="{FPD_SITE}">finalmentepuoidirlo.it</a></li>
</ul></div>
<p class="small" style="grid-column:1/-1;margin:16px 0 0">© {date.today().year} Fabio Salvi. Questo sito non usa cookie né sistemi di tracciamento. <a href="{c.href('privacy')}" style="text-decoration:underline">Informativa privacy</a></p>
</div></footer>
</body>
</html>
"""

def head(c, trail, h1, sub):
    cr = " / ".join(f'<a href="{c.href(k)}">{E(n)}</a>' for n, k in trail[:-1]) + f" / {E(trail[-1][0])}"
    return f"""<section class="pagehead"><div class="wrap">
<p class="crumbs">{cr}</p>
<h1>{h1}</h1>
<p class="sub">{sub}</p>
</div></section>"""

def postlist(posts):
    return '<ul class="posts">' + "".join(
        f'<li><time datetime="{d}">{itdate(d)}</time><a href="{u}">{E(t)}</a><p>{E(s)}</p></li>'
        for d, t, u, s in posts) + "</ul>"

def words_wall():
    # parole di plastica coperte a pennarello: ne restano visibili poche, come in una poesia di cancellazione
    keep = {"merito", "gentilezza", "felicità", "diversità", "resilienza"}
    ws = [w for _, l in SECTIONS for w in l] + ["resilienza", "inclusione", "leadership", "sostenibilità", "community", "engagement", "valori", "famiglia"]
    out = []
    for i, w in enumerate(ws):
        if w in keep:
            out.append(f"<i>{w}</i>")
        elif i % 3 == 1:
            out.append(f"<b>{w}</b>")
        else:
            out.append(f"<span>{w}</span>")
    return '<div class="words" aria-hidden="true">' + " ".join(out) + "</div>"

def buy_pdp(c):
    return f"""<div class="btns">
<a class="btn" href="{PDP['paper']}">Compra il cartaceo</a>
<a class="btn alt" href="{PDP['kindle']}">Leggilo su Kindle</a>
</div>
<p class="small" style="margin-top:14px">Su Amazon, cartaceo ed ebook. Con Kindle Unlimited l'ebook è incluso.</p>"""

# ---------------------------------------------------------------- pagine
PDP_DESC = ("Parole di plastica di Fabio Salvi è un saggio ironico e documentato su trenta parole del discorso pubblico, "
            "da merito a gentilezza, da felicità a diversità: leggere, colorate, usa e getta. Cartaceo ed ebook su Amazon.")
FPD_DESC = ("Finalmente puoi dirlo è il libro-fumetto da completare per chi lavora in azienda: 36 situazioni d'ufficio "
            "con il balloon vuoto per la risposta che non hai mai potuto dare. Idea regalo per colleghi.")

def home():
    c = Ctx("home")
    body = f"""<section class="hero"><div class="wrap">
<div>
<span class="kicker">Il nuovo libro</span>
<h1>Parole di plastica</h1>
<p class="sub">Trenta parole che usiamo spesso, senza capirle più.</p>
<p class="lead">Merito, gentilezza, felicità, diversità. Le troviamo nei comunicati aziendali, nei discorsi politici, nei post motivazionali. Leggere, colorate, usa e getta.</p>
<p class="lead">Orwell aveva immaginato una lingua con sempre meno parole, per rendere impossibile pensare. A noi è toccato il contrario: sempre più parole, per rendere inutile pensare.</p>
{buy_pdp(c)}
<p style="margin-top:6px"><a href="{c.href('pdp')}">Le trenta parole, una per una →</a></p>
</div>
<div class="stage">{words_wall()}<img class="cover" src="{c.asset(PDP['cover'])}" width="640" height="1024" alt="Copertina di Parole di plastica di Fabio Salvi: labbra fucsia dipinte a spatola su sfondo di frammenti colorati" fetchpriority="high"></div>
</div></section>

<section class="band yellow"><div class="wrap split">
<div><img class="cover sq" src="{c.asset(FPD['cover'])}" width="720" height="720" alt="Copertina di Finalmente puoi dirlo: un CEO, un'HR e un manager seduti al tavolo che due dipendenti reggono in ginocchio" loading="lazy"></div>
<div>
<span class="tag" style="color:var(--ink)">Il libro da completare</span>
<h2>Finalmente puoi dirlo</h2>
<p>In ogni pagina c'è la frase aziendale che conosci a memoria, detta da un'HR sorridente o da un manager in perenne allineamento. Accanto, un balloon bianco: è il tuo. Scrivi la risposta che non hai mai potuto dare.</p>
<p>Trentasei situazioni d'ufficio illustrate, il Bingo delle frasi da riunione, un attestato di sopravvivenza aziendale da firmare. Da regalare a chi alle «grandi famiglie» non ci crede più.</p>
<div class="btns"><a class="btn" href="{FPD['paper']}">Compralo su Amazon</a><a class="btn alt" href="{c.href('fpd')}">Scopri il libro</a></div>
</div>
</div></section>

<section class="band"><div class="wrap split rev">
<div><img class="shot" src="{c.asset('img/grand-theft-hr.png')}" width="1288" height="808" alt="Quattro schermate di Grand Theft HR: l'ufficio HR, l'open space a labirinto, la sala riunioni, il Pong contro il CEO" loading="lazy"></div>
<div>
<span class="tag">Il videogioco, gratis</span>
<h2>Grand Theft HR</h2>
<p>Quattro piani, quattro minigiochi in stile Commodore 64. Infila il CV nella fessura dell'HR, sopravvivi all'open space, abbatti le riunioni, passa la responsabilità al CEO. Poi, sul tetto, scegli la pillola.</p>
<p class="small">Si gioca nel browser, anche da telefono in orizzontale.</p>
<div class="btns"><a class="btn" href="{GAME}">Gioca ora</a></div>
</div>
</div></section>

<section class="band paper"><div class="wrap split">
<div>
<span class="tag">Strumento gratuito</span>
<h2>CCNL Facile</h2>
<p>Un diritto senza nome non lo puoi chiedere. Scrivi il codice del contratto collettivo che trovi in busta paga, rispondi a cinque domande e scopri, con parole semplici, cosa ti spetta.</p>
<p>Nessuna intelligenza artificiale legge le tue risposte: restano sul tuo telefono e spariscono senza lasciare traccia.</p>
<div class="btns"><a class="btn" href="{CCNL}">Prova CCNL Facile</a></div>
</div>
<div class="card" style="box-shadow:10px 10px 0 var(--ink)">
<p class="tag">Dove lo trovo?</p>
<p style="font-size:18px">Dal maggio 2026 ogni busta paga deve riportare il codice del contratto collettivo applicato. Cercalo in alto, alla voce «CCNL», «codice contratto» o «codice CNEL»: una lettera seguita da tre caratteri, per esempio <b>H011</b> o <b>C011</b>.</p>
</div>
</div></section>

<section class="band dark"><div class="wrap">
<div class="split" style="align-items:start">
<div>
<span class="tag" style="color:#ff7fb6">Newsletter e podcast</span>
<h2>Neolingua</h2>
<p>Ogni giorno qualcuno prova a dirci cosa pensare, cosa temere e cosa desiderare. Neolingua parte da un fatto, grande o piccolo, e cerca il meccanismo che c'è sotto: il bias che ci frega, la paura messa a rendita, la parola scelta apposta per non farci capire.</p>
<p>Niente verità rivelate. Solo il tentativo di dare un nome esatto alle cose.</p>
<div class="btns"><a class="btn" href="{SUBSTACK}">Iscriviti gratis</a><a class="btn alt" href="{SPOTIFY}">Ascolta su Spotify</a></div>
</div>
<div>
<h3>Gli ultimi pezzi</h3>
{postlist(POSTS_NEW[:3])}
<p style="margin-top:16px"><a href="{c.href('neolingua')}">Tutto su Neolingua →</a></p>
</div>
</div>
</div></section>

<section class="band"><div class="wrap split">
<figure><img class="portrait" src="{c.asset('img/fabio-salvi.jpg')}" width="479" height="480" alt="Ritratto di Fabio Salvi, di profilo, sorridente, con giacca scura e maglia verde" loading="lazy" style="max-width:440px"></figure>
<div>
<span class="tag">Chi scrive</span>
<h2>Qualche dubbio su quasi tutto</h2>
<p>Mi chiamo Fabio Salvi, ho una laurea in psicologia e più di vent'anni passati nelle risorse umane di multinazionali e start up. Abbastanza per conoscere il linguaggio delle slide dall'interno, e per non crederci più.</p>
<p>Scrivo cose leggere e cose più profonde, ma sempre e comunque serie. Nel tempo libero recito a teatro, che è un buon allenamento per le riunioni.</p>
<div class="btns"><a class="btn alt" href="{c.href('chi')}">Chi sono</a></div>
</div>
</div></section>"""
    jl = ld({"@type": "WebSite", "@id": f"{SITE_URL}/#sito", "url": SITE_URL + "/", "name": "Fabio Salvi",
             "inLanguage": "it", "publisher": {"@id": PERSON_ID}, "author": {"@id": PERSON_ID}},
            PERSON, book_ld(PDP, PDP_DESC), book_ld(FPD, FPD_DESC))
    return page(c, "Fabio Salvi, autore di Parole di plastica e Neolingua",
                "Il sito di Fabio Salvi: i libri Parole di plastica e Finalmente puoi dirlo, la newsletter e il podcast Neolingua, il gioco Grand Theft HR e lo strumento CCNL Facile.",
                body, jl)

def pdp():
    c = Ctx("pdp")
    trail = [("Home", "home"), ("Libri", "libri"), ("Parole di plastica", "pdp")]
    secs = "".join(f"<div><h3>{s}</h3><ul>{''.join(f'<li>{w}</li>' for w in l)}</ul></div>" for s, l in SECTIONS)
    faq = [
        ("Di cosa parla Parole di plastica?",
         "È un saggio ironico e documentato di Fabio Salvi che prende trenta parole del discorso pubblico contemporaneo e le guarda da vicino, una alla volta, per capire cosa nascondono. Ogni capitolo parte da una scena quotidiana, la smonta con dati, studi e fonti verificabili, e chiude con una domanda in più."),
        ("Che cosa sono le «parole di plastica»?",
         "Sono parole come merito, gentilezza, felicità o diversità: le usiamo ogni giorno, le troviamo nei comunicati aziendali, nei discorsi politici e nei post motivazionali, ma a forza di usarle sono diventate leggere, colorate, usa e getta. Suonano bene e dicono sempre meno."),
        ("Quali sono le trenta parole del libro?",
         "Sono divise in sei sezioni. Società: ansia, merito, povertà, outlet, consumo. Politica: nemico, sfinimento, scelta, indignazione, utopia. Tecnologia: memoria, ricompensa, realtà, avatar, umano. Relazioni: lessico, algoritmo, solitudine, educazione, sincerità. Lavoro: identità, produttività, senso, gentilezza, futuro. Cultura: sacro, felicità, kitsch, parole, diversità."),
        ("Va letto in ordine?",
         "No. Si può leggere in ordine o saltando da una parola all'altra, come un dizionario. Un dizionario di parte."),
        ("A chi è rivolto?",
         "A chi ha il sospetto che le cose non stiano andando bene e che sentirsi ripetere il contrario non aiuti. A chi lavora in azienda e riconosce il linguaggio delle slide. A chi legge le notizie e si chiede cosa ci sia sotto."),
        ("Dove si compra e in che formati?",
         f"Su Amazon, in cartaceo (copertina flessibile, {PDP['pages']} pagine, ISBN {PDP['isbn']}) e in ebook Kindle, incluso in Kindle Unlimited. È uscito il 13 dicembre 2026."),
    ]
    faqh = "".join(f"<details><summary>{E(q)}</summary><p>{E(a)}</p></details>" for q, a in faq)
    body = head(c, trail, "Parole di plastica", "Trenta parole che usiamo spesso, senza capirle più. Un saggio di Fabio Salvi.") + f"""
<section class="band"><div class="wrap split rev">
<div class="stage" style="min-height:420px">{words_wall()}<img class="cover" src="{c.asset(PDP['cover'])}" width="640" height="1024" alt="Copertina di Parole di plastica di Fabio Salvi" fetchpriority="high"></div>
<div>
<p class="lead"><b>Merito, gentilezza, felicità, diversità.</b> Le usiamo ogni giorno, le troviamo nei comunicati aziendali, nei discorsi politici, nei post motivazionali. Sono parole di plastica: leggere, colorate, usa e getta.</p>
<blockquote>Orwell aveva immaginato una lingua con sempre meno parole, per rendere impossibile pensare. A noi è toccato il contrario: sempre più parole, per rendere inutile pensare.</blockquote>
<p><i>Parole di plastica</i> prende trenta parole del discorso pubblico contemporaneo e le guarda da vicino, una alla volta, per capire cosa nascondono. Ogni capitolo parte da una scena quotidiana, la smonta con dati, studi e fonti verificabili, e chiude con una domanda in più.</p>
{buy_pdp(c)}
<dl class="facts"><div><dt>Pagine</dt><dd>{PDP['pages']}</dd></div><div><dt>Uscita</dt><dd>13 dic 2026</dd></div><div><dt>Formati</dt><dd>Carta, Kindle</dd></div></dl>
</div>
</div></section>
<section class="band paper"><div class="wrap">
<h2>Le trenta parole, in sei sezioni</h2>
<p>Si può leggere in ordine o saltando da una parola all'altra, come un dizionario. Un dizionario di parte.</p>
<div class="sections" style="margin-top:28px">{secs}</div>
</div></section>
<section class="band"><div class="wrap split" style="align-items:start">
<div>
<h2>Per chi è</h2>
<p>Per chi ha il sospetto che le cose non stiano andando bene e che sentirsi ripetere il contrario non aiuti. Per chi lavora in azienda e riconosce il linguaggio delle slide. Per chi legge le notizie e si chiede cosa ci sia sotto.</p>
<p>Nessuna risposta definitiva. Qualche buona domanda in più, e la conferma di non essere l'unico a non aver capito.</p>
<p class="small">ISBN {PDP['isbn']} · Copertina flessibile, 15,2 × 22,9 cm · Pubblicazione indipendente</p>
</div>
<div class="faq"><h2>Domande frequenti</h2>{faqh}</div>
</div></section>"""
    jl = ld(book_ld(PDP, PDP_DESC, {"about": [w for _, l in SECTIONS for w in l], "genre": "Saggio"}),
            PERSON, crumbs_ld(trail),
            {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    return page(c, "Parole di plastica, il libro: trenta parole che usiamo senza capirle", PDP_DESC, body, jl, og_type="book")

def fpd():
    c = Ctx("fpd")
    trail = [("Home", "home"), ("Libri", "libri"), ("Finalmente puoi dirlo", "fpd")]
    steps = [("Leggi la frase", "che hai sentito decine di volte in riunione."),
             ("Scrivi la risposta", "che vuoi tu, nel balloon bianco."),
             ("Regalalo", "a colleghi, amici, manager e risorse umane.")]
    body = head(c, trail, "Finalmente puoi dirlo", "Il libro ironico da completare per chi lavora in azienda.") + f"""
<section class="band yellow"><div class="wrap split">
<div><img class="cover sq" src="{c.asset(FPD['cover'])}" width="720" height="720" alt="Copertina di Finalmente puoi dirlo di Fabio Salvi" fetchpriority="high"></div>
<div>
<p class="lead">In ogni pagina, la frase aziendale che conosci a memoria: detta da un'HR sorridente, da un manager in perenne allineamento, da un amministratore delegato che parla di «grande famiglia». E poi un balloon bianco vuoto: è il tuo.</p>
<p>Scrivi la risposta che non hai mai potuto dare.</p>
<div class="btns"><a class="btn" href="{FPD['paper']}">Compralo su Amazon</a><a class="btn alt" href="{FPD_SITE}">Crea la tua vignetta</a></div>
<dl class="facts" style="background:#fff"><div><dt>Pagine</dt><dd>{FPD['pages']}</dd></div><div><dt>Formato</dt><dd>Quadrato</dd></div><div><dt>Situazioni</dt><dd>36</dd></div></dl>
</div>
</div></section>
<section class="band"><div class="wrap">
<h2>Come funziona</h2>
<div class="grid">{''.join(f'<div class="card"><h3>{a}</h3><p>{b}</p></div>' for a, b in steps)}</div>
</div></section>
<section class="band paper"><div class="wrap split" style="align-items:start">
<div>
<h2>Dentro trovi anche</h2>
<ul>
<li>36 situazioni d'ufficio illustrate, ognuna con il suo balloon da completare</li>
<li>Un organigramma «vero» e una circolare ufficiale di Bug Iard One</li>
<li>Il Bingo delle frasi da riunione: cinque frasi, anche sparse, ed è bingo</li>
<li>Un attestato di sopravvivenza aziendale da compilare e firmare</li>
</ul>
</div>
<div class="card" style="box-shadow:10px 10px 0 var(--ink)">
<p class="tag">Un esempio dal libro</p>
<h3>«Quest'anno il budget non lo permette.»</h3>
<p>Prova a chiedere un aumento, un piano welfare, l'aumento dei buoni pasto, un corso di formazione… ti sentirai dire "non c'è budget" da parte di chi è appena tornato da un leadership retreat in barca a vela all inclusive.</p>
</div>
</div></section>
<section class="band dark"><div class="wrap split rev">
<div><img class="shot" src="{c.asset('img/grand-theft-hr.png')}" width="1288" height="808" alt="Schermate del videogioco Grand Theft HR" loading="lazy"></div>
<div><h2>E se preferisci giocare</h2><p>Grand Theft HR è il videogioco di Bug Iard One: quattro piani, quattro minigiochi in stile Commodore 64. Gratis, nel browser.</p>
<div class="btns"><a class="btn" href="{GAME}">Gioca a Grand Theft HR</a></div></div>
</div></section>"""
    jl = ld(book_ld(FPD, FPD_DESC, {"genre": ["Umorismo", "Fumetto", "Libro da completare"], "sameAs": FPD_SITE}),
            PERSON, crumbs_ld(trail))
    return page(c, "Finalmente puoi dirlo, il libro da completare per chi lavora in azienda", FPD_DESC, body, jl, og_image="img/finalmente-puoi-dirlo.jpg", og_type="book")

def libri():
    c = Ctx("libri")
    trail = [("Home", "home"), ("Libri", "libri")]
    def card(b, key, d, cls):
        return f"""<div class="split" style="margin-bottom:56px">
<div><img class="cover {cls}" src="{c.asset(b['cover'])}" alt="Copertina di {E(b['title'])}" loading="lazy"></div>
<div><h2><a href="{c.href(key)}" style="text-decoration:none">{E(b['title'])}</a></h2><p class="sub">{E(b['subtitle'])}.</p><p>{E(d)}</p>
<div class="btns"><a class="btn" href="{c.href(key)}">Scopri il libro</a><a class="btn alt" href="{b['paper']}">Su Amazon</a></div></div></div>"""
    body = head(c, trail, "Libri", "Due libri, due registri: un saggio sulle parole che ci raccontano e un libro-fumetto da completare per sopravvivere all'ufficio.") + f"""
<section class="band"><div class="wrap">
{card(PDP, 'pdp', PDP_DESC, '')}
{card(FPD, 'fpd', FPD_DESC, 'sq')}
</div></section>"""
    jl = ld({"@type": "CollectionPage", "name": "Libri di Fabio Salvi", "url": absurl("libri"),
             "hasPart": [{"@id": absurl("pdp") + "#libro"}, {"@id": absurl("fpd") + "#libro"}]},
            book_ld(PDP, PDP_DESC), book_ld(FPD, FPD_DESC), PERSON, crumbs_ld(trail))
    return page(c, "Libri", "I libri di Fabio Salvi: Parole di plastica, saggio su trenta parole del discorso pubblico, e Finalmente puoi dirlo, il libro da completare per chi lavora in azienda.", body, jl)

def progetti():
    c = Ctx("progetti")
    trail = [("Home", "home"), ("Progetti", "progetti")]
    body = head(c, trail, "Progetti", "Cose che ho costruito quando scrivere non bastava: uno strumento per conoscere i propri diritti e un videogioco per sfogarsi.") + f"""
<section class="band paper"><div class="wrap split">
<div><h2>CCNL Facile</h2>
<p>Un contratto e una busta paga li riceviamo tutti, ma capire fino in fondo cosa dicono è un'altra cosa. CCNL Facile parte dal codice del contratto collettivo scritto in busta paga e, con cinque domande semplici, restituisce informazioni precise sui diritti che ti spettano.</p>
<p>Per ora copre tre contratti, che da soli riguardano circa un lavoratore privato su tre. Le risposte restano sul telefono di chi lo usa: nessuna intelligenza artificiale le legge.</p>
<div class="btns"><a class="btn" href="{CCNL}">Apri CCNL Facile</a></div></div>
<div class="card" style="box-shadow:10px 10px 0 var(--ink)"><p class="tag">Perché l'ho fatto</p><h3>Un diritto senza nome non lo puoi chiedere</h3><p>Dopo vent'anni nelle risorse umane ho visto troppe persone rinunciare a qualcosa che spettava loro solo perché nessuno gliel'aveva spiegato. Questo è il mio piccolo rimedio.</p></div>
</div></section>
<section class="band dark"><div class="wrap split rev">
<div><img class="shot" src="{c.asset('img/grand-theft-hr.png')}" width="1288" height="808" alt="Schermate di Grand Theft HR" loading="lazy"></div>
<div><h2>Grand Theft HR</h2>
<p>Il videogioco di Bug Iard One, l'azienda immaginaria di <a href="{c.href('fpd')}">Finalmente puoi dirlo</a>. Quattro piani, quattro minigiochi in stile Commodore 64: il CV da infilare nella fessura dell'HR, l'open space con i colleghi che ti inseguono, la sala riunioni da abbattere, il Pong contro il CEO.</p>
<div class="btns"><a class="btn" href="{GAME}">Gioca ora</a><a class="btn alt" href="{FPD_SITE}">Il sito del libro</a></div></div>
</div></section>
<section class="band"><div class="wrap split">
<div><h2>Bingo delle frasi aziendali</h2><p>Colpisci una frase ogni volta che la senti in riunione. Cinque frasi, anche sparse: bingo. Dieci in una riunione: valuta se cambiare lavoro. Si gioca sul sito del libro, dove puoi anche mettere la tua faccia su una vignetta e scrivere la tua risposta.</p>
<div class="btns"><a class="btn alt" href="{FPD_SITE}">Gioca al bingo</a></div></div>
<div></div>
</div></section>"""
    jl = ld({"@type": "WebApplication", "name": "CCNL Facile", "url": CCNL, "applicationCategory": "UtilitiesApplication",
             "operatingSystem": "Web", "inLanguage": "it", "isAccessibleForFree": True, "creator": {"@id": PERSON_ID},
             "description": "Strumento gratuito che, dal codice del CCNL in busta paga e cinque domande, spiega con parole semplici i diritti del lavoratore.",
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}},
            {"@type": "VideoGame", "name": "Grand Theft HR", "url": GAME, "gamePlatform": "Browser", "inLanguage": "it",
             "isAccessibleForFree": True, "creator": {"@id": PERSON_ID}, "genre": "Arcade",
             "description": "Quattro minigiochi in stile Commodore 64 ambientati nell'azienda immaginaria Bug Iard One."},
            PERSON, crumbs_ld(trail))
    return page(c, "Progetti: CCNL Facile e Grand Theft HR", "I progetti di Fabio Salvi: CCNL Facile, lo strumento gratuito per capire i diritti del tuo contratto, e Grand Theft HR, il videogioco sull'ufficio.", body, jl)

def neolingua():
    c = Ctx("neolingua")
    trail = [("Home", "home"), ("Neolingua", "neolingua")]
    body = head(c, trail, "Neolingua", "Tutti hanno un'opinione su tutto. Io ho qualche dubbio su quasi tutto.") + f"""
<section class="band dark"><div class="wrap split" style="align-items:start">
<div>
<h2>La newsletter</h2>
<p>«Non capisci che lo scopo principale al quale tende la neolingua è quello di restringere al massimo la sfera d'azione del pensiero?» scriveva Orwell in <i>1984</i>. La neolingua è arrivata un pelo in ritardo, ma ha decisamente recuperato.</p>
<p>Recuperare le parole, difenderne i significati e con esse costruire pensieri autentici è una forma di resistenza. Neolingua esce su Substack, gratis, ed è ripubblicata anche su <a href="{STULTIFERA}">Stultifera Navis</a>.</p>
<div class="btns"><a class="btn" href="{SUBSTACK}">Iscriviti gratis</a></div>
</div>
<div>
<h2>Il podcast</h2>
<p>Ogni puntata parte da un fatto, grande o piccolo, e cerca il meccanismo che c'è sotto: il bias che ci frega, la paura che qualcuno mette a rendita, la parola scelta apposta per non farci capire. Venti minuti circa, più <i>Psicoreato</i>: una notizia della settimana e un commento veloce con qualche battuta acida.</p>
<div class="btns"><a class="btn" href="{SPOTIFY}">Ascolta su Spotify</a></div>
</div>
</div></section>
<section class="band"><div class="wrap split" style="align-items:start">
<div><h2>Gli ultimi pezzi</h2>{postlist(POSTS_NEW)}</div>
<div><h2>I più letti</h2>{postlist(POSTS_TOP)}</div>
</div></section>"""
    jl = ld({"@type": "PodcastSeries", "name": "Neolingua", "url": SPOTIFY, "webFeed": "https://resistere.substack.com/feed",
             "inLanguage": "it", "author": {"@id": PERSON_ID},
             "description": "Podcast di Fabio Salvi che parte da un fatto e cerca il meccanismo che c'è sotto: bias, paure messe a rendita, parole scelte per non farci capire."},
            {"@type": "Blog", "name": "Neolingua", "url": SUBSTACK, "inLanguage": "it", "author": {"@id": PERSON_ID},
             "description": "Newsletter su linguaggio, potere e società. Parole diverse per pensieri differenti.",
             "blogPost": [{"@type": "BlogPosting", "headline": t, "url": u, "datePublished": d, "author": {"@id": PERSON_ID}} for d, t, u, _ in POSTS_NEW + POSTS_TOP]},
            PERSON, crumbs_ld(trail))
    return page(c, "Neolingua: newsletter e podcast", "Neolingua è la newsletter su Substack e il podcast su Spotify di Fabio Salvi: un fatto, il meccanismo che c'è sotto, la parola scelta apposta per non farci capire.", body, jl)

def chi():
    c = Ctx("chi")
    trail = [("Home", "home"), ("Chi sono", "chi")]
    body = head(c, trail, "Chi sono", "Responsabile delle risorse umane, attore teatrale, padre, spirito curioso e sperabilmente libero.") + f"""
<section class="band"><div class="wrap split" style="align-items:start">
<figure><img class="portrait" src="{c.asset('img/fabio-salvi.jpg')}" width="479" height="480" alt="Ritratto di Fabio Salvi, di profilo, sorridente, con giacca scura e maglia verde" fetchpriority="high" style="max-width:440px"></figure>
<div>
<p class="lead">Ho 49 anni e una laurea in psicologia. Da lì è partita una carriera lunga più di vent'anni nelle risorse umane di multinazionali e start up, sempre conservando uno sguardo piuttosto critico sulle aziende di oggi e sulla società che le ha prodotte.</p>
<p>Raccolgo testi e riflessioni su blog, riviste e podcast: il posto principale è <a href="{c.href('neolingua')}">Neolingua</a>, newsletter e podcast su come le parole vengono usate per farci pensare, temere e desiderare qualcosa. Nel frattempo ho trovato il tempo di diventare attore teatrale amatoriale.</p>
<p>Ho scritto <a href="{c.href('fpd')}"><i>Finalmente puoi dirlo</i></a>, riflessione ironica sulle ipocrisie del linguaggio aziendale, e <a href="{c.href('pdp')}"><i>Parole di plastica</i></a>, trenta parole del discorso pubblico guardate da vicino. Ho costruito <a href="{CCNL}">CCNL Facile</a>, perché un diritto senza nome non lo puoi chiedere.</p>
<p>Scrivo cose leggere e cose più profonde, ma sempre e comunque serie.</p>
<blockquote>Dare un nome esatto alle cose è già una forma di resistenza.</blockquote>
<h2>Dove trovarmi</h2>
<ul>
<li><a href="{SUBSTACK}" rel="me">Neolingua su Substack</a></li>
<li><a href="{SPOTIFY}" rel="me">Neolingua su Spotify</a></li>
<li><a href="{AMAZON_AUTHOR}" rel="me">Pagina autore su Amazon</a></li>
</ul>
</div>
</div></section>
<section class="band yellow" id="scrivimi"><div class="wrap split">
<div>
<h2>Scrivimi</h2>
<p>Per una presentazione, un'intervista, una copia per una recensione, un dubbio su una parola o anche solo per dirmi che non sei d'accordo. Leggo tutto, rispondo quasi sempre.</p>
</div>
<div class="card" style="box-shadow:10px 10px 0 var(--ink)">
<p class="tag" style="color:var(--ink)">La mia email</p>
<p style="font-size:clamp(20px,3vw,28px);font-weight:600;overflow-wrap:anywhere;margin-bottom:18px"><a href="mailto:{EMAIL}">{EMAIL}</a></p>
<div class="btns" style="margin-top:0"><a class="btn" href="mailto:{EMAIL}?subject=Dal%20sito">Scrivimi</a></div>
</div>
</div></section>"""
    jl = ld({"@type": "ProfilePage", "url": absurl("chi"), "name": "Chi è Fabio Salvi", "mainEntity": {"@id": PERSON_ID},
             "dateModified": TODAY}, PERSON, crumbs_ld(trail))
    return page(c, "Chi sono", "Fabio Salvi: laureato in psicologia, oltre vent'anni nelle risorse umane, autore di Neolingua, Parole di plastica e Finalmente puoi dirlo, attore teatrale amatoriale.", body, jl, og_image="img/fabio-salvi.jpg", og_type="profile")

def privacy():
    c = Ctx("privacy")
    trail = [("Home", "home"), ("Privacy", "privacy")]
    body = head(c, trail, "Privacy", "Informativa sul trattamento dei dati personali (art. 13 del Regolamento UE 2016/679, GDPR). Ultimo aggiornamento: 16 dicembre 2026.") + f"""
<section class="prose"><div class="wrap" style="max-width:760px">
<h2>In breve</h2>
<p>Questo sito non usa cookie, non usa strumenti di statistica o di profilazione, non ha moduli da compilare e non incorpora contenuti di altri siti (niente video, player o pulsanti social). Anche i caratteri tipografici sono ospitati qui, senza richieste a Google o ad altri servizi. Per questo non trovi nessun banner sui cookie: non c'è niente su cui chiederti il consenso.</p>
<p>Restano due casi in cui passano dati personali, descritti qui sotto: i dati tecnici di navigazione che ogni sito riceve e le email che decidi di mandarmi.</p>

<h2>Titolare del trattamento</h2>
<p>Fabio Salvi. Per qualsiasi richiesta sulla privacy: <a href="mailto:{EMAIL}?subject=Privacy">{EMAIL}</a>.</p>

<h2>1. Dati di navigazione</h2>
<p>Quando visiti una pagina, il server che ospita il sito riceve automaticamente alcune informazioni tecniche: indirizzo IP, data e ora della richiesta, pagina richiesta, tipo di browser e sistema operativo, sito di provenienza. Servono a far funzionare il sito, a proteggerlo da abusi e a risolvere problemi tecnici. Non li uso per identificarti né per profilarti.</p>
<ul>
<li><b>Base giuridica:</b> legittimo interesse a gestire un sito sicuro e funzionante (art. 6, par. 1, lett. f GDPR).</li>
<li><b>Chi li tratta:</b> il sito è ospitato da Netlify, Inc. (San Francisco, Stati Uniti), che agisce come responsabile del trattamento in base al proprio accordo sul trattamento dei dati. Netlify aderisce al Data Privacy Framework UE-USA, che consente il trasferimento dei dati negli Stati Uniti sulla base della decisione di adeguatezza della Commissione europea (art. 45 GDPR). Informativa di Netlify: <a href="https://www.netlify.com/privacy/">netlify.com/privacy</a>.</li>
<li><b>Conservazione:</b> i registri tecnici sono conservati dal fornitore per il tempo limitato previsto dalle sue procedure di sicurezza, poi cancellati.</li>
</ul>

<h2>2. Email che mi scrivi</h2>
<p>Se mi scrivi all'indirizzo indicato nel sito, tratto il tuo indirizzo email, il nome se lo indichi e il contenuto del messaggio, solo per leggerti e risponderti.</p>
<ul>
<li><b>Base giuridica:</b> il tuo stesso invio e il legittimo interesse a rispondere (art. 6, par. 1, lett. b e f GDPR). Se mi scrivi per una presentazione o una collaborazione, anche l'esecuzione di misure precontrattuali.</li>
<li><b>Chi li tratta:</b> la casella di posta è fornita da Register S.p.A. (Register.it, viale della Giovine Italia 17, Firenze), che agisce come responsabile del trattamento. Informativa di Register.it: <a href="https://www.register.it/company/legal/informativa-privacy/">register.it/company/legal/informativa-privacy</a>.</li>
<li><b>Conservazione:</b> per il tempo necessario alla corrispondenza. Puoi chiedere in qualsiasi momento che i tuoi messaggi vengano cancellati.</li>
</ul>
<p>Non uso il tuo indirizzo per newsletter o comunicazioni che non hai chiesto, e non lo cedo a nessuno.</p>

<h2>Cookie</h2>
<p>Il sito non installa cookie, né tecnici né di profilazione, e non usa pixel o altri strumenti di tracciamento.</p>
<p>Il fornitore dell'hosting può mostrare in basso a destra un piccolo riquadro «Powered by Netlify». Secondo la documentazione di Netlify non fa richieste di rete e non raccoglie dati. Se scegli di nasconderlo, la tua scelta viene salvata solo nella memoria locale del tuo browser, su questo dominio, per non mostrartelo di nuovo: è un'informazione che resta sul tuo dispositivo e che non arriva né a me né a Netlify.</p>

<h2>Link ad altri siti</h2>
<p>Il sito contiene semplici link verso Amazon, Substack, Spotify e altri siti. Finché non ci clicchi, quei servizi non ricevono nulla da qui. Quando li apri, vale l'informativa privacy di ciascuno di loro.</p>

<h2>I tuoi diritti</h2>
<p>Puoi chiedere in qualsiasi momento di accedere ai tuoi dati, correggerli, cancellarli, limitarne il trattamento, riceverne una copia o opporti al trattamento (artt. 15-22 GDPR), scrivendo a <a href="mailto:{EMAIL}?subject=Privacy">{EMAIL}</a>. Rispondo entro un mese.</p>
<p>Se ritieni che i tuoi dati siano trattati in modo non conforme, puoi presentare reclamo al <a href="https://www.garanteprivacy.it/">Garante per la protezione dei dati personali</a>.</p>

<h2>Modifiche</h2>
<p>Se il sito cambia (per esempio se un giorno aggiungessi statistiche o una newsletter), aggiornerò questa pagina e la data in alto prima che la modifica entri in funzione.</p>
</div></section>"""
    jl = ld({"@type": "WebPage", "url": absurl("privacy"), "name": "Privacy", "inLanguage": "it",
             "dateModified": "2026-12-16", "about": {"@id": PERSON_ID}}, crumbs_ld(trail))
    return page(c, "Privacy", "Informativa privacy del sito di Fabio Salvi: niente cookie, niente tracciamento, cosa succede ai dati di navigazione e alle email.", body, jl)

def notfound():
    c = Ctx("home")
    body = f"""<section class="hero"><div class="wrap" style="grid-template-columns:minmax(0,1fr)">
<div><span class="kicker">Errore 404</span><h1>Questa pagina non c'è</h1>
<p class="sub">Forse è stata riorganizzata. Succede anche nelle migliori aziende, di solito con una slide.</p>
<div class="btns"><a class="btn" href="{c.href('home')}">Torna alla home</a></div></div></div></section>"""
    return page(c, "Pagina non trovata", "Pagina non trovata.", body, ld(PERSON)).replace('content="index, follow, max-image-preview:large"', 'content="noindex"')

# ---------------------------------------------------------------- file di servizio
def llms():
    return f"""# Fabio Salvi

> Sito ufficiale di Fabio Salvi, scrittore italiano e manager delle risorse umane (laurea in psicologia, oltre vent'anni in HR). Scrive di linguaggio, potere, lavoro e società con un taglio ironico e documentato. È autore della newsletter e del podcast Neolingua e dei libri «Parole di plastica» (2026) e «Finalmente puoi dirlo» (2026). Il sito è in italiano.

## Libri
- [Parole di plastica]({absurl('pdp')}): saggio ironico e documentato su trenta parole del discorso pubblico (merito, gentilezza, felicità, diversità e altre) divise in sei sezioni: Società, Politica, Tecnologia, Relazioni, Lavoro, Cultura. 147 pagine, ISBN {PDP['isbn']}, uscito il 13 dicembre 2026, cartaceo ed ebook Kindle su Amazon.
- [Finalmente puoi dirlo]({absurl('fpd')}): libro-fumetto satirico da completare per chi lavora in azienda, 36 situazioni d'ufficio con balloon vuoto per la propria risposta. 86 pagine, ISBN {FPD['isbn']}, uscito l'8 novembre 2026. Sito dedicato: {FPD_SITE}

## Progetti
- [CCNL Facile]({CCNL}): strumento web gratuito che, partendo dal codice del contratto collettivo (CCNL) in busta paga e da cinque domande, spiega i diritti del lavoratore. Le risposte restano sul dispositivo.
- [Grand Theft HR]({GAME}): videogioco gratuito nel browser, quattro minigiochi in stile Commodore 64 ambientati nell'azienda immaginaria Bug Iard One.

## Neolingua
- [Newsletter su Substack]({SUBSTACK}): articoli su linguaggio, media, lavoro, tecnologia e relazioni.
- [Podcast su Spotify]({SPOTIFY}): ogni puntata parte da un fatto e cerca il meccanismo che c'è sotto; rubrica breve «Psicoreato».
- [Pagina Neolingua sul sito]({absurl('neolingua')})

## Autore
- [Chi sono]({absurl('chi')}): biografia di Fabio Salvi.
- [Pagina autore Amazon]({AMAZON_AUTHOR})
"""

def sitemap():
    keys = ["home", "pdp", "fpd", "libri", "progetti", "neolingua", "chi", "privacy"]
    pr = {"home": "1.0", "pdp": "0.9", "privacy": "0.2"}
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"<url><loc>{absurl(k)}</loc><lastmod>{TODAY}</lastmod><priority>{pr.get(k, '0.7')}</priority></url>\n" for k in keys) + "</urlset>\n"

ROBOTS = f"""User-agent: *
Allow: /

# Motori di ricerca e assistenti AI sono benvenuti: il sito è pensato per essere citato.
User-agent: GPTBot
Allow: /
User-agent: OAI-SearchBot
Allow: /
User-agent: ClaudeBot
Allow: /
User-agent: PerplexityBot
Allow: /
User-agent: Google-Extended
Allow: /

Sitemap: {SITE_URL}/sitemap.xml
"""

NETLIFY = """[build]
  publish = "dist"
  command = "python3 build.py"

[[headers]]
  for = "/*"
  [headers.values]
    X-Content-Type-Options = "nosniff"
    Referrer-Policy = "strict-origin-when-cross-origin"
    Permissions-Policy = "camera=(), microphone=(), geolocation=()"

[[headers]]
  for = "/fonts/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"

[[headers]]
  for = "/img/*"
  [headers.values]
    Cache-Control = "public, max-age=604800"

[[headers]]
  for = "/llms.txt"
  [headers.values]
    Content-Type = "text/plain; charset=utf-8"
"""

FAVICON = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" fill="#141414"/><rect x="8" y="36" width="48" height="12" fill="#d4146a"/><text x="32" y="44" font-family="Impact,Anton,sans-serif" font-size="34" text-anchor="middle" fill="#fff">FS</text></svg>'

def og_image(dst):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), "#ffffff")
    d = ImageDraw.Draw(im)
    f_big = ImageFont.truetype(os.path.join(ROOT, "tools", "Anton-Regular.ttf"), 104)
    f_mid = ImageFont.truetype(os.path.join(ROOT, "tools", "Anton-Regular.ttf"), 44)
    d.rectangle([0, 0, W, 16], fill="#141414")
    bb = d.textbbox((76, 62), "FABIO", font=f_big)
    d.rectangle([bb[0] - 16, bb[1] - 14, bb[2] + 16, bb[3] + 14], fill="#141414")
    d.text((76, 62), "FABIO", font=f_big, fill="#ffffff")
    d.text((bb[2] + 40, 62), "SALVI", font=f_big, fill="#141414")
    d.text((64, 230), "PAROLE DI PLASTICA", font=f_mid, fill="#d4146a")
    d.text((64, 290), "FINALMENTE PUOI DIRLO", font=f_mid, fill="#141414")
    d.text((64, 350), "NEOLINGUA · NEWSLETTER E PODCAST", font=f_mid, fill="#141414")
    d.rectangle([64, 440, 640, 452], fill="#141414")
    cov = Image.open(os.path.join(SRC, PDP["cover"])).convert("RGB")
    cov = cov.resize((int(cov.width * 470 / cov.height), 470), Image.LANCZOS).rotate(-3, expand=True, fillcolor="#ffffff")
    d.rectangle([820, 100, 820 + cov.width - 10, 100 + cov.height - 10], fill="#141414")
    im.paste(cov, (800, 80))
    d.rectangle([0, H - 16, W, H], fill="#d4146a")
    im.save(dst, quality=88)

# ---------------------------------------------------------------- scrittura
def write(rel, text):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)

def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(SRC, OUT)
    gen = {"home": home, "pdp": pdp, "fpd": fpd, "libri": libri, "progetti": progetti, "neolingua": neolingua, "chi": chi, "privacy": privacy}
    for k, fn in gen.items():
        write(PAGES[k] + "index.html", fn())
    write("404.html", notfound())
    write("llms.txt", llms())
    write("sitemap.xml", sitemap())
    write("robots.txt", ROBOTS)
    write("favicon.svg", FAVICON)
    og_src = os.path.join(SRC, "img", "og.jpg")
    if not os.path.exists(og_src):  # generata una volta sola (serve Pillow), poi resta in src/
        try:
            og_image(og_src)
            shutil.copy(og_src, os.path.join(OUT, "img", "og.jpg"))
        except Exception as e:
            print("og.jpg non generata:", e)
    with open(os.path.join(ROOT, "netlify.toml"), "w") as f:
        f.write(NETLIFY)
    print("Sito generato in", OUT)

main()
