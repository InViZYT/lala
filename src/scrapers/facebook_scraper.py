import os
import json
import hashlib
from dotenv import load_dotenv

load_dotenv()

SESSION_PATH = "fb_session.json"

def fb_login(page) -> bool:
    # Try to load session cookies
    if os.path.exists(SESSION_PATH):
        try:
            with open(SESSION_PATH, 'r') as f:
                cookies = json.load(f)
                page.context.add_cookies(cookies)
            print("Loaded Facebook session cookies.")
            return True
        except Exception as e:
            print(f"Failed to restore cookies: {e}")

    email = os.getenv("FB_EMAIL")
    password = os.getenv("FB_PASSWORD")
    if not email or not password:
        print("Facebook credentials not configured. Will attempt public access.")
        return False

    try:
        page.goto("https://www.facebook.com")
        page.wait_for_timeout(3000)
        
        # Accept cookies prompt if present
        cookie_btn = page.query_selector("button[data-testid='cookie-policy-manage-dialog-accept-button'], button[data-cookiebanner='accept_button']")
        if cookie_btn:
            cookie_btn.click()
            page.wait_for_timeout(1000)
            
        page.fill("input[name='email']", email)
        page.fill("input[name='pass']", password)
        page.click("button[name='login']")
        page.wait_for_timeout(6000)
        
        # Save cookies
        cookies = page.context.cookies()
        with open(SESSION_PATH, 'w') as f:
            json.dump(cookies, f)
        print("Facebook login successful and session saved.")
        return True
    except Exception as e:
        print(f"Facebook login error: {e}")
        return False

def scrape_facebook_page(page, fb_url: str, source_name: str) -> list[dict]:
    results = []
    try:
        # Use mbasic facebook or standard facebook
        # Mobile basic is much simpler to parse and lighter
        mbasic_url = fb_url.replace("www.facebook.com", "mbasic.facebook.com")
        page.goto(mbasic_url)
        page.wait_for_timeout(4000)
        
        # basic posts are structured as articles or divs with links to full posts
        posts = page.query_selector_all("article, .story_stream > div")
        if not posts:
            # Fallback to standard facebook selectors if mbasic fails or needs redirection
            page.goto(fb_url)
            page.wait_for_timeout(5000)
            posts = page.query_selector_all("div[data-ad-preview='message'], div[role='article'], div[data-testid='post_message']")
        
        for idx, post in enumerate(posts[:10]):
            try:
                text_elem = post.query_selector("p, div[data-ad-preview='message'], div[data-testid='post_message']")
                text = text_elem.inner_text() if text_elem else (post.inner_text() or "")
                
                # Get post link
                links = post.query_selector_all("a")
                href = None
                for l in links:
                    h = l.get_attribute("href")
                    if h and ("story.php" in h or "/posts/" in h or "/permalink/" in h or "/photos/" in h):
                        href = h
                        break
                if not href:
                    href = fb_url
                elif not href.startswith("http"):
                    href = "https://www.facebook.com" + href
                    
                # Generate an ID
                ext_id = hashlib.md5(text.encode('utf-8', errors='ignore')).hexdigest()[:16]
                
                # Find images
                images = post.query_selector_all("img")
                image_urls = []
                for img in images:
                    src = img.get_attribute("src")
                    if src and not src.startswith("data:") and "rsrc.php" not in src:
                        image_urls.append(src)
                        
                results.append({
                    "source": source_name,
                    "external_id": ext_id,
                    "url": href,
                    "text": text,
                    "image_urls": image_urls
                })
            except Exception as item_err:
                print(f"Error parsing post index {idx} on {fb_url}: {item_err}")
    except Exception as e:
        print(f"Error scraping Facebook page {fb_url}: {e}")
    return results
