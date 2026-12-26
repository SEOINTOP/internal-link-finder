# internal-link-finder

Finds places for internal links on your site by meaning, not by exact keyword match.

Linking plugins look for a word and turn it into a link every time they see it. On my own blog of 56 articles one such keyword would have produced 230 links to the same page. This script compares the meaning of each paragraph with every page of the site and gives you a list to review: from, to, paragraph.

![Result in links.csv](result.webp)

## How well it works

I hid the anchor text of 208 links that were placed by hand and asked the model where each one pointed, among 55 other articles. The right page was among the first three suggestions in 67% of cases. Random choice gives about 5%.

## Run

```
pip install -r requirements.txt
python find_links.py https://example.com/sitemap.xml --only /blog/ --skip /ru/ --limit 10
```

`--only` and `--skip` look for text anywhere in the address, so `/blog/` also matches `/ru/blog/`. Run each language separately, otherwise the script may suggest links between language versions. Remove `--limit` when the test looks good. The first run downloads the model (more than 2 GB). The comparison runs on your own computer, your texts are not sent to any AI service. With an NVIDIA card it is fast: 3 001 paragraphs of my blog took 28 seconds on a laptop RTX 5060 (57 pages, 1 116 places). On Windows plain `pip` installs PyTorch without GPU support, so pick your version on [pytorch.org](https://pytorch.org/get-started/locally/) and run that command first. Without a card the processor does the work, which is much slower, so `--threads` is 4 by default.

| Option | Meaning |
|---|---|
| `--only /blog/` | take only addresses with this text |
| `--skip /ru/` | leave addresses out, for example another language |
| `--limit 10` | first N pages |
| `--threads 4` | processor threads, when there is no NVIDIA card |
| `--model` | any sentence-transformers model, default `BAAI/bge-m3` (100+ languages) |

## Read the result

Rows are sorted, the strongest are on top. On my blog 32 of the first 40 were worth placing, and a score of 0.2 was a good place to stop. Read from the top and stop when suggestions become strange. Do not place links without reading: some of them share a topic but do not help the reader. One page gets one link from one article, pages that are already linked are skipped.

## Українською

Скрипт шукає місця для внутрішніх посилань за змістом абзацу. Докладно, з прикладами та безкоштовним інструментом у браузері: [Внутрішня перелінковка сайту: як знайти місця для посилань](https://seo-in.top/blog/vnutrennyaya-perelinkovka/).

## Author

Viktor Gavrykov, SEO specialist, [seo-in.top](https://seo-in.top/). MIT license.
