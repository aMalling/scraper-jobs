from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

def fetch_page(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url)
        
        # Wait for job listings to load
        page.wait_for_selector('.PaidJob', timeout=10000)
        
        # Get the page content after JavaScript has loaded
        html = page.content()
        browser.close()
        
        return html

def extract_data(html):
    soup = BeautifulSoup(html, 'html.parser')
    
    # Extract all job listings with class="PaidJob"
    paid_jobs = soup.find_all('div', class_='PaidJob')
    print(f"Found {len(paid_jobs)} paid job listings")
    
    job_data = []
    for job in paid_jobs:
        job_info = {
            'html': str(job),
            'text': job.get_text(strip=True)
        }
        job_data.append(job_info)
    
    return job_data

def main(url):
    html = fetch_page(url)
    jobs = extract_data(html)
    
    print(f"Found {len(jobs)} job listings\n")
    
    for i, job in enumerate(jobs, 1):
        print(f"--- Job {i} ---")
        print(job['text'][:1000] + '...')  # Print first 1000 characters
        print()

if __name__ == "__main__":
    url = 'https://www.jobindex.dk/jobsoegning/danmark?q=c#'
    main(url)



    # notes to features. clean text, get links to the whole job add. in time scrape that too.
    # save to json file or a db
    # make it run as a cron job.
    # get an id for the add from the url of the link to the add.
    # use the id to avoid duplicates.
    # get the date of the add.
    # get the company name.
    # get the location of the job.
    # get the job title.

    # maybe make a web interface to view the jobs.
    # another scrape ideer is to get the jobs from linkedin.
    # use the linkedin API if possible.
    # 
    # a complelty different idea is to scrape shoes from different shoe stores as a price agent then let me know when the price drops.
    # make a database of the shoe prices over time
    
