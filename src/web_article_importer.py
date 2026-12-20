# src/web_article_importer.py
"""General Web Article ("Reader View") URL extractor for ReadAloud.

Fetches any standard web article, blog post, news story, or documentation URL,
strips navigation, cookie banners, sidebars, comments, and scripts, and extracts
clean, speech-ready prose into ReadAloud tabs without requiring external browser
dependencies.
"""

from __future__ import annotations

import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import Callable, Optional

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    requests = None
    REQUESTS_AVAILABLE = False

try:
    from bs4 import BeautifulSoup, Comment, NavigableString, Tag
    BS4_AVAILABLE = True
except ImportError:
    BeautifulSoup = None
    Comment = None
    NavigableString = None
    Tag = None
    BS4_AVAILABLE = False

from .wikipedia_importer import DEFAULT_USER_AGENT

_UNWANTED_TAGS = {
    "script",
    "style",
    "noscript",
    "template",
    "svg",
    "canvas",
    "iframe",
    "nav",
    "footer",
    "aside",
    "form",
    "button",
    "select",
    "option",
    "textarea",
    "dialog",
    "object",
    "embed",
    "audio",
    "video",
    "source",
    "track",
    "map",
    "area",
}

_NEGATIVE_ATTR_RE = re.compile(
    r"(?:^|[\s_-])("
    r"nav|navbar|navigation|menu|menubar|breadcrumb|breadcrumbs|sidebar|side-bar|"
    r"footer|site-footer|header-nav|masthead|toolbar|cookie|cookies|consent|gdpr|"
    r"banner|popup|modal|newsletter|subscribe|subscription|signup|sign-up|login|"
    r"paywall|promo|promotion|sponsor|sponsored|advert|advertisement|ad-slot|adbox|"
    r"share|sharing|social|social-links|comment|comments|disqus|related|recommended|"
    r"more-stories|read-more|outbrain|taboola|pagination|pager|tag-list|author-bio"
    r")(?:$|[\s_-])",
    re.IGNORECASE,
)

_POSITIVE_ATTR_RE = re.compile(
    r"(?:^|[\s_-])("
    r"article|article-body|article-content|post|post-content|post-body|entry|"
    r"entry-content|story|story-body|story-content|main-content|page-content|"
    r"markdown|markdown-body|prose|blog-post|content-body|reader|doc-content"
    r")(?:$|[\s_-])",
    re.IGNORECASE,
)

_NOISE_ROLES = {
    "navigation",
    "banner",
    "contentinfo",
    "complementary",
    "search",
    "menubar",
    "menu",
    "dialog",
    "alertdialog",
}


class WebArticle:
    """Represents clean prose extracted from a general web page URL."""

    def __init__(self, title: str, text: str, url: str, site_name: str = ""):
        self.title = title
        self.text = text
        self.url = url
        self.site_name = site_name
        self.related_topics: list[str] = []

    def __repr__(self) -> str:
        return f"<WebArticle title={self.title!r} url={self.url!r} text_len={len(self.text)}>"


def is_wikipedia_url(input_str: str) -> bool:
    """Returns True if `input_str` is an HTTP(S) URL pointing to a wikipedia.org domain."""
    raw = (input_str or "").strip()
    if not (raw.startswith("http://") or raw.startswith("https://")):
        return False
    try:
        parsed = urllib.parse.urlparse(raw)
    except Exception:
        return False
    host = (parsed.hostname or "").lower()
    return host == "wikipedia.org" or host.endswith(".wikipedia.org")


def is_generic_web_url(input_str: str) -> bool:
    """Returns True if `input_str` is a non-Wikipedia HTTP(S) web URL."""
    raw = (input_str or "").strip()
    if not (raw.startswith("http://") or raw.startswith("https://")):
        return False
    if is_wikipedia_url(raw):
        return False
    try:
        parsed = urllib.parse.urlparse(raw)
    except Exception:
        return False
    return bool(parsed.scheme in ("http", "https") and parsed.netloc and "." in parsed.netloc)


