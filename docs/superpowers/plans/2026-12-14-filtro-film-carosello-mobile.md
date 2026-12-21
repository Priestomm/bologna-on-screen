# Menù "Film" e carosello mobile — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Aggiungere al mini-sito un menù "// FILM" che filtra una sola card e, sotto i 768px, trasformare la griglia in un carosello orizzontale con card grandi e strappo della locandina attivo.

**Architecture:** Il markup per-giorno resta in `web/templates/_day_fragments.html` (macro Jinja usate sia dalla pagina sia dal partial `/partials/{date}`); filtri, carosello e strappo vivono nel CSS/JS inline di `web/templates/schedule.html`. Nessun cambiamento a `web/site.py`: i titoli del menù si ricavano da `films`, già nel contesto.

**Tech Stack:** FastAPI + Jinja2, CSS (`scroll-snap`), JavaScript vanilla ES5 inline (stesso stile del file: `var`, `function`), pytest + `fastapi.testclient`.

**Spec:** `docs/superpowers/specs/2026-12-14-filtro-film-carosello-mobile-design.md`

## Global Constraints

- Commenti in italiano, nello stile esistente; JS in ES5 come il resto di `schedule.html`.
- Nessuna dipendenza nuova, nessuna libreria di carosello.
- Desktop (≥ 769px) invariato salvo il nuovo menù.
- Soglia mobile: `@media (max-width: 768px)` (la stessa già usata).
- Niente scroll orizzontale a livello di `body`: scorre solo `#filmGrid`.
- Commit senza righe di attribuzione a Claude.
- Prima di ogni commit: `uv run pytest tests/ -q`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy .` verdi.

## Review Focus

1. Titoli con apostrofi/accenti/virgolette (es. `L'ultima ora`, `"Mon oncle"`): il valore `data-film` deve combaciare esattamente con `data-title` della card, altrimenti la card non compare. → test in Task 1.
2. Cambio giorno con un film selezionato: il menù va rigenerato e riportato su "Tutti i film", altrimenti il nuovo giorno appare vuoto. → verifica manuale in Task 1, step 6.
3. Scorrendo il carosello in orizzontale, un tocco su un orario deve aprire il link alla biglietteria e uno swipe non deve strappare la locandina (il click non parte se il dito si muove: verificarlo). → Task 3, step 4.
4. Card strappata su mobile: la trama deve scorrere in verticale senza far scorrere il carosello. → Task 3, step 4.
5. Filtro che lascia 0 card: niente carosello vuoto senza messaggio, compare l'empty state e il contatore è nascosto. → Task 2, step 5.

---

### Task 1: Menù "// FILM"

**Files:**
- Modify: `web/templates/_day_fragments.html` (nuova macro dopo `genre_items`)
- Modify: `web/templates/_day_fragment.html` (nuovo slot)
- Modify: `web/templates/schedule.html` (barra filtri ~riga 1147-1186, JS filtri ~1308-1350, `applyFilters()` ~1375, `loadDay()` ~1232-1262)
- Test: `tests/test_site_film_filter.py` (nuovo; riusa lo stile delle fixture `cache`/`client` di `tests/test_site_seo.py`)

**Interfaces:**
- Produces: macro `film_items(films)` in `_day_fragments.html`; ogni voce è `<button class="dropdown-item" data-film="{{ titolo|lower }}">`, prima voce `data-film="all"` con testo "Tutti i film"; titoli unici, ordinati case-insensitive. Elementi DOM `#filmWrapper`, `#filmToggle`, `#filmLabel` (testo iniziale `// FILM`), `#filmMenu`. Slot partial `data-slot="film-items"`.
- Consumes: `film.titolo` (già in `films`), `card.dataset.title` (`film.titolo|lower`, già presente).

- [ ] **Step 1: Scrivere i test**

In `tests/test_site_film_filter.py`, con un cache seminato per oggi con tre `Screening` (titoli `"Zelig"`, `"l'Avventura"`, `"Amarcord"`, cinema diversi):

