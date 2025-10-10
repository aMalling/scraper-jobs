import requests
from bs4 import BeautifulSoup

def fetch_page(url):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3'
    }
    response = requests.get(url, headers=headers)
    response.raise_for_status()  # Raise an error for bad responses
    return response.text

def extract_data(html):
    soup = BeautifulSoup(html, 'html.parser')
    # Example: Extracting all the titles from a webpage
    titles = soup.find_all('h1')
    return [title.get_text() for title in titles]

def main(url):
    html = fetch_page(url)
    data = extract_data(html)
    print(data)

if __name__ == "__main__":
    url = 'https://www.jobindex.dk/jobsoegning/danmark?q=python'  # Replace with the target URL
    main(url)