def normalize_web_url(input_str: str) -> str:
    """Validates and normalizes a user-supplied web URL (auto-prepending https:// for www.*)."""
    raw = (input_str or "").strip()
    if not raw:
        raise ValueError("Please enter a web article URL to import.")

    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", raw):
        if raw.startswith("www.") or re.match(r"^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/", raw):
            raw = f"https://{raw}"
        else:
            raise ValueError(
                "Please enter a valid http:// or https:// web URL (for example, https://example.com/article)."
            )

    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        raise ValueError("Only http:// and https:// web article URLs are supported.")

    # Strip fragment anchor (#section) for network request while preserving query params
    clean_parsed = parsed._replace(fragment="")
    return urllib.parse.urlunparse(clean_parsed)


def _derive_fallback_title_from_url(url: str) -> str:
    if not url:
        return "Web Article"
    try:
        parsed = urllib.parse.urlparse(url)
        segments = [seg for seg in (parsed.path or "").split("/") if seg]
        if segments:
            slug = urllib.parse.unquote(segments[-1])
            slug = re.sub(r"\.[a-zA-Z0-9]{2,5}$", "", slug)
            slug = re.sub(r"[-_]+", " ", slug).strip()
            if slug and len(slug) >= 3:
                return slug.title() if slug.islower() else slug
        if parsed.hostname:
            return parsed.hostname
    except Exception:
        pass
    return "Web Article"


def _clean_article_title(raw_title: str, site_name: str = "") -> str:
    title = html.unescape(re.sub(r"\s+", " ", (raw_title or "")).strip())
    if not title:
        return ""
    if site_name:
        sn = re.escape(site_name.strip())
        title = re.sub(rf"\s*(?:\||—|–|-|:)\s*{sn}\s*$", "", title, flags=re.IGNORECASE).strip()
    # Also strip trailing ' | Domain/Brand' when main title part is sufficiently descriptive
    for sep in (" | ", " — ", " – "):
        if sep in title:
            left, right = title.rsplit(sep, 1)
            if len(left.strip()) >= 12 and len(right.strip()) <= 36:
                title = left.strip()
                break
    return title


def _extract_json_ld_metadata(html_text: str) -> tuple[str, str]:
    """Extracts (headline, articleBody) from JSON-LD scripts if present."""
    headline = ""
    article_body = ""
    for m in re.finditer(
        r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html_text,
        flags=re.IGNORECASE | re.DOTALL,
    ):
        raw_json = html.unescape(m.group(1).strip())
        if not raw_json:
            continue
        try:
            payload = json.loads(raw_json)
        except Exception:
            continue

        stack = [payload]
        while stack:
            item = stack.pop(0)
            if isinstance(item, list):
                stack.extend(item)
            elif isinstance(item, dict):
                if not headline:
                    cand_h = item.get("headline") or item.get("name")
                    if isinstance(cand_h, str) and cand_h.strip():
                        t_val = str(item.get("@type") or "").lower()
                        if any(k in t_val for k in ("article", "news", "blog", "posting", "tech", "webpage")):
                            headline = cand_h.strip()
                if not article_body:
                    cand_b = item.get("articleBody")
                    if isinstance(cand_b, str) and len(cand_b.strip()) >= 80:
                        article_body = cand_b.strip()
                if "@graph" in item and isinstance(item["@graph"], list):
                    stack.extend(item["@graph"])
    return headline, article_body


def _format_bs4_table_to_markdown(table_tag) -> str:
    rows = table_tag.find_all("tr")
    if not rows:
        return ""
    matrix = []
    max_cols = 0
    for tr in rows:
        cells = tr.find_all(["th", "td"])
        if not cells:
            continue
        vals = [re.sub(r"\s+", " ", c.get_text(" ", strip=True)) for c in cells]
        if any(vals):
            max_cols = max(max_cols, len(vals))
            matrix.append(vals)
    if not matrix or max_cols == 0:
        return ""
    lines = []
    for idx, row in enumerate(matrix):
        padded = row + [""] * (max_cols - len(row))
        lines.append("| " + " | ".join(padded) + " |")
        if idx == 0:
            lines.append("| " + " | ".join(["---"] * max_cols) + " |")
    return "\n".join(lines)


