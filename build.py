#!/usr/bin/env python3
"""Build the site: converts posts/*.md to blogs/*.html and regenerates post lists.

Usage: .venv/bin/python build.py
"""

import html
import re
from pathlib import Path

import markdown

ROOT = Path(__file__).parent
POSTS_DIR = ROOT / "posts"
BLOGS_DIR = ROOT / "blogs"
HOME_RECENT = 3

POST_TEMPLATE = """<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{TITLE}} - Segin's Website</title>
    <link rel="stylesheet" href="../style.css">
</head>

<body>
    <nav>
        <a href="../index.html">Home</a>
        <a href="../blog.html" class="active">Blog</a>
        <a href="../projects.html">Projects</a>
        <a href="../about.html">About</a>
    </nav>
    <main>
        <article>
            <h1>{{TITLE}}</h1>
            <p class="date">{{DATE}}</p>
            {{BODY}}
        </article>
        <a class="back" href="../blog.html">&lt;- back to blog</a>
    </main>
</body>

</html>
"""


def parse_front_matter(text):
    meta = {}
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                meta[key.strip().lower()] = value.strip()
        text = text[m.end():]
    return meta, text


def load_posts():
    posts = []
    for path in sorted(POSTS_DIR.glob("*.md")):
        meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
        slug = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", path.stem)
        posts.append({
            "slug": slug,
            "title": meta.get("title", path.stem),
            "date": meta.get("date", ""),
            "html": markdown.markdown(body, extensions=["fenced_code", "tables"]),
        })
    posts.sort(key=lambda p: p["date"], reverse=True)
    return posts


def list_html(posts, limit=None):
    if not posts:
        return '<ul class="post-list">\n                <li>Coming soon...</li>\n            </ul>'
    rows = ""
    for p in (posts[:limit] if limit else posts):
        rows += (f'                <li><a href="blogs/{p["slug"]}.html">'
                 f'{html.escape(p["title"])}</a><span class="date">{p["date"]}</span></li>\n')
    return '<ul class="post-list">\n' + rows + '            </ul>'


def regenerate(page_path, posts, limit=None):
    text = page_path.read_text(encoding="utf-8")
    pattern = re.compile(r"(<!-- posts:start -->\n).*?(<!-- posts:end -->)", re.DOTALL)
    new_text = pattern.sub(
        lambda m: m.group(1) + list_html(posts, limit) + m.group(2), text)
    if new_text != text:
        page_path.write_text(new_text, encoding="utf-8")
        print(f"  updated {page_path.relative_to(ROOT)}")
    else:
        print(f"  {page_path.relative_to(ROOT)} already up to date")


def main():
    BLOGS_DIR.mkdir(exist_ok=True)
    posts = load_posts()

    print("building posts:")
    for p in posts:
        out = BLOGS_DIR / f"{p['slug']}.html"
        out.write_text(
            POST_TEMPLATE
            .replace("{{TITLE}}", html.escape(p["title"]))
            .replace("{{DATE}}", p["date"])
            .replace("{{BODY}}", p["html"]),
            encoding="utf-8",
        )
        print(f"  wrote {out.relative_to(ROOT)}")

    print("regenerating lists:")
    regenerate(ROOT / "blog.html", posts)
    regenerate(ROOT / "index.html", posts, limit=HOME_RECENT)
    print("done.")


if __name__ == "__main__":
    main()
