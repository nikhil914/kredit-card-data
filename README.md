# kredit-card-data

Private catalog of UAE credit cards for personal use. Pages are fetched from kredit.ae detail pages listed in its sitemap, then checked against bank product pages.

Run the "Scrape cards" workflow manually. Raw pages and parsed data (`data/cards.json`) are encrypted with the key in `recipient.txt` and committed as `catalog.tar.gz.age`.

Decrypt: `age -d -i key.txt catalog.tar.gz.age | tar xz`
