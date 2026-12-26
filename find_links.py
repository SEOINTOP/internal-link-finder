"""Find places for internal links by meaning, not by exact keyword match.

Reads a sitemap, compares every paragraph with every page of the site
(sentence embeddings) and writes a CSV: from, to, paragraph.
"""
import argparse
import csv
import html
import re

import requests
from bs4 import BeautifulSoup

UA = {"User-Agent": "Mozilla/5.0 (internal-link-finder)"}


def get(url):
    r = requests.get(url, headers=UA, timeout=30)
    r.raise_for_status()
    return r.content


def path(url):
    return re.sub(r"^https?://[^/]+|[?#].*$", "", url).rstrip("/")


def sitemap_urls(url):
    """All page addresses; opens nested sitemaps too."""
    found = [html.unescape(x.strip()) for x in re.findall(r"<loc>(.*?)</loc>", get(url).decode("utf-8", "replace"), re.S)]
    out = []
    for u in found:
        out += sitemap_urls(u) if u.split("?")[0].endswith(".xml") else [u]
    return out


def read_page(url):
    """-> description of the page, its paragraphs without links, addresses it already links to"""
    s = BeautifulSoup(get(url), "html.parser")
    body = s.find("article") or s.find("main") or s.body
    if body is None:
        raise ValueError("no text on the page")
    meta = s.find("meta", attrs={"name": "description"})
    about = (s.title.get_text() if s.title else "") + ". " + (meta.get("content", "") if meta else "")
    links = {path(a["href"]) for a in body.find_all("a", href=True)}
    blocks = body.find_all(["p", "li"])
    if sum(len(p.get_text().split()) >= 15 for p in blocks) < 3:
        # page builders often keep text in plain div blocks: take the innermost ones
        blocks += [d for d in body.find_all(["div", "td"]) if not d.find(["div", "td", "p", "li", "table"])]
    paras = []
    for p in blocks:
        text = " ".join(p.get_text(" ").split())
        if 15 <= len(text.split()) <= 160 and not p.find("a") and text not in paras:
            paras.append(text)
    return about, paras, links


def find_places(pages, paras, encode):
    """pages: [(url, about)], paras: [(url, text, links)] -> [(score, from, to, paragraph)]"""
    P = encode([about for _, about in pages])
    T = encode([text for _, text, _ in paras])
    S = T @ P.T
    S = S - S.mean(0)  # pages that look similar to everything get no advantage
    best = {}
    for i, (src, text, links) in enumerate(paras):
        for j in S[i].argsort()[::-1][:2]:
            dst = pages[j][0]
            if dst != src and path(dst) not in links:
                if (src, dst) not in best or best[src, dst][0] < S[i][j]:
                    best[src, dst] = (float(S[i][j]), text)
                break
    return sorted(((s, a, b, t) for (a, b), (s, t) in best.items()), reverse=True)


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("sitemap", help="https://example.com/sitemap.xml")
    a.add_argument("--only", default="", help="take only addresses with this text, for example /blog/")
    a.add_argument("--skip", default="", help="skip addresses with this text, for example /ru/")
    a.add_argument("--limit", type=int, default=0, help="first N pages, for a quick test")
    a.add_argument("--threads", type=int, default=4, help="processor threads (default 4)")
    a.add_argument("--model", default="BAAI/bge-m3")
    a.add_argument("--out", default="links.csv")
    o = a.parse_args()

    urls = [u for u in dict.fromkeys(sitemap_urls(o.sitemap)) if o.only in u and not (o.skip and o.skip in u)]
    urls = urls[: o.limit or None]
    pages, paras = [], []
    for u in urls:
        try:
            about, texts, links = read_page(u)
        except (requests.RequestException, ValueError) as e:
            print("skipped", u, e)
            continue
        pages.append((u, about))
        paras += [(u, t, links) for t in texts]
    if len(pages) < 2 or not paras:
        raise SystemExit("Not enough pages with text. Check the sitemap address and --only.")
    print(len(pages), "pages,", len(paras), "paragraphs. Comparing...")

    import torch
    from sentence_transformers import SentenceTransformer

    torch.set_num_threads(o.threads)
    model = SentenceTransformer(o.model)
    rows = find_places(pages, paras, lambda x: model.encode(x, normalize_embeddings=True, show_progress_bar=True))
    with open(o.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["score", "from", "to", "paragraph"])
        w.writerows([(round(s, 3), x, y, t) for s, x, y, t in rows])
    print(len(rows), "places ->", o.out)


if __name__ == "__main__":
    main()
