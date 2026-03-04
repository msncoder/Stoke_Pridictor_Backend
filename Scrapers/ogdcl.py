"""
OGDCL Stock Price Scraper → PostgreSQL
Python 3.10+ / Windows 11. Uses Selenium for reliable scraping.
"""
import sys
import time
from datetime import datetime
from pathlib import Path

from . import driver_utils
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).parent.parent))
import config

URL = "https://www.investing.com/equities/oil---gas-dev"
SYMBOL = "OGDCL"

SCRAPE_INTERVAL = 60


def create_driver():
    """Create a Selenium WebDriver instance."""
    return driver_utils.create_driver()


def get_price(driver=None):
    """Fetch stock price using Selenium."""
    close_driver = False
    if driver is None:
        driver = create_driver()
        close_driver = True
    
    try:
        print(f"[{SYMBOL}] Fetching {URL}...")
        driver.get(URL)
        
        wait = WebDriverWait(driver, 10)
        try:
            el = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "[data-test='instrument-price-last']")))
            price = el.text.strip()
            print(f"[{SYMBOL}] Price found: {price}")
            return price
        except:
            soup = BeautifulSoup(driver.page_source, "html.parser")
            el = soup.find("span", class_=lambda c: c and "instrument-price" in c)
            if el:
                return el.text.strip()
        
        print(f"[{SYMBOL}] WARNING: Price element not found — site structure may have changed.")
        return None
        
    except Exception as e:
        print(f"[{SYMBOL}] ERROR: {e}")
        return None
    finally:
        if close_driver:
            driver.quit()


def save_price(price_str):
    """Insert price into PostgreSQL."""
    try:
        price = float(price_str.replace(",", ""))
    except ValueError:
        print(f"[{SYMBOL}] Cannot parse price: {price_str}")
        return

    config.execute(
        "INSERT INTO stock_prices (symbol, price, scraped_at, source_url) VALUES (%s, %s, %s, %s)",
        (SYMBOL, price, datetime.now(), URL),
    )


def scrape_loop():
    print(f"[{SYMBOL}] Scraper started. Writing to PostgreSQL `stock_prices`.")
    driver = create_driver()
    last_price = None

    try:
        while True:
            price = get_price(driver)
            if price and price != last_price:
                save_price(price)
                print(f"[{SYMBOL}] {datetime.now():%Y-%m-%d %H:%M:%S} | Price: {price} → saved")
                last_price = price
            elif price:
                print(f"[{SYMBOL}] {datetime.now():%Y-%m-%d %H:%M:%S} | Price: {price} (unchanged)")
            else:
                print(f"[{SYMBOL}] {datetime.now():%Y-%m-%d %H:%M:%S} | Failed to fetch")
            time.sleep(SCRAPE_INTERVAL)
    except KeyboardInterrupt:
        print(f"\n[{SYMBOL}] Scraper stopped.")
    finally:
        driver.quit()


if __name__ == "__main__":
    scrape_loop()
