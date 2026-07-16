import time
import urllib.request
import os
from urllib.parse import urljoin

def download_image(url: str, dest_dir: str) -> str:
    try:
        os.makedirs(dest_dir, exist_ok=True)
        filename = url.split('/')[-1].split('?')[0]
        if not filename.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
            filename = f"img_{int(time.time() * 1000)}.png"
        dest_path = os.path.join(dest_dir, filename)
        
        # Add User-Agent header to avoid bot blockers
        opener = urllib.request.build_opener()
        opener.addheaders = [('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')]
        urllib.request.install_opener(opener)
        
        urllib.request.urlretrieve(url, dest_path)
        return dest_path
    except Exception as e:
        print(f"Error downloading image {url}: {e}")
        return None

def scrape_paluch(page) -> list[dict]:
    results = []
    urls = [
        "https://napaluchu.waw.pl/zwierzeta/do-adopcji/rasa-europejska/gatunek-kot/plec-samica/?max_wiek-liczba=2&max_waga_liczba=3",
        "https://napaluchu.waw.pl/znalezione-zwierzeta/koty/"
    ]
    
    for url in urls:
        try:
            page.goto(url)
            page.wait_for_timeout(3000)
            
            # Locate animal cards
            cards = page.query_selector_all(".animal-card, .pet-card, a.card, .animal-list-item")
            # Fallback to links containing 'zwierze' or specific structures
            if not cards:
                cards = page.query_selector_all("a[href*='/zwierze/'], a[href*='/znalezione-zwierzeta/']")
            
            for index, card in enumerate(cards[:15]):
                href = card.get_attribute("href")
                if not href:
                    # check if card is not a link itself
                    a_elem = card.query_selector("a")
                    if a_elem:
                        href = a_elem.get_attribute("href")
                if not href:
                    continue
                if not href.startswith("http"):
                    href = urljoin(url, href)
                
                # Extract unique ID from URL
                ext_id = href.rstrip('/').split('/')[-1]
                
                # Extract text description or title
                text = card.inner_text() or ""
                
                # Find images in the card
                img_elements = card.query_selector_all("img")
                image_urls = []
                for img in img_elements:
                    src = img.get_attribute("src")
                    if src and not src.startswith("data:"):
                        if not src.startswith("http"):
                            src = urljoin(url, src)
                        image_urls.append(src)
                
                results.append({
                    "source": "paluch",
                    "external_id": ext_id,
                    "url": href,
                    "text": text,
                    "image_urls": image_urls
                })
        except Exception as e:
            print(f"Error scraping Paluch URL {url}: {e}")
    return results

def scrape_psi_aniol(page) -> list[dict]:
    results = []
    url = "https://www.psianiol.org.pl/adopcje/koty/?sex=f&size=&age=2&status="
    try:
        page.goto(url)
        page.wait_for_timeout(3000)
        
        links = page.query_selector_all("a[href*='/adopcje/'], a[href*='/kot/']")
        for index, link in enumerate(links[:15]):
            href = link.get_attribute("href")
            if not href:
                continue
            if not href.startswith("http"):
                href = urljoin(url, href)
            
            ext_id = href.rstrip('/').split('/')[-1]
            text = link.inner_text() or ""
            
            # Find image
            img = link.query_selector("img")
            image_urls = []
            if img:
                src = img.get_attribute("src")
                if src:
                    if not src.startswith("http"):
                        src = urljoin(url, src)
                    image_urls.append(src)
                    
            results.append({
                "source": "psianiol",
                "external_id": ext_id,
                "url": href,
                "text": text,
                "image_urls": image_urls
            })
    except Exception as e:
        print(f"Error scraping Psi Aniol: {e}")
    return results

def scrape_puszatek(page) -> list[dict]:
    results = []
    url = "https://puszatek.pl/pets.html?type=CAT&gender=FEMALE&location=241"
    try:
        page.goto(url)
        page.wait_for_timeout(3000)
        
        cards = page.query_selector_all(".pet-box, .animal-box, a[href*='/pet/'], a[href*='/zwierze/']")
        for index, card in enumerate(cards[:15]):
            href = card.get_attribute("href")
            if not href:
                # Try to find a inside the card
                a_elem = card.query_selector("a")
                if a_elem:
                    href = a_elem.get_attribute("href")
            if not href:
                continue
            if not href.startswith("http"):
                href = urljoin(url, href)
                
            ext_id = href.rstrip('/').split('/')[-1]
            text = card.inner_text() or ""
            
            img = card.query_selector("img")
            image_urls = []
            if img:
                src = img.get_attribute("src")
                if src:
                    if not src.startswith("http"):
                        src = urljoin(url, src)
                    image_urls.append(src)
                    
            results.append({
                "source": "puszatek",
                "external_id": ext_id,
                "url": href,
                "text": text,
                "image_urls": image_urls
            })
    except Exception as e:
        print(f"Error scraping Puszatek: {e}")
    return results

def scrape_general_web_shelter(page, url: str, source_name: str) -> list[dict]:
    results = []
    try:
        page.goto(url)
        page.wait_for_timeout(3000)
        
        # Extract all images and links from the page
        links = page.query_selector_all("a")
        for idx, link in enumerate(links[:30]):
            href = link.get_attribute("href")
            if not href or len(href) < 5:
                continue
            if not href.startswith("http"):
                href = urljoin(url, href)
            
            text = link.inner_text() or ""
            # Check if link is related to adopt/cats/details
            if any(k in href.lower() for k in ["kot", "cat", "adopcj", "zwierz", "pet"]):
                img = link.query_selector("img")
                image_urls = []
                if img:
                    src = img.get_attribute("src")
                    if src:
                        if not src.startswith("http"):
                            src = urljoin(url, src)
                        image_urls.append(src)
                
                ext_id = href.rstrip('/').split('/')[-1]
                if not ext_id:
                    ext_id = str(idx)
                    
                results.append({
                    "source": source_name,
                    "external_id": ext_id,
                    "url": href,
                    "text": text,
                    "image_urls": image_urls
                })
    except Exception as e:
        print(f"Error scraping {source_name}: {e}")
    return results