def _link_density_of_bs4_node(node) -> float:
    total_text = node.get_text(" ", strip=True)
    if not total_text:
        return 1.0
    link_chars = sum(len(a.get_text(" ", strip=True)) for a in node.find_all("a"))
    return float(link_chars) / float(max(1, len(total_text)))


def _score_bs4_candidate(node) -> float:
    tag_name = (node.name or "").lower()
    score = 0.0
    if tag_name == "article":
        score += 45.0
    elif tag_name == "main":
        score += 30.0
    elif tag_name == "section":
        score += 10.0

    attr_blob = " ".join([
        str(node.get("id") or ""),
        " ".join(node.get("class") or []) if isinstance(node.get("class"), list) else str(node.get("class") or ""),
        str(node.get("itemprop") or ""),
        str(node.get("role") or ""),
    ])
    if "articlebody" in attr_blob.lower():
        score += 60.0
    if _POSITIVE_ATTR_RE.search(attr_blob):
        score += 28.0
    if _NEGATIVE_ATTR_RE.search(attr_blob):
        score -= 40.0

    paragraphs = node.find_all(["p", "blockquote", "pre", "li"])
    prose_chars = 0
    comma_bonus = 0
    for p in paragraphs:
        txt = p.get_text(" ", strip=True)
        if len(txt) >= 25:
            prose_chars += len(txt)
            comma_bonus += min(6, txt.count(",")) * 3

    if prose_chars == 0:
        raw_txt = node.get_text(" ", strip=True)
        prose_chars = len(raw_txt) * 0.35

    score += (prose_chars / 25.0) + comma_bonus
    ld = _link_density_of_bs4_node(node)
    if ld > 0.45:
        score *= max(0.1, 1.0 - ld)
    elif ld > 0.25:
        score *= 0.8
    return score


