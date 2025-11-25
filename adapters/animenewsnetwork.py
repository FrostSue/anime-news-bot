import feedparser
import httpx
from bs4 import BeautifulSoup
from datetime import datetime
from typing import List
from .base import BaseAdapter, FetchedItem

class AnimeNewsNetworkAdapter(BaseAdapter):
    RSS_URL = "https://www.animenewsnetwork.com/news/rss.xml"
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
    }

    async def fetch(self) -> List[FetchedItem]:
        feed = feedparser.parse(self.RSS_URL)
        items = []
        entries_to_check = feed.entries[:5]

        async with httpx.AsyncClient(headers=self.HEADERS, timeout=15.0, follow_redirects=True) as client:
            for entry in entries_to_check:
                try:
                    response = await client.get(entry.link)
                    if response.status_code == 200:
                        parsed_item = self.parse_html(response.text, entry)
                        items.append(parsed_item)
                except Exception as e:
                    print(f"Error processing {entry.link}: {e}")
        return items

    def parse_html(self, html_content: str, rss_entry) -> FetchedItem:
        soup = BeautifulSoup(html_content, 'html.parser')
        
        main_image_url = None
        meta_image = soup.find("meta", property="og:image") or soup.find("meta", attrs={"name": "twitter:image"})
        if meta_image and meta_image.get("content"):
            main_image_url = meta_image["content"]

        for junk in soup.select('.news-footer, .discuss-link, .ad-label, .encyc-info-box, script, style, .right-column, .caption'):
            junk.decompose()

        content_div = soup.find('div', class_='meat') or soup.find('div', id='content-zone')
        content_text = ""
        found_media = []

        if content_div:
            text_parts = []
            last_element_was_media = False

            for element in content_div.find_all(['p', 'div', 'figure', 'iframe', 'img'], recursive=True):
                is_current_media = False
                
                if element.name == 'img':
                    is_current_media = True
                    src = element.get('src')
                    if src:
                        if src.startswith('/'): src = f"https://www.animenewsnetwork.com{src}"
                        if src != main_image_url: found_media.append(src)

                elif element.name in ['div', 'figure']:
                    img = element.find('img')
                    if img:
                        is_current_media = True
                        src = img.get('src')
                        if src:
                            if src.startswith('/'): src = f"https://www.animenewsnetwork.com{src}"
                            if src != main_image_url: found_media.append(src)
                
                elif element.name == 'iframe':
                    is_current_media = True
                    src = element.get('src', '')
                    if 'youtube' in src or 'dailymotion' in src:
                        found_media.append(src)

                if element.name == 'p':
                    text = element.get_text(separator=" ", strip=True)
                    text = " ".join(text.split())
                    
                    if len(text) < 10: 
                        last_element_was_media = False
                        continue
                    if "Image via" in text: continue
                    if "©" in text: continue
                    if text.startswith("Source:"): continue
                    if " as " in text and len(text) < 150: continue
                    if last_element_was_media and len(text) < 100:
                        last_element_was_media = False
                        continue

                    text_parts.append(text)
                    last_element_was_media = False

                if is_current_media:
                    last_element_was_media = True

            content_text = "\n\n".join(text_parts)
        
        if not content_text:
            content_text = rss_entry.description

        return FetchedItem(
            title=rss_entry.title,
            url=rss_entry.link,
            content=content_text,
            external_id=rss_entry.id if 'id' in rss_entry else rss_entry.link,
            image_url=main_image_url,
            media_list=found_media,
            has_video=len(found_media) > 0,
            publish_date=datetime.now()
        )