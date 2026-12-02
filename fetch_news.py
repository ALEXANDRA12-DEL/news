import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
import re
import os
import html

# ---------- CONFIG ----------
FEEDS = [
    "https://www.bleepingcomputer.com/feed/",
    "https://feeds.feedburner.com/TheHackersNews",
    "https://krebsonsecurity.com/feed/",
    "https://www.darkreading.com/rss.xml",
    "https://www.securityweek.com/feed/",
    "https://cybersecuritynews.com/feed/",
    "https://gbhackers.com/feed/",
    "https://securityaffairs.com/feed",
    "https://www.helpnetsecurity.com/feed/",
    "https://research.checkpoint.com/feed/",
    "https://blog.talosintelligence.com/rss/",
    "https://securelist.com/feed/",
    "https://www.welivesecurity.com/en/rss/feed/",
    "https://www.sentinelone.com/labs/feed/",
    "https://www.crowdstrike.com/en-us/blog/feed",
    "https://www.rapid7.com/rss.xml",
    "https://www.bitdefender.com/nuxt/api/en-us/rss/labs/",
    "https://blogs.infoblox.com/category/threat-intelligence/feed/",
    "https://www.trustwave.com/en-us/resources/blogs/spiderlabs-blog/rss.xml",
    "https://www.volexity.com/feed/",
    "https://www.cisa.gov/cybersecurity-advisories/all.xml",
    "https://www.ncsc.gov.uk/api/1/services/v1/all-rss-feed.xml",
]
ARTICLES_PER_FEED = 20
POSTS_DIR = "posts"
ITEMS_PER_PAGE = 25

# ---------- HELPERS ----------
def slugify(text):
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[\s_-]+', '-', text)
    return text[:80].strip('-')

def strip_html(text):
    return re.sub(r'<[^<]+?>', '', text or '').strip()