def _extract_with_bs4(html_text: str, source_url: str = "") -> WebArticle:
    soup = BeautifulSoup(html_text, "html.parser")

    # Extract meta titles & site name before pruning
    site_name = ""
    og_site = soup.find("meta", attrs={"property": "og:site_name"})
    if og_site and og_site.get("content"):
        site_name = str(og_site["content"]).strip()

    meta_title = ""
    for attr_key, attr_val in (
        ("property", "og:title"),
        ("name", "twitter:title"),
        ("name", "title"),
    ):
        m_tag = soup.find("meta", attrs={attr_key: attr_val})
        if m_tag and m_tag.get("content") and str(m_tag["content"]).strip():
            meta_title = str(m_tag["content"]).strip()
            break

    ld_headline, ld_body = _extract_json_ld_metadata(html_text)
    doc_title_tag = soup.title.get_text(" ", strip=True) if soup.title else ""

    # Remove comments and non-prose elements
    if Comment is not None:
        for c in soup.find_all(string=lambda s: isinstance(s, Comment)):
            c.extract()

    for tag in list(soup.find_all(list(_UNWANTED_TAGS))):
        tag.decompose()

    # Remove hidden & noisy boilerplate blocks
    for el in list(soup.find_all(True)):
        if el.attrs is None:
            continue
        tname = (el.name or "").lower()
        if tname in ("html", "body", "main", "article"):
            continue

        if el.has_attr("hidden") or str(el.get("aria-hidden") or "").lower() == "true":
            el.decompose()
            continue

        style_str = str(el.get("style") or "").lower().replace(" ", "")
        if "display:none" in style_str or "visibility:hidden" in style_str:
            el.decompose()
            continue

        role_str = str(el.get("role") or "").strip().lower()
        if role_str in _NOISE_ROLES:
            el.decompose()
            continue

        attr_str = " ".join([
            str(el.get("id") or ""),
            " ".join(el.get("class") or []) if isinstance(el.get("class"), list) else str(el.get("class") or ""),
        ]).strip()
        if attr_str and _NEGATIVE_ATTR_RE.search(attr_str) and not _POSITIVE_ATTR_RE.search(attr_str):
            # Guard against accidentally dropping a wrapper that holds the sole <article> or <main>
            if el.find(["article", "main"]) is None:
                el.decompose()

    body_root = soup.body or soup

    # Determine primary H1 heading if present
    h1_title = ""
    first_h1 = body_root.find("h1")
    if first_h1:
        h1_title = re.sub(r"\s+", " ", first_h1.get_text(" ", strip=True)).strip()

    chosen_title = (
        _clean_article_title(meta_title, site_name)
        or _clean_article_title(ld_headline, site_name)
        or _clean_article_title(h1_title, site_name)
        or _clean_article_title(doc_title_tag, site_name)
        or _derive_fallback_title_from_url(source_url)
    )

    # Score candidate prose containers
    candidates = []
    for cand in body_root.find_all(["article", "main", "section", "div"]):
        txt = cand.get_text(" ", strip=True)
        if len(txt) < 80:
            continue
        candidates.append((_score_bs4_candidate(cand), cand))

    if candidates:
        candidates.sort(key=lambda pair: pair[0], reverse=True)
        best_root = candidates[0][1]
    else:
        best_root = body_root

    # Extract structured blocks without duplicating nested children
    blocks: list[str] = []
    seen_norm: set[str] = set()
    block_tags = ("h1", "h2", "h3", "h4", "h5", "h6", "p", "blockquote", "pre", "li", "table")

    for node in best_root.find_all(block_tags):
        # Skip block elements nested inside another block element (e.g. <p> inside <li> or <td> inside <table>)
        parent = node.parent
        nested_in_block = False
        while parent is not None and parent is not best_root:
            pname = (getattr(parent, "name", "") or "").lower()
            if pname in ("table", "blockquote", "pre", "li", "p"):
                nested_in_block = True
                break
            parent = parent.parent
        if nested_in_block:
            continue

        nname = (node.name or "").lower()
        if nname == "table":
            if _link_density_of_bs4_node(node) > 0.65:
                continue
            md_tbl = _format_bs4_table_to_markdown(node)
            if md_tbl:
                blocks.append(md_tbl)
            continue

        if nname == "pre":
            code_txt = node.get_text("\n", strip=True)
            if code_txt:
                blocks.append(code_txt)
            continue

        txt = re.sub(r"\s+", " ", node.get_text(" ", strip=True)).strip()
        if not txt:
            continue

        # Skip short link-only menu items
        if nname == "li" and len(txt) < 60 and _link_density_of_bs4_node(node) > 0.8:
            continue

        # Avoid repeating the main title verbatim at the very start if already used as the tab title
        if not blocks and nname == "h1" and txt.lower() == chosen_title.lower():
            continue

        norm_key = txt.lower()
        if len(norm_key) >= 40 and norm_key in seen_norm:
            continue
        seen_norm.add(norm_key)
        blocks.append(txt)

    extracted_text = "\n\n".join(blocks).strip()

    # Fallback for div-only articles with no <p> tags
    if len(extracted_text) < 80:
        raw_lines = [
            re.sub(r"[ \t]+", " ", ln).strip()
            for ln in best_root.get_text("\n").splitlines()
        ]
        filtered = [ln for ln in raw_lines if ln and ln.lower() != chosen_title.lower()]
        div_text = "\n\n".join(filtered).strip()
        if len(div_text) > len(extracted_text):
            extracted_text = div_text

    if len(extracted_text) < 80 and ld_body:
        extracted_text = ld_body

    return WebArticle(
        title=chosen_title,
        text=extracted_text,
        url=source_url,
        site_name=site_name,
    )


