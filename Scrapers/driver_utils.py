import os
import sys
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

def create_driver():
    """Create a Selenium WebDriver instance with support for Docker and local execution."""
    options = webdriver.ChromeOptions()
    
    # Common options
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

    # Check for Docker environment variables (set in Dockerfile)
    chrome_bin = os.environ.get("CHROME_BIN")
    chromedriver_path = os.environ.get("CHROMEDRIVER_PATH")

    if chrome_bin and chromedriver_path:
        # Docker/Linux environment
        options.binary_location = chrome_bin
        service = Service(executable_path=chromedriver_path)
    else:
        # Local Windows environment
        service = Service(ChromeDriverManager().install())
    
    return webdriver.Chrome(service=service, options=options)
