# Lectionary repository structure

This note records the conventions for expanding the personal lectionary and homily index. The HTML pages remain the readable reference; `id-index.xlsx` is regenerated from their IDs.

## Planned HTML files

- `lectionary-time.html` — Proper of Time and seasonal readings
- `lectionary-saints.html` — Proper of Saints
- `lectionary-commons.html` — Commons
- `lectionary-ritual.html` — Ritual Masses
- `lectionary-various.html` — Masses for Various Needs and Occasions
- `lectionary-votive.html` — Votive Masses
- `lectionary-dead.html` — Masses for the Dead (corrected spelling of the earlier filename note)

The ID refresh script scans all `.html` and `.htm` files in this folder and its subfolders.

## Proper of Time order

Follow the sequence in the Missal index, with the Sacred Paschal Triduum made explicit:

1. Advent
2. Christmas Time
3. Lent
4. Holy Week and the Sacred Paschal Triduum
5. Easter Time, including Pentecost
6. Solemnities in Ordinary Time
7. Ordinary Time

Use `h1` for these major sections, `h2` for weeks or major groupings, and `h3` for a liturgical day or celebration. The top outline should link to each `h1` and `h2` target.

## Reading-set IDs and cycles

- A liturgical day title gets a stable, date-independent ID such as `time.advent.01.sunday`.
- Each distinct lectionary set gets its official number ID, such as `lectionary-013`.
- Where a day has distinct cycle sets, group them beneath the day as Year A/B/C or Year I/II. Give the cycle heading a descriptive ID when it is a useful navigation target. The entry workbook has one row per lectionary number and repeats the day title for each cycle set.
- A lectionary number may cover multiple cycle variants in the official numbering. In that case, give each cycle occurrence a unique composite anchor such as `lectionary-305-cycle-i` while keeping the visible number unchanged.
- Do not create duplicate cycle entries when the official material assigns one set to the day. Use the lectionary number as the identity of the set.
- Keep the cycle label and the edition/source notes with the set so a later approved translation can be checked without changing the liturgical-day identity.

## Readings and alternatives

- Each reading heading carries its citation in `<span class="right">`. Leave that span empty when the source lists no citation, as with a composed Alleluia verse.
- Represent each selectable reading separately. Include its option label (for example, `Or:` or `Short Form:`), its own citation, and its own `<p class="reading-text">PASTEHERE</p>` placeholder.
- Keep multiple reading options under their shared lectionary number. Do not treat an alternative pericope as a separate lectionary set unless the official source assigns a different number.
- Preserve any whole-Mass choices, such as readings from a Common, as a clearly labeled option group.

## Source and date conventions

Use the USCCB annual calendars for the dated U.S. celebration, cycle, lectionary number, and citation cross-checks. Use the USCCB dated readings pages to resolve unclear citations and reading boundaries. Calendar dates are occurrences of the stable liturgical entries; they do not become part of the entry IDs. The annual calendars are U.S. calendars and can include regional transfers or local proper-calendar notes.

`lectionary-time-source-audit.csv` records the cycle, source date, and citations printed in the annual calendars. `lectionary-time-number-coverage.csv` lists temporal lectionary numbers seen or not seen in those four calendars. The annual calendars do not print the responsorial Psalm citations; the HTML marks these as pending rather than guessing.

The current page records the U.S. English Lectionary for Mass, second typical edition (1998/2001), with the 2017 supplement. Recheck citations and number mappings if a revised translation or edition is approved.

## ID workbook

Run `python3 refresh_id_index.py` or double-click `Refresh ID Index.command` to rebuild `id-index.xlsx`. The `Entries` sheet lists one row per lectionary set, including its cycle label. The `All IDs` sheet lists every HTML ID and its nearest parent and liturgical day. An ID counts as a duplicate only when it occurs more than once in the same HTML file; reuse on separate pages is valid.