```python
def test_menu_film_in_pagina(client, cache):
    html = client.get("/").text
    assert 'id="filmMenu"' in html
    assert 'data-film="all"' in html
    voci = re.findall(r'data-film="([^"]+)"', html)
    assert voci == ["all", "amarcord", "l&#39;avventura", "zelig"]


def test_data_film_combacia_con_data_title(client, cache):
    html = client.get("/").text
    titoli = set(re.findall(r'data-title="([^"]+)"', html))
    film = set(re.findall(r'data-film="([^"]+)"', html)) - {"all"}
    assert film == titoli


def test_partial_ha_slot_film(client, cache):
    html = client.get(f"/partials/{today().isoformat()}").text
    assert 'data-slot="film-items"' in html
    assert 'data-film="amarcord"' in html
```

(L'escape esatto dell'apostrofo va adattato a quello che Jinja produce per `data-title`: l'importante è che i due insiemi coincidano.)

- [ ] **Step 2: Lanciare i test e verificare che falliscano**

Run: `uv run pytest tests/test_site_film_filter.py -v`
Expected: FAIL (`filmMenu` assente).

- [ ] **Step 3: Implementare markup**

- Macro `film_items(films)`: titoli da `films|map(attribute='titolo')|unique|sort(case_sensitive=false)`.
- In `schedule.html`, nuovo `filter-wrapper#filmWrapper` (dentro `{% if films %}`) con bottone `#filmToggle` / label `#filmLabel` = `// FILM` e `#filmMenu` che chiama `day.film_items(films)`. Posizione: subito dopo il menù cinema.
- Nuovo slot `<div data-slot="film-items">{{ day.film_items(films) }}</div>` in `_day_fragment.html`.

- [ ] **Step 4: Implementare il JS**

- `setupDropdown('filmToggle', 'filmMenu')`.
- Listener in delegation su `#filmMenu` identico a quello del genere (label `// ` + titolo maiuscolo; per "all" la label torna `// FILM`).
- `applyFilters()`: legge `#filmMenu .dropdown-item.active` → `film` (default `'all'`); una card passa solo se `film === 'all' || card.dataset.title === film` (uguaglianza, non `includes`).
- `loadDay()`: `filmMenu.innerHTML = slotHtml(tmp.content, 'film-items')` e label riportata a `// FILM`.

- [ ] **Step 5: Lanciare i test**

Run: `uv run pytest tests/ -q`
Expected: tutto PASS.

- [ ] **Step 6: Verifica nel browser (desktop)**

`uv run python main.py --web`, aprire `http://127.0.0.1:8080/`: scegliere un film → resta solo la sua card; combinare con un cinema dove non è in programma → empty state; cambiare giorno → menù rigenerato su "// FILM" con tutti i film visibili.

- [ ] **Step 7: Commit**

```bash
git add web/templates/_day_fragments.html web/templates/_day_fragment.html web/templates/schedule.html tests/test_site_film_filter.py
git commit -m "feat: menu Film per filtrare un solo film del giorno"
```

### Task 2: Carosello orizzontale su mobile

**Files:**
- Modify: `web/templates/schedule.html` (blocco `@media (max-width: 768px)` ~riga 850-930, markup dopo `#filmGrid`, `applyFilters()`, `loadDay()`)
- Test: `tests/test_site_film_filter.py`

**Interfaces:**
- Produces: elemento `<p class="carousel-counter" id="carouselCounter" aria-live="polite" hidden>` subito dopo `#filmGrid`; funzione JS `updateCounter()` (testo `"i / N"` con `i` = card visibile più centrata, `N` = card visibili; `hidden` se N ≤ 1 o su desktop); funzione `resetCarousel()` (`filmGrid.scrollLeft = 0` + `updateCounter()`).
- Consumes: `applyFilters()` da Task 1.

- [ ] **Step 1: Test del markup del contatore**

```python
def test_contatore_carosello_presente(client, cache):
    assert 'id="carouselCounter"' in client.get("/").text
```

- [ ] **Step 2: Verificare che fallisca** — `uv run pytest tests/test_site_film_filter.py::test_contatore_carosello_presente -v` → FAIL.

- [ ] **Step 3: CSS mobile**

Nel blocco mobile esistente, sostituire `.film-grid { grid-template-columns: 1fr }` e `.film-card { flex-direction: row }` con:
- `.film-grid`: `display: flex; overflow-x: auto; scroll-snap-type: x mandatory; gap: 12px; padding: 16px 7.5vw 24px; margin: 0 -8px; overscroll-behavior-x: contain; scrollbar-width: none` (+ `::-webkit-scrollbar { display: none }`).
- `.film-card`: `flex: 0 0 85vw; max-width: 360px; scroll-snap-align: center; flex-direction: column`.
- `.film-poster-zone`: `width: 100%; aspect-ratio: 2/3; border-right: none; border-bottom: 2px solid var(--border-hard)`.
- Ripristinare la visibilità di `.film-rating` e `.film-genres-overlay` (oggi `display: none` su mobile).
- `.carousel-counter`: centrato, stile monospace/uppercase come `.day-header`; nascosto sopra 768px.
- Verificare che `body` non abbia scroll orizzontale (`.container` con `overflow-x: clip` se serve).

- [ ] **Step 4: JS**

- `updateCounter()` su evento `scroll` di `#filmGrid` (throttle con `requestAnimationFrame`), su `resize`, e in fondo ad `applyFilters()`.
- `resetCarousel()` chiamato da `applyFilters()` (che già gira dopo ogni cambio filtro e in `loadDay()`).
- Su desktop (`matchMedia('(max-width: 768px)')` falso) il contatore resta `hidden`.

- [ ] **Step 5: Verifica nel browser a 390×844**

Swipe card per card con aggancio centrato e la successiva che si intravede; contatore `1 / N` che si aggiorna; filtro su un film → una sola card, contatore nascosto; filtro senza risultati → empty state visibile, contatore nascosto; nessuno scroll orizzontale della pagina; desktop invariato.

- [ ] **Step 6: `uv run pytest tests/ -q` verde, poi commit**

```bash
git add web/templates/schedule.html tests/test_site_film_filter.py
git commit -m "feat: carosello orizzontale delle card su mobile"
```

### Task 3: Strappo della locandina anche su mobile

**Files:**
- Modify: `web/templates/schedule.html` (blocco mobile ~880-910; JS `mqTear` ~1460-1490)

**Interfaces:**
- Consumes: layout carosello di Task 2 (locandina ~85vw × 2:3).

- [ ] **Step 1: CSS** — togliere dal blocco mobile le regole che disattivano lo strappo: `.film-back, .poster-remnant { display: none }`, l'azzeramento di `clip-path`/`filter` su `.film-poster`/`.poster-remnant`/`.poster-piece`, il `display: none` di `.poster-remnant::after, .film-poster::before`, e l'override di `.film-card.torn .film-poster`. Aggiornare il commento "Qui il poster e' alto ~170px…".

- [ ] **Step 2: JS** — `isTearable(card)` = card con `.film-back`, senza condizione sulla larghezza; rimuovere `mqTear` e il suo listener `change`; aggiornare il commento sopra.

- [ ] **Step 3: `uv run pytest tests/ -q` verde.**

- [ ] **Step 4: Verifica nel browser a 390×844**

Tap sulla locandina → si strappa e mostra regia/durata/trama; la trama lunga scorre in verticale senza muovere il carosello; tap sulla card → si richiude; uno swipe orizzontale che parte sulla locandina non la strappa; i tap sugli orari aprono la biglietteria; il pezzo strappato non crea scroll orizzontale della pagina (eventualmente limitarne la traslazione su mobile); un film senza trama/regia apre ancora la scheda a comparsa.

- [ ] **Step 5: Commit**

```bash
git add web/templates/schedule.html
git commit -m "feat: strappo della locandina anche su mobile"
```
