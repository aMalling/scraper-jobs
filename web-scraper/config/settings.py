# filepath: web-scraper/config/settings.py
# Configuration settings for the web scraper

BASE_URL = "https://example.com"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3"
TIMEOUT = 10  # seconds

# List of URLs to scrape
URLS_TO_SCRAPE = [
    "https://example.com/page1",
    "https://example.com/page2",
    "https://example.com/page3",
]

# Output settings
OUTPUT_DIR = "data/processed"
RAW_DATA_DIR = "data/raw"