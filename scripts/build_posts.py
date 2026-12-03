#!/usr/bin/env python3
"""
Zero-dependency static blog article generator for gcg.github.io.
Compiles markdown files in content/posts/ into standalone HTML pages
at posts/<slug>/index.html and syncs the Scripture Pavilion list in index.html.
"""

import os
import sys
import re
import shutil
import html
from datetime import datetime

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT_DIR = os.path.join(ROOT_DIR, "content", "posts")
OUTPUT_DIR = os.path.join(ROOT_DIR, "posts")
TEMPLATE_PATH = os.path.join(ROOT_DIR, "templates", "post.html")
HOMEPAGE_PATH = os.path.join(ROOT_DIR, "index.html")


def parse_frontmatter(raw_content):
    """Extracts YAML frontmatter and markdown body."""
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", raw_content, re.DOTALL)
    if not match:
        return {}, raw_content

    fm_text = match.group(1)
    body = match.group(2)
    meta = {}
    current_key = None
    multiline_buf = []

    def commit_key(key, lines):
        if not key or not lines:
            return
        combined = " ".join(l.strip() for l in lines).strip()
        val_clean = re.sub(r"^['\"]|['\"]$", "", combined).strip()

        # Parse booleans
        if val_clean.lower() in ("true", "yes", "1"):
            meta[key] = True
        elif val_clean.lower() in ("false", "no", "0"):
            meta[key] = False
        # Parse inline list: ["a", "b"]
        elif combined.startswith("[") and combined.endswith("]"):
            items = [re.sub(r"^['\"]|['\"]$", "", item.strip()) for item in combined[1:-1].split(",") if item.strip()]
            meta[key] = items
        # Parse YAML bullet list
        elif any(l.strip().startswith("- ") for l in lines):
            items = [re.sub(r"^['\"]|['\"]$", "", l.strip()[2:].strip()) for l in lines if l.strip().startswith("- ")]
            meta[key] = items
        else:
            meta[key] = val_clean

    for line in fm_text.splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        key_match = re.match(r"^([a-zA-Z0-9_-]+)\s*:\s*(.*)$", line)
        if key_match:
            if current_key:
                commit_key(current_key, multiline_buf)
            current_key = key_match.group(1).strip()
            rest = key_match.group(2).strip()
            multiline_buf = [rest] if rest else []
        else:
            if current_key:
                multiline_buf.append(line.strip())

    if current_key:
        commit_key(current_key, multiline_buf)

    return meta, body


def format_date(iso_str):
    """Converts ISO timestamp into readable string (e.g. February 1, 2024). Platform independent."""
    if not iso_str:
        return "Recent Archive"
    clean_str = str(iso_str).split("T")[0]
    try:
        dt = datetime.strptime(clean_str, "%Y-%m-%d")
        return f"{dt.strftime('%B')} {dt.day}, {dt.year}"
    except Exception:
        return clean_str


def estimate_reading_time(text):
    """Calculates reading time in minutes."""
    words = len(re.findall(r"\w+", text))
    minutes = max(1, round(words / 200))
    return f"{minutes} min read"


def extract_excerpt(text):
    """Extracts a short plaintext summary from the markdown body."""
    clean = re.sub(r"```[\s\S]*?```", "", text)
    clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", clean)
    clean = re.sub(r"[#*_>`]", "", clean)
    for para in clean.split("\n\n"):
        para = para.strip().replace("\n", " ")
        if len(para) > 30:
            if len(para) > 180:
                return para[:177].rsplit(" ", 1)[0] + "..."
            return para
    return "A scroll from the Scripture Pavilion of gcg.me."


def slugify(text):
    """Generates an HTML ID safe slug."""
    s = re.sub(r"[^\w\s-]", "", text).strip().lower()
    return re.sub(r"[-\s]+", "-", s)


_INLINE_PH = "\x00{}\x00"