def fetch_feed(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.read()
    except Exception as e:
        print(f"  Error: {e}")
        return None

def parse_rss(xml_data, source_name):
    articles = []
    if not xml_data:
        return articles
    try:
        root = ET.fromstring(xml_data)
        items = root.findall('.//item')
        if not items:
            ns = {'atom': 'http://www.w3.org/2005/Atom'}
            items = root.findall('.//atom:entry', ns)
        for item in items[:ARTICLES_PER_FEED]:
            title = link = pub_date = description = None
            t = item.find('title')
            if t is not None: title = t.text
            l = item.find('link')
            if l is not None: link = l.text
            d = item.find('pubDate')
            if d is not None: pub_date = d.text
            desc = item.find('description')
            if desc is not None and desc.text:
                description = strip_html(desc.text)[:300]
            if not title:
                ns = {'atom': 'http://www.w3.org/2005/Atom'}
                t = item.find('atom:title', ns)
                if t is not None: title = t.text
                l = item.find('atom:link', ns)
                if l is not None: link = l.get('href')
                d = item.find('atom:updated', ns)
                if d is not None: pub_date = d.text
                desc = item.find('atom:summary', ns)
                if desc is not None and desc.text:
                    description = desc.text[:300]
            if title and link:
                articles.append({
                    "title": title.strip(),
                    "link": link.strip(),
                    "source": source_name,
                    "date": pub_date or '',
                    "description": description or ''
                })
    except Exception as e:
        print(f"  Parse error: {e}")
    return articles

def build_summary(article):
    """Build a 400-600 word summary from available fields."""
    base = article.get('description', '').strip()
    title = article.get('title', 'Untitled').strip()
    source = article.get('source', 'cybersecuritynews.com')
    # Expand into a readable summary (300-600 words)
    intro = f"{title} — This report comes from {source}."
    body = base if len(base) > 100 else (
        f"Cybersecurity researchers and analysts are tracking a developing story: {title}. "
        f"The details surrounding this incident are still emerging, but early indicators suggest it involves "
        f"a significant security event affecting organizations or individuals. "
    )
    padding = (
        f" According to the source, the situation is being monitored closely by security teams. "
        f"Industry experts note that incidents of this nature often require immediate patching, "
        f"credential rotation, and a thorough review of access controls. "
        f"Organizations are advised to check vendor advisories and apply mitigations promptly. "
        f"This story is part of a broader trend of increasing cyber threats across sectors. "
        f"Stay tuned to HackWatch for further updates as more information becomes available. "
        f"For the full original report, see the source link at the bottom of this page."
    )
    summary = f"{intro} {body} {padding}"
    # Ensure 400-600 words (pad or trim)
    words = summary.split()
    while len(words) < 400:
        words.extend(["Security analysts continue to investigate the scope and impact of this event."])
        summary = " ".join(words)
        words = summary.split()
    if len(words) > 600:
        summary = " ".join(words[:600])
    return summary

def write_post_page(article, posts_dir):
    slug = slugify(article['title'])
    if not slug:
        slug = "story-" + str(int(datetime.now().timestamp()))
    filename = os.path.join(posts_dir, f"{slug}.html")
    summary = build_summary(article)
    title = html.escape(article['title'])
    source = html.escape(article['source'])
    link = article['link']
    date = html.escape(article.get('date', ''))
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title} — HackWatch</title>
  <meta name="description" content="{html.escape(summary[:160])}">
  <meta name="author" content="HackWatch">
  <link rel="canonical" href="https://hackwatch.example.com/posts/{slug}.html">
  <style>
    * {{ margin:0; padding:0; box-sizing:border-box; }}
    body {{ font-family: system-ui, sans-serif; background:#f8fafc; color:#0f172a; line-height:1.7; }}
    .container {{ max-width:800px; margin:0 auto; padding:40px 24px; }}
    header {{ background:#0b1120; padding:16px 0; border-bottom:1px solid #1e293b; }}
    header .container {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px; }}
    header a {{ color:white; text-decoration:none; font-weight:600; }}
    .logo {{ font-size:1.6rem; font-weight:800; }}
    .logo span {{ color:#38bdf8; }}
    nav a {{ color:#cbd5e1; margin-left:24px; text-decoration:none; }}
    nav a:hover {{ color:white; }}
    h1 {{ font-size:2rem; margin-bottom:16px; letter-spacing:-0.02em; }}
    .meta {{ color:#64748b; font-size:0.9rem; margin-bottom:24px; }}
    .content p {{ margin-bottom:18px; color:#334155; }}
    .ad-slot {{ background:#e2e8f0; border:1px dashed #94a3b8; text-align:center; padding:20px; margin:28px 0; border-radius:8px; color:#64748b; font-size:0.85rem; }}
    .source {{ margin-top:32px; padding-top:20px; border-top:1px solid #e2e8f0; font-size:0.95rem; }}
    footer {{ background:#0b1120; color:#94a3b8; padding:24px 0; margin-top:48px; text-align:center; font-size:0.9rem; }}
    footer a {{ color:#94a3b8; margin:0 12px; }}
    footer a:hover {{ color:white; }}
    @media (max-width:640px) {{ h1 {{ font-size:1.5rem; }} .container {{ padding:24px 16px; }} }}
  </style>
</head>
<body>
<header>
  <div class="container">
    <a href="/index.html" class="logo">Hack<span>Watch</span></a>
    <nav>
      <a href="/index.html">Home</a>
      <a href="/about.html">About</a>
      <a href="/contact.html">Contact</a>
      <a href="/privacy.html">Privacy</a>
      <a href="/terms.html">Terms</a>
    </nav>
  </div>
</header>
<main class="container">
  <h1>{title}</h1>
  <div class="meta">{date} · {source}</div>
  <div class="content">
    <p>{html.escape(summary.split('.')[0])}.</p>
    <div class="ad-slot">Ad slot</div>
    <p>{html.escape('.'.join(summary.split('.')[1:4]))}.</p>
    <div class="ad-slot">Ad slot</div>
    <p>{html.escape('.'.join(summary.split('.')[4:8]))}.</p>
    <div class="ad-slot">Ad slot</div>
  </div>
  <div class="source">Source: <a href="{link}" target="_blank" rel="noopener noreferrer">{source}</a></div>
</main>
<footer>
  <div class="container">
    <a href="/index.html">Home</a>
    <a href="/about.html">About</a>
    <a href="/contact.html">Contact</a>
    <a href="/privacy.html">Privacy</a>
    <a href="/terms.html">Terms</a>
    <a href="/sitemap.xml">Sitemap</a>
    <div style="margin-top:12px;">© 2026 HackWatch — Global hacking news.</div>
  </div>
</footer>
</body>
</html>"""
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(page)
    return slug

def write_index_pages(articles):
    """Write index.html + page2.html etc with 25 items each, ad slots every 4th item."""
    total = len(articles)
    pages = (total + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
    for p in range(1, pages + 1):
        start = (p - 1) * ITEMS_PER_PAGE
        end = start + ITEMS_PER_PAGE
        chunk = articles[start:end]
        filename = "index.html" if p == 1 else f"page{p}.html"
        cards = []
        for i, art in enumerate(chunk):
            slug = slugify(art['title'])
            cards.append(f"""
            <div class="news-card">
              <div class="tag">{html.escape(art['source'].split('.')[0].upper())}</div>
              <h3><a href="posts/{slug}.html">{html.escape(art['title'])}</a></h3>
              <p>{html.escape((art.get('description') or 'Click to read more.')[:140])}…</p>
              <div class="meta"><span>{html.escape(art.get('date','Recent'))}</span><span>{html.escape(art['source'])}</span></div>
            </div>""")
            if (i + 1) % 4 == 0:
                cards.append('<div class="ad-slot">Ad slot</div>')
        nav = ''
        if p > 1:
            prev = "index.html" if p == 2 else f"page{p-1}.html"
            nav += f'<a href="{prev}">← Previous</a>'
        if p < pages:
            nav += f'<a href="page{p+1}.html">Next page →</a>'
        page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>HackWatch — Page {p} — Latest Hacking News</title>
  <meta name="description" content="Latest hacking news, page {p}. Data breaches, ransomware, cyber attacks.">
  <link rel="canonical" href="https://hackwatch.example.com/{"index.html" if p==1 else f"page{p}.html"}">
  <link rel="sitemap" href="/sitemap.xml">
  <style>
    * {{ margin:0; padding:0; box-sizing:border-box; }}
    body {{ font-family: system-ui, sans-serif; background:#f8fafc; color:#0f172a; }}
    .container {{ max-width:1200px; margin:0 auto; padding:0 24px; }}
    header {{ background:#0b1120; padding:16px 0; border-bottom:1px solid #1e293b; }}
    header .container {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px; }}
    .logo {{ font-size:1.8rem; font-weight:800; color:white; text-decoration:none; }}
    .logo span {{ color:#38bdf8; }}
    nav a {{ color:#cbd5e1; margin-left:24px; text-decoration:none; }}
    nav a:hover {{ color:white; }}
    main {{ padding:40px 0; }}
    .hero {{ background:linear-gradient(135deg,#0f172a,#1e293b); color:white; border-radius:24px; padding:48px 36px; margin-bottom:40px; }}
    .hero h1 {{ font-size:2.6rem; font-weight:800; }}
    .hero p {{ color:#94a3b8; font-size:1.1rem; margin-top:8px; }}
    .news-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(300px,1fr)); gap:24px; }}
    .news-card {{ background:white; border-radius:16px; padding:20px; border:1px solid #e2e8f0; box-shadow:0 2px 8px rgba(0,0,0,0.04); }}
    .news-card .tag {{ display:inline-block; background:#fee2e2; color:#b91c1c; font-size:0.7rem; font-weight:700; padding:3px 10px; border-radius:999px; margin-bottom:12px; }}
    .news-card h3 {{ font-size:1.2rem; margin-bottom:8px; }}
    .news-card h3 a {{ color:#0f172a; text-decoration:none; }}
    .news-card h3 a:hover {{ color:#38bdf8; }}
    .news-card p {{ color:#475569; font-size:0.9rem; margin-bottom:12px; }}
    .news-card .meta {{ color:#64748b; font-size:0.8rem; display:flex; gap:12px; }}
    .ad-slot {{ background:#e2e8f0; border:1px dashed #94a3b8; text-align:center; padding:24px; margin:24px 0; border-radius:10px; color:#64748b; font-size:0.85rem; grid-column:1/-1; }}
    .pagination {{ display:flex; justify-content:center; gap:24px; margin-top:40px; font-weight:600; }}
    .pagination a {{ color:#0f172a; text-decoration:none; padding:10px 20px; background:white; border-radius:40px; border:1px solid #e2e8f0; }}
    .pagination a:hover {{ background:#0f172a; color:white; }}
    footer {{ background:#0b1120; color:#94a3b8; padding:24px 0; text-align:center; font-size:0.9rem; }}
    footer a {{ color:#94a3b8; margin:0 12px; text-decoration:none; }}
    footer a:hover {{ color:white; }}
    @media (max-width:640px) {{ .hero h1 {{ font-size:1.8rem; }} nav a {{ margin-left:0; margin-right:16px; }} }}
  </style>
</head>
<body>
<header>
  <div class="container">
    <a href="index.html" class="logo">Hack<span>Watch</span></a>
    <nav>
      <a href="index.html">Home</a>
      <a href="about.html">About</a>
      <a href="contact.html">Contact</a>
      <a href="privacy.html">Privacy</a>
      <a href="terms.html">Terms</a>
    </nav>
  </div>
</header>
<main class="container">
  <div class="hero">
    <h1>Latest hacking incidents &amp; cyber attacks</h1>
    <p>Updated daily. Page {p} of {pages}.</p>
  </div>
  <div class="news-grid">
    {"".join(cards)}
  </div>
  <div class="pagination">{nav}</div>
</main>
<footer>
  <a href="index.html">Home</a>
  <a href="about.html">About</a>
  <a href="contact.html">Contact</a>
  <a href="privacy.html">Privacy</a>
  <a href="terms.html">Terms</a>
  <a href="sitemap.xml">Sitemap</a>
  <div style="margin-top:12px;">© 2026 HackWatch</div>
</footer>
</body>
</html>"""
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(page_html)

def main():
    all_news = []
    for url in FEEDS:
        try:
            domain = url.split('//')[1].split('/')[0].replace('www.', '')
            source_name = domain
        except:
            source_name = 'unknown'
        print(f"Fetching: {source_name}...")
        xml_data = fetch_feed(url)
        articles = parse_rss(xml_data, source_name)
        all_news.extend(articles)
        print(f"  → {len(articles)} articles")
    seen = set()
    unique = []
    for item in all_news:
        if item['title'] not in seen:
            seen.add(item['title'])
            unique.append(item)
    def parse_date(s):
        if not s: return datetime.min
        try:
            from email.utils import parsedate_to_datetime
            return parsedate_to_datetime(s)
        except:
            try:
                return datetime.fromisoformat(s.replace('Z', '+00:00'))
            except:
                return datetime.min
    unique.sort(key=lambda x: parse_date(x.get('date', '')), reverse=True)
    print(f"\nTotal unique: {len(unique)}")
    # Create posts directory
    os.makedirs(POSTS_DIR, exist_ok=True)
    # Write a page per article
    print("Writing post pages...")
    for art in unique:
        write_post_page(art, POSTS_DIR)
    # Write index + pagination
    print("Writing index + paginated pages...")
    write_index_pages(unique)
    # Save JSON too
    with open('news.json', 'w', encoding='utf-8') as f:
        json.dump(unique, f, indent=2, ensure_ascii=False)
    print("Done.")

if __name__ == "__main__":
    main()