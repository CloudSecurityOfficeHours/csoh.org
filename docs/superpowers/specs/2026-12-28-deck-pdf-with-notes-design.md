# Deck PDFs with speaker notes: design

Approved by Shawn on 2026-12-28 ("Build it").

## Intent

A reader who downloads a deck's PDF chooses slides only or slides with the
speaker notes. Today the notes are reachable only by making a Google copy,
which needs a Google account.

## Goals

- Every place that links the PDF of a breach, beginner or topic deck links the notes version beside it,
  including the "Technical slides" links on cards that lead with a beginner
  deck.
- One slide per portrait page, its notes under it, both as selectable text
  with working links.
- A gate fails when a published deck has no notes PDF, or has one made from an
  earlier version of the deck.

## Non-goals

- A notes PDF for the how-to decks. The only note on each of their slides is a
  link to its guide section (found while building), so they keep one PDF.
- Changing any deck, its notes or its Google Slides file.
- Replacing the slides-only PDF, which stays Google's own export.
- Building PDFs in CI or in the deploy.

## Approaches

1. **Link Google's export with notes.** Not available: `/export/pdf` ignores
   every notes setting tried, and Print preview's "1 slide with notes" has no
   address. On our decks it also squashes the slide under the notes.
2. **Make the PDFs and keep them in Google Drive.** Small repository, but one
   more public file per deck, and a changed deck needs a new link or a Drive
   sign-in.
3. **Make the PDFs and publish them on csoh.org.** Chosen. Addresses never
   change and each PDF ships with the page that links it. Cost: about 50 to
   60 MB in the repository, and the changed files again at each refresh.

## Decisions

- Files live at `/slides/<breaches|beginner|topics>/<slug>-slides-with-notes.pdf`
  (`<slug>-beginner-slides-with-notes.pdf` for beginner decks, so a reader who
  downloads both decks of a chain gets two names).
- Slides come from the public PDF export and notes from the public .pptx
  export of the same deck, not from the outline, so a page never pairs a slide
  with notes from another version.
- `tools/decks/notes.json` records, per deck, the presentation id and outline
  hash the PDF was made from, and the PDF's own hash.
- Links look the PDF up by presentation id. A deck with no notes PDF for its
  current id shows the slides-only link, never a broken one.
- Links carry `download`, so the notes PDF downloads as Google's does.
- Words: "download the PDF (slides only or with speaker notes)" on pages;
  "PDF" and "PDF with notes" on card strips.
