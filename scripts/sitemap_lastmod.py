#!/usr/bin/env python3
"""Set each sitemap.xml <lastmod> to the date of the last commit that changed the page's visible text.

Head-only edits (canonical, meta, JSON-LD, link targets, attributes) do not count, and neither do
navigation and boilerplate: <nav>, <footer> (the post author box and bio live there) and the Related
Articles list. A site-wide template, bio or domain change does not make every page look new. Run from the repo root:
    python3 scripts/sitemap_lastmod.py          # rewrite sitemap.xml and sitemap-index.xml
    python3 scripts/sitemap_lastmod.py --check  # print differences only
Uncommitted text changes count as today's date.
"""
import datetime, html, re, subprocess, sys

BASE = "https://humzatareen.com/"


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def visible_text(doc):
    m = re.search(r"<body[^>]*>(.*)</body>", doc, re.S | re.I)
    body = m.group(1) if m else doc
    body = re.sub(r"<(script|style|noscript)\b.*?</\1>", " ", body, flags=re.S | re.I)
    body = re.sub(r"<!--.*?-->", " ", body, flags=re.S)
    body = re.sub(r"<(nav|footer)\b.*?</\1>", " ", body, flags=re.S | re.I)
    body = re.sub(r"<section\b[^>]*>\s*<h2[^>]*>\s*Related Articles\s*</h2>.*?</section>", " ", body, flags=re.S | re.I)
    body = re.sub(r'<div class="blog-author">.*?</div>\s*</div>', " ", body, flags=re.S)
    body = re.sub(r"<[^>]+>", " ", body)
    return " ".join(html.unescape(body).split())


def last_text_change(path):
    try:
        current = visible_text(open(path, encoding="utf-8").read())
    except FileNotFoundError:
        return None
    log = git("log", "--follow", "--format=%H %as", "--name-only", "--", path).split("\n")
    revs, i = [], 0
    while i < len(log):
        line = log[i].strip()
        if re.fullmatch(r"[0-9a-f]{40} \d{4}-\d{2}-\d{2}", line):
            sha, day = line.split()
            j = i + 1
            while j < len(log) and not log[j].strip():
                j += 1
            revs.append((sha, day, log[j].strip() if j < len(log) else path))
            i = j + 1
        else:
            i += 1
    if not revs:
        return datetime.date.today().isoformat()
    texts = []
    for sha, day, p in revs:
        try:
            texts.append((day, visible_text(git("show", f"{sha}:{p}"))))
        except subprocess.CalledProcessError:
            texts.append((day, None))
    if texts[0][1] != current:
        return datetime.date.today().isoformat()
    for k in range(len(texts) - 1):
        if texts[k][1] != texts[k + 1][1]:
            return texts[k][0]
    return texts[-1][0]


def main():
    check = "--check" in sys.argv
    xml = open("sitemap.xml", encoding="utf-8").read()
    changes = []

    def fix(m):
        loc, old = m.group(1), m.group(2)
        rel = loc[len(BASE):] or "index.html"
        new = last_text_change(rel) or old
        if new != old:
            changes.append((rel, old, new))
        return m.group(0).replace(f"<lastmod>{old}</lastmod>", f"<lastmod>{new}</lastmod>")

    out = re.sub(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", fix, xml)
    for c in changes:
        print("%-75s %s -> %s" % c)
    print(f"{len(changes)} lastmod values differ")
    if check:
        return
    open("sitemap.xml", "w", encoding="utf-8").write(out)
    if out == xml:
        return
    # the index lastmod is when sitemap.xml itself last changed
    newest = datetime.date.today().isoformat()
    idx = open("sitemap-index.xml", encoding="utf-8").read()
    idx = re.sub(r"<lastmod>[^<]+</lastmod>", f"<lastmod>{newest}</lastmod>", idx)
    open("sitemap-index.xml", "w", encoding="utf-8").write(idx)


if __name__ == "__main__":
    main()
