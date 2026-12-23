#!/usr/bin/env python3
"""Update church YouTube cards from public Atom feed; no API key required."""
import html
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime

CHANNEL = 'UCEGPmNnoyAIiBBNoBY8pVMA'
FEED = f'https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL}'
START = '<!-- AUTO_VIDEOS_START -->'
END = '<!-- AUTO_VIDEOS_END -->'
FILE = Path('index.html')

def main():
    if not FILE.exists():
        raise SystemExit('index.html not found at repository root')
    page = FILE.read_text(encoding='utf-8')
    if page.count(START) != 1 or page.count(END) != 1:
        raise SystemExit('Auto-video markers missing from index.html; upload compatible HTML first')
    request = urllib.request.Request(FEED, headers={'User-Agent': 'Mozilla/5.0 (compatible; ChurchVideoUpdater/1.0)'})
    with urllib.request.urlopen(request, timeout=30) as response:
        xml = response.read()
    root = ET.fromstring(xml)
    ns = {'atom': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015'}
    old_section = page.split(START, 1)[1].split(END, 1)[0]
    existing = set(re.findall(r'data-video-id="([\w-]{11})"', old_section))
    other_ids = set(re.findall(r'(?:watch\?v=|/vi/)([\w-]{11})', page))
    cards = old_section
    added = 0
    for entry in root.findall('atom:entry', ns):
        vid = entry.findtext('yt:videoId', default='', namespaces=ns)
        title = entry.findtext('atom:title', default='Video', namespaces=ns)
        published = entry.findtext('atom:published', default='', namespaces=ns)
        if not re.fullmatch(r'[\w-]{11}', vid) or vid in existing or vid in other_ids:
            continue
        existing.add(vid)
        try:
            date = datetime.fromisoformat(published.replace('Z', '+00:00')).strftime('%Y-%m-%d')
        except ValueError:
            date = ''
        cards += ('\n<a class="church-video-card" data-video-id="' + vid + '" href="https://www.youtube.com/watch?v=' + vid + '" target="_blank" rel="noopener noreferrer">'
                  '<img loading="lazy" alt="" src="https://i.ytimg.com/vi/' + vid + '/mqdefault.jpg">'
                  '<span>' + html.escape(title) + '</span>'
                  + ('<time class="church-video-date" datetime="' + date + '">' + date + '</time>' if date else '') + '</a>\n')
        added += 1
    if added:
        new_page = page.replace(START + old_section + END, START + cards + END, 1)
        FILE.write_text(new_page, encoding='utf-8')
    print(f'Feed checked; {added} new videos added. {len(existing)} archived in automatic section.')

if __name__ == '__main__':
    main()