def _inline(text, footnotes=None):
    """Inline Markdown: code, images, links, autolinks, emphasis, strike, footnote refs, hard breaks."""
    held = []

    def hold(fragment):
        held.append(fragment)
        return _INLINE_PH.format(len(held) - 1)

    text = re.sub(r"(`+)(.+?)\1", lambda m: hold(f"<code>{html.escape(m.group(2).strip())}</code>"), text)
    text = re.sub(r"\\([\\`*_{}\[\]()#+\-.!|~<>])", lambda m: hold(html.escape(m.group(1))), text)

    def link_attrs(url):
        return ' target="_blank" rel="noopener noreferrer"' if url.startswith(("http://", "https://")) else ""

    def split_title(target):
        m = re.match(r'^(\S+)\s+"([^"]*)"$', target.strip())
        return (m.group(1), f' title="{html.escape(m.group(2))}"') if m else (target.strip(), "")

    def img(alt, target):
        src, title = split_title(target)
        return f'<img src="{src}" alt="{html.escape(alt)}"{title} loading="lazy">'

    text = re.sub(r"\[!\[([^\]]*)\]\(([^)]+)\)\]\(([^)]+)\)",
                  lambda m: hold(f'<a href="{m.group(3)}"{link_attrs(m.group(3))}>{img(m.group(1), m.group(2))}</a>'), text)
    text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", lambda m: hold(img(m.group(1), m.group(2))), text)

    if footnotes is not None:
        def fn_ref(m):
            key = m.group(1)
            if key not in footnotes["defs"]:
                return m.group(0)
            if key not in footnotes["order"]:
                footnotes["order"].append(key)
            n = footnotes["order"].index(key) + 1
            return hold(f'<sup class="fn-ref" id="fnref-{slugify(key)}"><a href="#fn-{slugify(key)}">{n}</a></sup>')
        text = re.sub(r"\[\^([^\]]+)\]", fn_ref, text)

    def link(m):
        url, title = split_title(m.group(2))
        return hold(f'<a href="{url}"{title}{link_attrs(url)}>') + m.group(1) + hold("</a>")

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, text)
    text = re.sub(r"<(https?://[^\s>]+)>", lambda m: hold(f'<a href="{m.group(1)}"{link_attrs(m.group(1))}>{m.group(1)}</a>'), text)
    text = re.sub(r"(?<![(\[<\"'=\w/])(https?://[^\s<]*[^\s<.,;:!?)\]'\"])",
                  lambda m: hold(f'<a href="{m.group(1)}"{link_attrs(m.group(1))}>{m.group(1)}</a>'), text)

    text = re.sub(r"\*\*\*(.+?)\*\*\*", r"<strong><em>\1</em></strong>", text)
    text = re.sub(r"\*\*(.+?)\*\*|(?<!\w)__(.+?)__(?!\w)", lambda m: f"<strong>{m.group(1) or m.group(2)}</strong>", text)
    text = re.sub(r"(?<![*\w])\*(?![\s*])(.+?)(?<!\s)\*(?!\*)|(?<!\w)_(?![\s_])(.+?)(?<!\s)_(?!\w)",
                  lambda m: f"<em>{m.group(1) or m.group(2)}</em>", text)
    text = re.sub(r"~~(.+?)~~", r"<del>\1</del>", text)
    text = re.sub(r"==(.+?)==", r"<mark>\1</mark>", text)
    text = re.sub(r"( {2,}|\\)\n", "<br>\n", text)

    while "\x00" in text:
        text = re.sub(r"\x00(\d+)\x00", lambda m: held[int(m.group(1))], text)
    return text


_HR = re.compile(r"^ {0,3}([-*_])( *\1){2,} *$")
_HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_LIST = re.compile(r"^( *)([-*+]|\d{1,9}[.)])( +|$)(.*)$")
_TABLE_SEP = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
_HTML_BLOCK = re.compile(r"^ {0,3}<(/?)(address|article|aside|blockquote|details|summary|div|dl|dt|dd|figure|figcaption|footer|header|hr|iframe|nav|ol|ul|li|p|pre|section|table|thead|tbody|tr|td|th|video|audio|picture|source|!--)", re.I)


