def clean_text(text):
    """Cleans the input text by removing unnecessary whitespace and special characters."""
    return ' '.join(text.split())

def format_date(date_string):
    """Formats a date string into a standard format (e.g., YYYY-MM-DD)."""
    from datetime import datetime
    try:
        return datetime.strptime(date_string, '%d/%m/%Y').strftime('%Y-%m-%d')
    except ValueError:
        return None

def extract_links(html_content):
    """Extracts all hyperlinks from the given HTML content."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html_content, 'html.parser')
    return [a['href'] for a in soup.find_all('a', href=True)]