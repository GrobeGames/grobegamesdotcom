# Puzzle Books page

`index.html` is grobegames.com/puzzle-books/: the Clear Page Puzzles books (large-print puzzle books on Amazon) and
Clear Page Coloring book 1 (Stained Glass). The bookshelf at the top opens each book; the word search further down is
playable.

- **Images** in `img/` are rendered from the books' own print PDFs by `tools/web_images.py` in the
  GrobeGames/puzzle-books repo: `uv run python tools/web_images.py <this folder>/img`. Rerun it if a cover changes.
  Files are named after each book's `out/` folder there: `book1`..`book3`, `marmalade`, `stained-glass`.
- **Book facts** (puzzle counts, print sizes, page counts, back-cover text) come from that repo's `books/` configs
  (`bookN.toml`, `marmalade/book.toml`, `stained-glass.toml`) and build output. Change them there first, then here.
- **Amazon links** go to `https://www.amazon.com/dp/<ASIN>`. Live (2026-12-02):

  | Book | Anchor | ASIN |
  | --- | --- | --- |
  | Large Print Word Search for Adults (book 1) | `#word-search` | B0HTMPG7R7 |
  | Large Print Number Puzzles for Adults (book 2) | `#number-puzzles` | B0HTMBNLHM |
  | Large Print Cat Word Search for Adults (book 3) | `#cat-word-search` | not live yet |
  | Detective Marmalade (book 4) | `#detective-marmalade` | B0HTMZMY9J |
  | Stained Glass Coloring Book for Adults (Clear Page Coloring 1) | `#stained-glass` | B0HTNGRLR7 |

  Book 3's button is still a placeholder `<span class="btn-amazon is-soon">` under an `<!-- AMAZON book3 -->`
  comment. When it goes live, swap the span for a link like book 1's and its status for `On Amazon now`, then update
  the home page and games page lines that say it is coming soon.
- Direct links open one book: `puzzle-books/#word-search`, `#number-puzzles`, `#cat-word-search`,
  `#detective-marmalade`, `#stained-glass`.
- Book 2 is called "number puzzles" everywhere, on the page as in the book.
