# Menù "Film" e carosello orizzontale su mobile

Data: 2026-12-14 · Branch: `feat/filtro-film-carosello`

## Perché

- Trovare un film preciso nella programmazione del giorno senza scorrere tutte le card.
- Su mobile le card impilate in verticale, con la locandina piccola (115px), sono lunghe da scorrere e poco
  fedeli al look del desktop: si vuole una card alla volta, grande, scorrendo in orizzontale.

## Obiettivi

1. **Menù "// FILM"** nella barra filtri, accanto a cinema, genere e orario.
   - Prima voce "Tutti i film", poi tutti i titoli del giorno mostrato, in ordine alfabetico.
   - Scegliendo un titolo **resta solo la sua card**: è un filtro come gli altri, combinato in `applyFilters()`
     (in AND con cinema/genere/orario: se la combinazione non dà risultati compare l'empty state esistente).
   - Al cambio giorno la lista viene ricostruita da `/partials/{date}` come quelle di cinema e generi, e il filtro
     torna su "Tutti i film".
   - Su mobile la lista dei titoli scorre già: il `.dropdown-menu` ha `max-height: 300px; overflow-y: auto`.
2. **Carosello su mobile** (≤ 768px).
   - `#filmGrid` diventa una riga unica a scorrimento orizzontale nativo con `scroll-snap` (card centrata).
   - Ogni card è larga ~85% del viewport, così si intravede la successiva.
   - La card torna verticale come su desktop: locandina grande 2:3 sopra, titolo, cinema e orari sotto.
   - **Lo strappo della locandina torna attivo anche su mobile**: le regole che oggi lo disattivano sotto i 768px
     (retro nascosto, `clip-path: none`, scheda a comparsa al posto dello strappo) vanno rimosse o riviste.
   - Cambiando filtro o giorno il carosello torna alla prima card.
   - Nessun contatore (aggiunto e poi tolto su richiesta).
   - All'apertura da mobile la pagina parte gia' scrollata sul carosello (dalla riga di stato in giu'), salvo
     posizione ripristinata dal browser o ancora nell'URL.

## Non obiettivi

- Nessun cambiamento al layout desktop, oltre al nuovo menù.
- Niente frecce o pallini di navigazione, niente librerie di caroselli.
- Il menù non salta a un film tenendo visibili gli altri (alternativa scartata).

## Anti-obiettivi

- Lo scorrimento orizzontale non deve rompere: i link degli orari alla biglietteria, lo scroll verticale della
  pagina, lo scroll verticale del retro (trama) a card strappata, il pulsante "+ ALTRI N CINEMA".
- La pagina non deve avere scroll orizzontale a livello di `body`: scorre solo `#filmGrid`.

## Vincoli

- Tutto in `web/templates/schedule.html` (CSS + JS inline) e `web/templates/_day_fragments.html` (macro Jinja);
  la lista dei titoli viene da `web/site.py` come già `cinema_names`/`genres`, anche per il partial.
- Il partial di cambio giorno usa slot (`slotHtml(..., 'filter-items')`): serve uno slot anche per i film.
- Nessuna dipendenza nuova.

## Approcci considerati

- **Scroll nativo + `scroll-snap` (scelto):** solo CSS, gesti nativi del telefono, nessun conflitto con i click.
- Libreria di carosello (es. Swiper): scartata, dipendenza esterna e intercetta i tocchi (conflitto con
  strappo e link degli orari).
- Navigazione a frecce/pallini senza swipe: scartata, più scomoda col pollice.

## Lasciato a chi implementa

- Valore preciso della larghezza della card e del gap, e posizione del contatore.
- Come chiamare il valore del filtro (es. `data-film` con il titolo in minuscolo, confrontato con `data-title`).
- Ritocchi alle dimensioni di nastro, voto e chip dei generi sulla card mobile grande.
- Test: estendere i test del sito (`tests/test_site_*.py`) per la presenza del menù Film nella pagina e nel partial.
