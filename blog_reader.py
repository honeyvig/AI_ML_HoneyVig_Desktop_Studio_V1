from __future__ import annotations

import html
import re
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

DEFAULT_BLOG = "https://ai-ml-honeyvig.blogspot.com/"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; HoneyVigDesktopStudio/1.0; +https://ai-ml-honeyvig.blogspot.com/)"}


@dataclass
class BlogPost:
    title: str
    url: str
    content: str
    published: str = ""
    post_id: str = ""

    @property
    def display(self) -> str:
        date_part = f" [{self.published[:10]}]" if self.published else ""
        return f"{self.title}{date_part}"


def normalize_blog_url(url: str) -> str:
    url = (url or DEFAULT_BLOG).strip()
    if not url:
        return DEFAULT_BLOG
    if not urlparse(url).scheme:
        url = "https://" + url
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Enter a valid blog URL starting with https://")
    return f"{parsed.scheme}://{parsed.netloc}/"


def _clean_html(markup: str) -> str:
    soup = BeautifulSoup(markup or "", "html.parser")
    for node in soup(["script", "style", "noscript", "iframe", "svg"]):
        node.decompose()
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for block in soup.find_all(["p", "div", "h1", "h2", "h3", "h4", "li", "blockquote"]):
        block.append("\n")
    text = html.unescape(soup.get_text(" "))
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _json_text(obj, key: str, default: str = "") -> str:
    value = obj.get(key, default) if isinstance(obj, dict) else default
    if isinstance(value, dict):
        return str(value.get("$t", default))
    return str(value or default)


def fetch_all_posts(blog_url: str = DEFAULT_BLOG, page_size: int = 150, max_posts: int = 5000) -> List[BlogPost]:
    """Fetch Blogger posts through its public Atom JSON feed, paging until exhausted."""
    base = normalize_blog_url(blog_url)
    posts: List[BlogPost] = []
    seen = set()
    start = 1
    session = requests.Session()
    session.headers.update(HEADERS)

    while start <= max_posts:
        feed_url = f"{base}feeds/posts/default?alt=json&max-results={page_size}&start-index={start}"
        response = session.get(feed_url, timeout=30)
        response.raise_for_status()
        payload = response.json()
        entries = payload.get("feed", {}).get("entry", []) or []
        if not entries:
            break
        for entry in entries:
            title = _json_text(entry, "title", "Untitled post").strip()
            content = _clean_html(_json_text(entry, "content") or _json_text(entry, "summary"))
            links = entry.get("link", []) or []
            post_url = ""
            for link in links:
                if link.get("rel") == "alternate" and link.get("href"):
                    post_url = link["href"]
                    break
            post_id = _json_text(entry, "id")
            if not post_url:
                continue
            identity = post_id or post_url
            if identity in seen:
                continue
            seen.add(identity)
            published = _json_text(entry, "published") or _json_text(entry, "updated")
            if published:
                published = published[:10]
            posts.append(BlogPost(title=title, url=post_url, content=content, published=published, post_id=post_id))
            if len(posts) >= max_posts:
                break
        if len(entries) < page_size or len(posts) >= max_posts:
            break
        start += len(entries)
    return posts


def load_post_url(url: str) -> BlogPost:
    """Load a public Blogger article URL and extract its readable post body."""
    target = (url or "").strip()
    parsed = urlparse(target)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Enter a full article URL beginning with https://")
    if "blogspot." not in parsed.netloc and "blogger.com" not in parsed.netloc:
        raise ValueError("For safety, this loader currently accepts Blogger / Blogspot article URLs only.")
    response = requests.get(target, headers=HEADERS, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    title_node = soup.select_one("h1.post-title, h1.entry-title, h1") or soup.find("title")
    title = title_node.get_text(" ", strip=True) if title_node else "Imported article"
    body = soup.select_one(".post-body, .entry-content, article, main")
    if body is None:
        body = soup.body or soup
    content = _clean_html(str(body))
    # Remove common Blogger navigation fragments if a broad fallback was used.
    content = re.sub(r"(?im)^\s*(older posts|newer posts|home)\s*$", "", content)
    content = re.sub(r"\n{3,}", "\n\n", content).strip()
    if len(content) < 80:
        raise ValueError("The page loaded, but its article text could not be extracted. Try refreshing the blog post list instead.")
    published_node = soup.select_one('meta[property="article:published_time"], time[datetime]')
    published = ""
    if published_node:
        published = published_node.get("content") or published_node.get("datetime") or ""
    return BlogPost(title=title, url=target, content=content, published=published[:10])
