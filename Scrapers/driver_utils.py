import os
import sys
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
def create_driver():
    """Create a Selenium WebDriver instance with support for Docker and local execution."""
    # Check for Docker environment variables (set in Dockerfile)
    chrome_bin = os.environ.get("CHROME_BIN")
    chromedriver_path = os.environ.get("CHROMEDRIVER_PATH")
    
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

    if chrome_bin and chromedriver_path:
        # Docker/Linux environment
        options.binary_location = chrome_bin
        service = Service(executable_path=chromedriver_path)
    else:
        # Local Windows environment
        try:
            from webdriver_manager.chrome import ChromeDriverManager
            service = Service(ChromeDriverManager().install())
        except ImportError:
            raise RuntimeError(
                "webdriver_manager is not installed. "
                "For local development, run: pip install webdriver-manager"
            )
    
    return webdriver.Chrome(service=service, options=options)