class _StdlibReaderViewParser(HTMLParser):
    """Pure-stdlib HTMLParser fallback when BeautifulSoup is unavailable."""

    def __init__(self):
        super().__init__()
        self._skip_depth = 0
        self._in_title = False
        self._in_h1 = False
        self.doc_title_parts: list[str] = []
        self.h1_parts: list[str] = []
        self.meta_title = ""
        self.site_name = ""
        self._blocks: list[str] = []
        self._cur_parts: list[str] = []

    def _flush_block(self):
        if not self._cur_parts:
            return
        txt = html.unescape(re.sub(r"\s+", " ", "".join(self._cur_parts)).strip())
        self._cur_parts = []
        if txt:
            self._blocks.append(txt)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]):
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if t == "meta":
            prop = attr_map.get("property", "").lower()
            name = attr_map.get("name", "").lower()
            content = attr_map.get("content", "").strip()
            if content:
                if prop == "og:site_name" and not self.site_name:
                    self.site_name = content
                elif (prop == "og:title" or name in ("twitter:title", "title")) and not self.meta_title:
                    self.meta_title = content
            return

        if self._skip_depth > 0:
            self._skip_depth += 1
            return

        attr_blob = f"{attr_map.get('id', '')} {attr_map.get('class', '')}"
        role = attr_map.get("role", "").lower()
        is_hidden = "hidden" in attr_map or attr_map.get("aria-hidden", "").lower() == "true"
        is_noisy = (
            t in _UNWANTED_TAGS
            or role in _NOISE_ROLES
            or is_hidden
            or (
                t not in ("html", "body", "main", "article")
                and bool(_NEGATIVE_ATTR_RE.search(attr_blob))
                and not bool(_POSITIVE_ATTR_RE.search(attr_blob))
            )
        )
        if is_noisy:
            self._skip_depth = 1
            return

        if t == "title":
            self._in_title = True
        elif t == "h1":
            self._flush_block()
            self._in_h1 = True
        elif t in ("p", "div", "section", "article", "blockquote", "pre", "li", "h2", "h3", "h4", "h5", "h6", "tr"):
            self._flush_block()
        elif t == "br":
            self._cur_parts.append(" ")

    def handle_endtag(self, tag: str):
        t = tag.lower()
        if self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if t == "title":
            self._in_title = False
        elif t == "h1":
            self._in_h1 = False
            self._flush_block()
        elif t in ("p", "div", "section", "article", "blockquote", "pre", "li", "h2", "h3", "h4", "h5", "h6", "tr"):
            self._flush_block()

    def handle_data(self, data: str):
        if self._skip_depth > 0:
            return
        if self._in_title:
            self.doc_title_parts.append(data)
            return
        if self._in_h1:
            self.h1_parts.append(data)
        self._cur_parts.append(data)


def _extract_with_stdlib(html_text: str, source_url: str = "") -> WebArticle:
    parser = _StdlibReaderViewParser()
    parser.feed(html_text)
    parser._flush_block()

    ld_headline, ld_body = _extract_json_ld_metadata(html_text)
    h1_str = re.sub(r"\s+", " ", "".join(parser.h1_parts)).strip()
    doc_t = re.sub(r"\s+", " ", "".join(parser.doc_title_parts)).strip()

    chosen_title = (
        _clean_article_title(parser.meta_title, parser.site_name)
        or _clean_article_title(ld_headline, parser.site_name)
        or _clean_article_title(h1_str, parser.site_name)
        or _clean_article_title(doc_t, parser.site_name)
        or _derive_fallback_title_from_url(source_url)
    )

    blocks = [b for b in parser._blocks if b.lower() != chosen_title.lower()]
    text = "\n\n".join(blocks).strip()
    if len(text) < 80 and ld_body:
        text = ld_body

    return WebArticle(
        title=chosen_title,
        text=text,
        url=source_url,
        site_name=parser.site_name,
    )