def _cells(row):
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|") and not row.endswith("\\|"):
        row = row[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", row)]


def _blocks(lines, ctx):
    out = []
    i = 0
    n = len(lines)

    def starts_block(line, nxt):
        return (not line.strip() or _HEADING.match(line) or _HR.match(line) or line.lstrip().startswith((">", "\x01"))
                or _LIST.match(line) or _HTML_BLOCK.match(line)
                or ("|" in line and nxt is not None and _TABLE_SEP.match(nxt) and "-" in nxt))

    while i < n:
        line = lines[i]
        stripped = line.strip()
        nxt = lines[i + 1] if i + 1 < n else None

        if not stripped:
            i += 1
            continue

        if stripped.startswith("\x01"):
            out.append(ctx["code"][int(stripped.strip("\x01"))])
            i += 1
            continue

        m = _HEADING.match(line)
        if m:
            level = min(len(m.group(1)) + 1, 6)  # the article title is the page's only h1
            content = m.group(2)
            plain = re.sub(r"<[^>]+>", "", _inline(content))
            base = slugify(html.unescape(plain)) or "section"
            slug, k = base, 2
            while slug in ctx["ids"]:
                slug, k = f"{base}-{k}", k + 1
            ctx["ids"].add(slug)
            out.append(f'<h{level} id="{slug}">{_inline(content, ctx["fn"])}</h{level}>')
            i += 1
            continue

        if _HR.match(line):
            out.append("<hr>")
            i += 1
            continue

        if stripped.startswith(">"):
            quoted = []
            while i < n and lines[i].strip() and (lines[i].lstrip().startswith(">") or quoted):
                l = lines[i].lstrip()
                if l.startswith(">"):
                    l = l[2:] if l.startswith("> ") else l[1:]
                elif starts_block(lines[i], None):
                    break
                quoted.append(l)
                i += 1
            inner = _blocks(quoted, ctx)
            alert = re.match(r"^<p>\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\](?:<br>)?\s*", inner)
            if alert:
                kind = alert.group(1).lower()
                inner = f'<p class="callout-title">{kind.title()}</p><p>' + inner[alert.end():]
                inner = inner.replace("<p></p>", "")
                out.append(f'<blockquote class="callout callout--{kind}">{inner}</blockquote>')
            else:
                out.append(f"<blockquote>{inner}</blockquote>")
            continue

        if "|" in line and nxt is not None and _TABLE_SEP.match(nxt) and "-" in nxt:
            head = _cells(line)
            aligns = []
            for c in _cells(nxt):
                aligns.append("center" if c.startswith(":") and c.endswith(":") else "right" if c.endswith(":") else "left" if c.startswith(":") else "")
            def cell(tag, text, j):
                a = aligns[j] if j < len(aligns) else ""
                style = f' style="text-align:{a}"' if a else ""
                return f"<{tag}{style}>{_inline(text.replace(chr(92) + '|', '|'), ctx['fn'])}</{tag}>"
            rows = [f"<thead><tr>{''.join(cell('th', c, j) for j, c in enumerate(head))}</tr></thead>"]
            i += 2
            body = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                cs = _cells(lines[i])
                cs += [""] * (len(head) - len(cs))
                body.append(f"<tr>{''.join(cell('td', c, j) for j, c in enumerate(cs[:len(head)]))}</tr>")
                i += 1
            if body:
                rows.append(f"<tbody>{''.join(body)}</tbody>")
            out.append(f'<div class="table-wrap"><table>{"".join(rows)}</table></div>')
            continue

        m = _LIST.match(line)
        if m:
            ordered = m.group(2)[-1] in ".)"
            first = m.group(2)[:-1] if ordered else None
            base_indent = len(m.group(1))
            items = []
            loose = False
            while i < n:
                m = _LIST.match(lines[i])
                if not m or len(m.group(1)) != base_indent or (m.group(2)[-1] in ".)") != ordered:
                    break
                content_indent = len(m.group(1)) + len(m.group(2)) + max(1, len(m.group(3)))
                item = [m.group(4)]
                i += 1
                while i < n:
                    l = lines[i]
                    if not l.strip():
                        j = i
                        while j < n and not lines[j].strip():
                            j += 1
                        if j < n and len(lines[j]) - len(lines[j].lstrip()) >= content_indent:
                            item.extend([""] * (j - i))
                            i = j
                            continue
                        if j < n and _LIST.match(lines[j]) and len(_LIST.match(lines[j]).group(1)) == base_indent:
                            loose = True
                        i = j
                        break
                    indent = len(l) - len(l.lstrip())
                    if indent >= content_indent:
                        item.append(l[content_indent:])
                    elif _LIST.match(l) or starts_block(l, None):
                        break
                    else:
                        item.append(l.strip())  # lazy continuation
                    i += 1
                items.append(item)
            html_items = []
            for item in items:
                task = re.match(r"^\[([ xX])\]\s+", item[0])
                if task:
                    item[0] = item[0][task.end():]
                inner = _blocks(item, ctx)
                if not loose and "\n\n" not in "\n".join(item).strip():
                    inner = re.sub(r"^<p>(.*?)</p>", r"\1", inner, count=1, flags=re.S)
                if task:
                    checked = " checked" if task.group(1) in "xX" else ""
                    html_items.append(f'<li class="task"><input type="checkbox" disabled{checked}> {inner}</li>')
                else:
                    html_items.append(f"<li>{inner}</li>")
            tag = "ol" if ordered else "ul"
            start = f' start="{int(first)}"' if ordered and first and int(first) != 1 else ""
            cls = ' class="tasks"' if any(h.startswith('<li class="task"') for h in html_items) else ""
            out.append(f"<{tag}{start}{cls}>{''.join(html_items)}</{tag}>")
            continue

        if _HTML_BLOCK.match(line):
            raw = []
            while i < n and lines[i].strip():
                raw.append(lines[i])
                i += 1
            out.append("\n".join(raw))
            continue

        para = [line.strip() if not line.endswith("  ") else line.lstrip()]
        i += 1
        while i < n and not starts_block(lines[i], lines[i + 1] if i + 1 < n else None):
            # setext headings
            if re.match(r"^ {0,3}(=+|-+)\s*$", lines[i]) and len(para) == 1:
                break
            para.append(lines[i].lstrip())
            i += 1
        if i < n and len(para) == 1 and re.match(r"^ {0,3}(=+)\s*$", lines[i]):
            lines[i] = "# " + para[0]
            continue
        out.append(f"<p>{_inline(chr(10).join(para).strip(' '), ctx['fn'])}</p>")

    return "\n".join(out)


def markdown_to_html(md_text):
    """Converts Markdown (CommonMark core + GFM tables, task lists, strikethrough, footnotes, alerts) to HTML."""
    md_text = md_text.replace("\r\n", "\n").replace("\r", "\n").replace("\t", "    ")
    ctx = {"code": [], "ids": set(), "fn": {"defs": {}, "order": []}}

    def save_code_block(match):
        indent = len(match.group(1))
        lang = match.group(3).strip().split()[0] if match.group(3).strip() else ""
        body = "\n".join(l[indent:] if l[:indent].strip() == "" else l.lstrip() for l in match.group(4).split("\n"))
        cls = f' class="language-{html.escape(lang)}"' if lang else ""
        label = f'<span class="code-lang">{html.escape(lang)}</span>' if lang else ""
        ctx["code"].append(f'<div class="code-block">{label}<pre><code{cls}>{html.escape(body)}</code></pre></div>')
        return f"{match.group(1)}\x01{len(ctx['code']) - 1}\x01"

    text = re.sub(r"^( *)(`{3,}|~{3,})([^\n`]*)\n(.*?)\n *\2[`~]* *$", save_code_block, md_text, flags=re.S | re.M)

    # Footnote definitions: [^id]: text (with indented continuation lines)
    def save_fn(match):
        ctx["fn"]["defs"][match.group(1)] = re.sub(r"\n {2,}", "\n", match.group(2)).strip()
        return ""
    text = re.sub(r"^\[\^([^\]]+)\]:[ \t]*(.*(?:\n {2,}.*)*)", save_fn, text, flags=re.M)

    result = _blocks(text.split("\n"), ctx)

    if ctx["fn"]["order"]:
        items = []
        for key in ctx["fn"]["order"]:
            body = _blocks(ctx["fn"]["defs"][key].split("\n"), ctx)
            back = f' <a class="fn-back" href="#fnref-{slugify(key)}" aria-label="Back to text">↩</a>'
            body = re.sub(r"</p>$", back + "</p>", body) if body.endswith("</p>") else body + back
            items.append(f'<li id="fn-{slugify(key)}">{body}</li>')
        result += f'\n<section class="footnotes" aria-label="Footnotes"><hr><ol>{"".join(items)}</ol></section>'
    return result


def build_posts():
    """Builds all posts from content/posts/ to posts/<slug>/index.html."""
    if not os.path.isdir(CONTENT_DIR):
        print(f"Content directory not found: {CONTENT_DIR}")
        return []

    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        template = f.read()

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    posts = []

    for entry in sorted(os.listdir(CONTENT_DIR)):
        entry_path = os.path.join(CONTENT_DIR, entry)
        slug = entry
        md_file = None

        if os.path.isdir(entry_path):
            index_path = os.path.join(entry_path, "index.md")
            if os.path.isfile(index_path):
                md_file = index_path
        elif entry.endswith(".md"):
            slug = entry[:-3]
            md_file = entry_path

        if not md_file:
            continue

        with open(md_file, "r", encoding="utf-8") as f:
            raw_content = f.read()

        meta, body_md = parse_frontmatter(raw_content)

        post_out_dir = os.path.join(OUTPUT_DIR, slug)

        # Skip and prune drafts
        is_draft = str(meta.get("draft", "")).strip("'\"").lower() in ("true", "yes", "1")
        if is_draft:
            print(f"Skipping draft: {slug}")
            if os.path.isdir(post_out_dir):
                shutil.rmtree(post_out_dir, ignore_errors=True)
            continue

        title = meta.get("title", slug)
        date_raw = meta.get("date", "")
        formatted_date = format_date(date_raw)
        reading_time = estimate_reading_time(body_md)
        excerpt = extract_excerpt(body_md)
        tags = meta.get("tags", [])
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.split(",") if t.strip()]

        tags_html = "".join([f'<span class="tag-pill">#{html.escape(t)}</span>' for t in tags])
        body_html = markdown_to_html(body_md)

        # Create output dir
        os.makedirs(post_out_dir, exist_ok=True)

        # Copy sibling assets (e.g. images) if entry was a directory
        if os.path.isdir(entry_path):
            for file_name in os.listdir(entry_path):
                if file_name != "index.md" and not file_name.startswith("."):
                    src_file = os.path.join(entry_path, file_name)
                    dst_file = os.path.join(post_out_dir, file_name)
                    if os.path.isfile(src_file):
                        shutil.copy2(src_file, dst_file)

        # Render template
        page_html = template
        page_html = page_html.replace("{{title}}", html.escape(title))
        page_html = page_html.replace("{{slug}}", html.escape(slug))
        page_html = page_html.replace("{{formatted_date}}", html.escape(formatted_date))
        page_html = page_html.replace("{{date}}", str(date_raw))
        page_html = page_html.replace("{{reading_time}}", html.escape(reading_time))
        page_html = page_html.replace("{{excerpt}}", html.escape(excerpt))
        page_html = page_html.replace("{{tags_html}}", tags_html)
        page_html = page_html.replace("{{content}}", body_html)

        out_file = os.path.join(post_out_dir, "index.html")
        with open(out_file, "w", encoding="utf-8") as f:
            f.write(page_html)

        print(f"Generated: posts/{slug}/index.html")

        posts.append({
            "slug": slug,
            "title": title,
            "date": date_raw,
            "formatted_date": formatted_date,
            "reading_time": reading_time,
            "tags": tags,
            "tags_html": tags_html,
            "excerpt": excerpt,
            "body_html": body_html
        })

    # Sort posts descending by date
    posts.sort(key=lambda p: str(p.get("date", "")), reverse=True)
    return posts


