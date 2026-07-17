import sys
import subprocess
import os

# Set Playwright browser path locally within the workspace directory
# so that downloaded browsers are persisted and deployed correctly on hosting platforms (like Render)
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".playwright-browsers")

def install_dependencies():
    required_packages = {
        "playwright": "playwright",
        "google.genai": "google-genai",
        "dotenv": "python-dotenv",
        "requests": "requests"
    }
    
    missing = []
    for module_name, pip_name in required_packages.items():
        try:
            __import__(module_name)
        except ImportError:
            missing.append(pip_name)
            
    if missing:
        print(f"Missing dependencies found: {missing}. Installing...")
        try:
            req_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "requirements.txt")
            if os.path.exists(req_file):
                subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", req_file])
            else:
                subprocess.check_call([sys.executable, "-m", "pip", "install"] + missing)
        except Exception as e:
            print(f"Error installing pip packages: {e}")
            sys.exit(1)

    # Check and download Playwright browser binary if it is missing
    browser_dir = os.environ["PLAYWRIGHT_BROWSERS_PATH"]
    if not os.path.exists(browser_dir) or not os.listdir(browser_dir):
        print("Playwright browser binaries not found. Installing chromium...")
        try:
            subprocess.check_call([sys.executable, "-m", "playwright", "install", "chromium"])
            print("Chromium installed successfully.")
        except Exception as e:
            print(f"Error installing chromium: {e}")
            sys.exit(1)

install_dependencies()

import time
import shutil
from playwright.sync_api import sync_playwright
from dotenv import load_dotenv

from src.database import init_db, is_checked, mark_checked
from src.vision import evaluate_cat_images
from src.notifications import send_telegram_alert
from src.scrapers.web_scrapers import scrape_paluch, scrape_psi_aniol, scrape_puszatek, scrape_general_web_shelter, download_image
from src.scrapers.facebook_scraper import fb_login, scrape_facebook_page

load_dotenv()

TEMP_DIR = os.path.join(os.path.dirname(__file__), "temp_downloads")

SOURCES = [
    {"name": "paluch_adoption", "url": "https://napaluchu.waw.pl/zwierzeta/do-adopcji/rasa-europejska/gatunek-kot/plec-samica/?max_wiek-liczba=2&max_waga_liczba=3", "type": "paluch"},
    {"name": "paluch_found", "url": "https://napaluchu.waw.pl/znalezione-zwierzeta/koty/", "type": "paluch"},
    {"name": "psianiol", "url": "https://www.psianiol.org.pl/adopcje/koty/?sex=f&size=&age=2&status=", "type": "psianiol"},
    {"name": "puszatek", "url": "https://puszatek.pl/pets.html?type=CAT&gender=FEMALE&location=241", "type": "puszatek"},
    {"name": "koteria_web", "url": "https://koteria.org.pl/", "type": "web"},
    {"name": "polana_web", "url": "https://polana.org.pl/", "type": "web"},
    {"name": "tymmmczasy_web", "url": "https://tymmmczasy.org/", "type": "web"},
    {"name": "kociazyl_web", "url": "https://kociazyl.pl/", "type": "web"},
    {"name": "jozefow_web", "url": "https://schroniskojozefow.pl/", "type": "web"},
    {"name": "ochotanakota_fb", "url": "https://www.facebook.com/ochotanakota/", "type": "fb"},
    {"name": "koteria_fb", "url": "https://www.facebook.com/ADOPCYJNEzKOTERII", "type": "fb"},
    {"name": "grochowa_fb", "url": "https://www.facebook.com/kotyzgrochowa/", "type": "fb"},
    {"name": "ast_fb", "url": "https://www.facebook.com/FundacjaAST/", "type": "fb"}
]

def clean_temp_dir():
    if os.path.exists(TEMP_DIR):
        shutil.rmtree(TEMP_DIR)
    os.makedirs(TEMP_DIR, exist_ok=True)

def run_monitoring():
    print("Initializing Polish Shelter Cat Monitor...")
    init_db()
    clean_temp_dir()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        # Login to Facebook (optional, skips if credentials are not in .env)
        login_page = context.new_page()
        fb_login(login_page)
        login_page.close()

        for src in SOURCES:
            print(f"Scraping source: {src['name']}...")
            items = []
            
            page = context.new_page()
            try:
                if src["type"] == "paluch":
                    items = scrape_paluch(page)
                elif src["type"] == "psianiol":
                    items = scrape_psi_aniol(page)
                elif src["type"] == "puszatek":
                    items = scrape_puszatek(page)
                elif src["type"] == "web":
                    items = scrape_general_web_shelter(page, src["url"], src["name"])
                elif src["type"] == "fb":
                    items = scrape_facebook_page(page, src["url"], src["name"])
            except Exception as scrape_err:
                print(f"Failed to scrape {src['name']}: {scrape_err}")
            finally:
                page.close()

            print(f"Found {len(items)} items at {src['name']}.")

            for item in items:
                source = item["source"]
                ext_id = item["external_id"]
                url = item["url"]
                text = item["text"]
                image_urls = item["image_urls"]

                if is_checked(source, ext_id):
                    continue

                print(f"Processing new item: {ext_id} ({url})")
                
                # Download images locally for Gemini
                candidate_paths = []
                for img_url in image_urls[:5]: # Limit to 5 images to save time/bandwidth
                    local_path = download_image(img_url, TEMP_DIR)
                    if local_path:
                        candidate_paths.append(local_path)

                # Run matching
                if candidate_paths:
                    match_res = evaluate_cat_images(candidate_paths, text)
                    is_match = match_res.get("is_match", False)
                    confidence = match_res.get("confidence", "NONE")
                    reason = match_res.get("reason", "No reason provided")
                    
                    print(f"Match check: is_match={is_match}, confidence={confidence}")
                    mark_checked(source, ext_id, url, is_match, confidence, reason)

                    if is_match and confidence in ["HIGH", "MEDIUM", "LOW"]:
                        print("POTENTIAL MATCH FOUND! Sending Telegram notification...")
                        send_telegram_alert(
                            source=source,
                            url=url,
                            confidence=confidence,
                            reason=reason,
                            image_path=candidate_paths[0] if candidate_paths else None
                        )
                else:
                    # If no images, check text only with empty candidate paths
                    match_res = evaluate_cat_images([], text)
                    is_match = match_res.get("is_match", False)
                    confidence = match_res.get("confidence", "NONE")
                    reason = match_res.get("reason", "No reason (no images)")
                    
                    mark_checked(source, ext_id, url, is_match, confidence, reason)

        browser.close()
        clean_temp_dir()
        print("Monitoring run completed successfully.")

if __name__ == "__main__":
    run_monitoring()
