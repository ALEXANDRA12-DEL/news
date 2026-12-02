import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

# Expanded list of cybersecurity RSS feeds
FEEDS = [
    # News sources
    "https://www.bleepingcomputer.com/feed/",
    "https://feeds.feedburner.com/TheHackersNews",
    "https://krebsonsecurity.com/feed/",
    "https://www.darkreading.com/rss.xml",
    "https://www.securityweek.com/feed/",
    "https://cybersecuritynews.com/feed/",
    "https://gbhackers.com/feed/",
    "https://securityaffairs.com/feed",
    "https://www.helpnetsecurity.com/feed/",
    # Vendor research & threat intel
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
    # Government / CERT advisories
    "https://www.cisa.gov/cybersecurity-advisories/all.xml",
    "https://www.ncsc.gov.uk/api/1/services/v1/all-rss-feed.xml",
]

# Number of articles to pull from each feed (increase for more volume)
ARTICLES_PER_FEED = 20

def fetch_feed(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.read()
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return None

def parse_rss(xml_data, source_name):
    articles = []
    if not xml_data:
        return articles
    try:
        root = ET.fromstring(xml_data)
        # Find all items (RSS 2.0) or entries (Atom)
        items = root.findall('.//item')
        if not items:
            # Try Atom namespace
            ns = {'atom': 'http://www.w3.org/2005/Atom'}
            items = root.findall('.//atom:entry', ns)
        
        for item in items[:ARTICLES_PER_FEED]:
            # Handle both RSS and Atom formats
            title = None
            link = None
            pub_date = None
            description = None
            
            # RSS format
            title_elem = item.find('title')
            if title_elem is not None:
                title = title_elem.text
            
            link_elem = item.find('link')
            if link_elem is not None:
                link = link_elem.text
            
            date_elem = item.find('pubDate')
            if date_elem is not None:
                pub_date = date_elem.text
            
            desc_elem = item.find('description')
            if desc_elem is not None and desc_elem.text:
                # Strip HTML tags from description
                import re
                description = re.sub('<[^<]+?>', '', desc_elem.text)[:200]
            
            # Atom format fallback
            if not title:
                ns = {'atom': 'http://www.w3.org/2005/Atom'}
                title_elem = item.find('atom:title', ns)
                if title_elem is not None:
                    title = title_elem.text
                link_elem = item.find('atom:link', ns)
                if link_elem is not None:
                    link = link_elem.get('href')
                date_elem = item.find('atom:updated', ns)
                if date_elem is not None:
                    pub_date = date_elem.text
                desc_elem = item.find('atom:summary', ns)
                if desc_elem is not None and desc_elem.text:
                    description = desc_elem.text[:200]
            
            if title and link:
                articles.append({
                    "title": title.strip() if title else 'No Title',
                    "link": link.strip() if link else '#',
                    "source": source_name,
                    "date": pub_date or '',
                    "description": description or ''
                })
    except Exception as e:
        print(f"Error parsing XML from {source_name}: {e}")
    return articles

def main():
    all_news = []
    
    for url in FEEDS:
        # Extract a clean source name from the URL
        try:
            domain = url.split('//')[1].split('/')[0].replace('www.', '')
            source_name = domain
        except:
            source_name = 'Unknown'
        
        print(f"Fetching: {source_name}...")
        xml_data = fetch_feed(url)
        articles = parse_rss(xml_data, source_name)
        all_news.extend(articles)
        print(f"  → Got {len(articles)} articles")
    
    # Remove duplicates by title
    seen_titles = set()
    unique_news = []
    for item in all_news:
        if item['title'] not in seen_titles:
            seen_titles.add(item['title'])
            unique_news.append(item)
    
    # Sort by date if possible (newest first)
    def parse_date(date_str):
        if not date_str:
            return datetime.min
        try:
            from email.utils import parsedate_to_datetime
            return parsedate_to_datetime(date_str)
        except:
            try:
                return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            except:
                return datetime.min
    
    unique_news.sort(key=lambda x: parse_date(x.get('date', '')), reverse=True)
    
    print(f"\nTotal unique articles collected: {len(unique_news)}")
    
    with open('news.json', 'w', encoding='utf-8') as f:
        json.dump(unique_news, f, indent=2, ensure_ascii=False)
    
    print(f"Saved {len(unique_news)} articles to news.json")

if __name__ == "__main__":
    main()