def extract_web_article_from_html(html_text: str, source_url: str = "") -> WebArticle:
    """Extracts clean article title and readable prose from raw HTML."""
    if not html_text or not html_text.strip():
        raise ValueError("The web page returned an empty response.")

    if BS4_AVAILABLE and BeautifulSoup is not None:
        article = _extract_with_bs4(html_text, source_url=source_url)
    else:
        article = _extract_with_stdlib(html_text, source_url=source_url)

    lower_txt = article.text.lower()
    if len(article.text.strip()) < 160 and any(
        gate in lower_txt
        for gate in (
            "verify you are human",
            "enable javascript and cookies to continue",
            "checking your browser before accessing",
            "please complete the security check",
        )
    ):
        raise ValueError(
            "This website requires interactive human verification or JavaScript login in a web browser. "
            "Please copy and paste the article text directly into ReadAloud."
        )

    if not article.text.strip():
        raise ValueError(
            "No readable article text could be extracted from this URL. "
            "The page may require JavaScript rendering or sign-in."
        )

    return article


def _download_web_html(url: str, timeout: int = 15) -> tuple[str, str]:
    """Downloads HTML from `url` and returns `(html_string, final_url)`."""
    headers = {
        "User-Agent": DEFAULT_USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    if REQUESTS_AVAILABLE and requests is not None:
        try:
            resp = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
        except Exception as exc:
            raise ConnectionError(f"Network error connecting to '{url}': {exc}") from exc

        if resp.status_code in (401, 403):
            raise ValueError(
                f"Access denied by website (HTTP {resp.status_code}). "
                "If this page is behind a login or bot check, copy and paste its text into ReadAloud."
            )
        if resp.status_code == 404:
            raise ValueError(f"Web page not found (HTTP 404): {url}")
        if resp.status_code >= 400:
            raise ConnectionError(f"Website returned HTTP {resp.status_code} for '{url}'.")

        content_type = (resp.headers.get("Content-Type") or "").lower()
        if any(binary_ct in content_type for binary_ct in ("application/pdf", "image/", "audio/", "video/", "application/zip")):
            raise ValueError(
                f"The URL points to a '{content_type.split(';')[0]}' file rather than a web page. "
                "Download the file locally and drag it into ReadAloud."
            )

        if not resp.encoding or resp.encoding.lower() == "iso-8859-1":
            resp.encoding = resp.apparent_encoding or "utf-8"
        return resp.text, str(resp.url or url)

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            final_url = resp.geturl() or url
            content_type = (resp.headers.get("Content-Type") or "").lower()
            if any(binary_ct in content_type for binary_ct in ("application/pdf", "image/", "audio/", "video/", "application/zip")):
                raise ValueError(
                    f"The URL points to a '{content_type.split(';')[0]}' file rather than a web page."
                )
            charset = resp.headers.get_content_charset() or "utf-8"
            raw_bytes = resp.read()
            try:
                html_str = raw_bytes.decode(charset, errors="replace")
            except LookupError:
                html_str = raw_bytes.decode("utf-8", errors="replace")
            return html_str, final_url
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise ValueError(
                f"Access denied by website (HTTP {exc.code}). "
                "If this page is behind a login or bot check, copy and paste its text into ReadAloud."
            ) from exc
        if exc.code == 404:
            raise ValueError(f"Web page not found (HTTP 404): {url}") from exc
        raise ConnectionError(f"Website returned HTTP {exc.code} for '{url}'.") from exc
    except urllib.error.URLError as exc:
        raise ConnectionError(f"Network error connecting to '{url}': {exc.reason}") from exc


def fetch_web_article(
    url: str,
    timeout: int = 15,
    progress_callback: Optional[Callable[[str, int, int], None]] = None,
    is_cancelled: Optional[Callable[[], bool]] = None,
) -> WebArticle:
    """Fetches a web URL and extracts its primary readable article title and prose."""
    normalized_url = normalize_web_url(url)
    if is_cancelled and is_cancelled():
        raise InterruptedError("Import cancelled.")

    host = urllib.parse.urlparse(normalized_url).hostname or normalized_url
    if progress_callback:
        progress_callback(f"Connecting to {host}…", 0, 1)

    html_str, final_url = _download_web_html(normalized_url, timeout=timeout)
    if is_cancelled and is_cancelled():
        raise InterruptedError("Import cancelled.")

    if progress_callback:
        progress_callback(f"Extracting readable article text from {host}…", 1, 1)

    return extract_web_article_from_html(html_str, source_url=final_url)