def post_year(date_raw):
    """Returns the four-digit year of an ISO date string, or "" if there is none."""
    m = re.match(r"^(\d{4})-\d{2}-\d{2}", str(date_raw or ""))
    return m.group(1) if m else ""


def render_pavilion(posts):
    """Renders one Scripture Pavilion row per post, in the given order."""
    return "\n".join(
        f'<li class="scroll-row"><a href="posts/{p["slug"]}/">{html.escape(p["title"])}</a>'
        f'<span class="scroll-year">{post_year(p.get("date"))}</span></li>'
        for p in posts
    )


def sync_homepage(posts, homepage_path=HOMEPAGE_PATH):
    """Refills the Scripture Pavilion list between the markers. Returns False if the markers are missing."""
    if not os.path.isfile(homepage_path):
        return False

    with open(homepage_path, "r", encoding="utf-8") as f:
        content = f.read()

    start_tag = "<!-- CHRONICLES_START -->"
    end_tag = "<!-- CHRONICLES_END -->"
    if start_tag not in content or end_tag not in content:
        return False

    pattern = re.compile(rf"{re.escape(start_tag)}[\s\S]*?{re.escape(end_tag)}")
    rows = render_pavilion(posts)
    new_content = pattern.sub(lambda _: f"{start_tag}\n{rows}\n{end_tag}", content, count=1)

    with open(homepage_path, "w", encoding="utf-8") as f:
        f.write(new_content)

    print("Scripture Pavilion synchronized with generated posts.")
    return True


def main():
    print("Building standalone articles...")
    posts = build_posts()
    sync_homepage(posts)
    print(f"Successfully processed {len(posts)} articles.")


if __name__ == "__main__":
    main()
