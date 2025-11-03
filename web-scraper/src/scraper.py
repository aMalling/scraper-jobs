from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import sys
import time
import threading
import json
import re
from urllib.parse import urljoin

searchKeyWord = "python"
searchLocation = "danmark"
BASE_URL = "https://www.jobindex.dk"

class Loader:
    def __init__(self, message="Loading"):
        self.message = message
        self.running = False
        self.thread = None
    
    def animate(self):
        chars = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
        idx = 0
        while self.running:
            sys.stdout.write(f'\r{self.message} {chars[idx % len(chars)]}')
            sys.stdout.flush()
            idx += 1
            time.sleep(0.1)
    
    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self.animate)
        self.thread.start()
    
    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()
        sys.stdout.write('\r' + ' ' * (len(self.message) + 10) + '\r')
        sys.stdout.flush()

def fetch_page(url):
    loader = Loader("Fetching page")
    loader.start()
    
    try:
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
    finally:
        loader.stop()

def extract_job_id_from_url(url):
    """Extract job ID from the job URL"""
    if not url:
        return None
    
    # Match pattern like /jobannonce/123456 or /job/123456/
    match = re.search(r'/(?:jobannonce|job)/(\d+)', url)
    if match:
        return match.group(1)
    
    # Fallback: try to find any number in the URL
    match = re.search(r'(\d{6,})', url)
    if match:
        return match.group(1)
    
    return None

def scrape_job_details(job_url):
    """Scrape the full job posting page for complete details"""
    if not job_url:
        return {}
    
    full_url = urljoin(BASE_URL, job_url)
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(full_url, timeout=15000)
            
            # Wait for job content to load
            page.wait_for_selector('.jobad', timeout=10000)
            
            html = page.content()
            browser.close()
            
            soup = BeautifulSoup(html, 'html.parser')
            
            details = {
                'full_description': None,
                'requirements': None,
                'benefits': None,
                'contact_info': None,
                'salary_info': None,
            }
            
            # Extract full job description
            job_content = soup.select_one('.jobad')
            if job_content:
                details['full_description'] = job_content.get_text(separator='\n', strip=True)
            
            # Extract specific sections if they exist
            sections = soup.select('.jobad section')
            for section in sections:
                section_title = section.select_one('h2, h3')
                if section_title:
                    title_text = section_title.get_text(strip=True).lower()
                    section_content = section.get_text(strip=True)
                    
                    if 'krav' in title_text or 'requirement' in title_text:
                        details['requirements'] = section_content
                    elif 'tilbud' in title_text or 'benefit' in title_text:
                        details['benefits'] = section_content
                    elif 'kontakt' in title_text or 'contact' in title_text:
                        details['contact_info'] = section_content
                    elif 'løn' in title_text or 'salary' in title_text:
                        details['salary_info'] = section_content
            
            return details
            
    except Exception as e:
        print(f"\nWarning: Could not scrape job details from {full_url}: {e}")
        return {}

def extract_job_data(job_element):
    """Extract comprehensive job data from PaidJob element"""
    
    job_data = {
        # Basic info
        'job_id': None,
        'job_title': None,
        'company_name': None,
        'location': None,
        
        # URLs
        'job_url': None,
        'company_url': None,
        
        # Date
        'published_date': None,
        
        # Description
        'description': None,
        'full_description': None,
        'requirements': None,
        'benefits': None,
        'contact_info': None,
        'salary_info': None,
        
        # Ratings
        'rating_stars': 0,
        'rating_count': None,
        
        # Features
        'has_quickapply': False,
        'is_paid_job': 'PaidJob' in job_element.get('class', []),
    }
    
    # Extract job title and URL
    title_elem = job_element.select_one('h4 a')
    if title_elem:
        job_data['job_title'] = title_elem.get_text(strip=True)
        relative_url = title_elem.get('href')
        if relative_url:
            # Ensure full URL
            job_data['job_url'] = urljoin(BASE_URL, relative_url)
            # Extract job ID from URL
            job_data['job_id'] = extract_job_id_from_url(relative_url)
    
    # Extract company name and URL
    company_elem = job_element.select_one('.jix-toolbar-top__company a')
    if company_elem:
        job_data['company_name'] = company_elem.get_text(strip=True)
        company_relative_url = company_elem.get('href')
        if company_relative_url:
            job_data['company_url'] = urljoin(BASE_URL, company_relative_url)
    
    # Extract location
    location_elem = job_element.select_one('.jix_robotjob--area')
    if location_elem:
        job_data['location'] = location_elem.get_text(strip=True)
    
    # Extract published date
    time_elem = job_element.select_one('time')
    if time_elem:
        job_data['published_date'] = time_elem.get('datetime')
    
    # Extract description preview
    paragraphs = job_element.select('p')
    if paragraphs:
        job_data['description'] = ' '.join([p.get_text(strip=True) for p in paragraphs])
    
    # Extract ratings
    rating_stars = job_element.select('.svg-rating-selected')
    job_data['rating_stars'] = len(rating_stars)
    
    rating_count_elem = job_element.select_one('.jix-toolbar__rating-count')
    if rating_count_elem:
        job_data['rating_count'] = rating_count_elem.get_text(strip=True)
    
    # Check for QuickApply
    job_data['has_quickapply'] = bool(job_element.select_one('.jobad-element-quickapply'))
    
    return job_data

def extract_data(html, scrape_full_details=True):
    loader = Loader("Extracting job listings")
    loader.start()
    
    try:
        soup = BeautifulSoup(html, 'html.parser')
        
        # Extract all job listings with class="PaidJob"
        paid_jobs = soup.find_all('div', class_='PaidJob')
        
        job_data = []
        for job in paid_jobs:
            job_info = extract_job_data(job)
            job_data.append(job_info)
        
        loader.stop()
        print(f"✓ Found {len(job_data)} paid job listings\n")
        
        # Optionally scrape full details from each job page
        if scrape_full_details and job_data:
            print("Scraping full job details...")
            for i, job in enumerate(job_data, 1):
                loader = Loader(f"Scraping job {i}/{len(job_data)}")
                loader.start()
                
                try:
                    if job['job_url']:
                        full_details = scrape_job_details(job['job_url'])
                        job.update(full_details)
                        time.sleep(1)  # Be polite to the server
                finally:
                    loader.stop()
            
            print(f"✓ Scraped full details for {len(job_data)} jobs\n")
        
        return job_data
    finally:
        pass

def main(url, scrape_full_details=True):
    print(f"Searching for '{searchKeyWord}' jobs in {searchLocation}...\n")
    
    html = fetch_page(url)
    jobs = extract_data(html, scrape_full_details=scrape_full_details)
    
    # Print summary
    for i, job in enumerate(jobs, 1):
        print(f"--- Job {i} ---")
        print(f"Job ID: {job['job_id']}")
        print(f"Title: {job['job_title']}")
        print(f"Company: {job['company_name']}")
        print(f"Location: {job['location']}")
        print(f"Published: {job['published_date']}")
        print(f"Rating: {'⭐' * job['rating_stars']} ({job['rating_count']})")
        print(f"QuickApply: {'Yes' if job['has_quickapply'] else 'No'}")
        print(f"URL: {job['job_url']}")
        
        if job['full_description']:
            print(f"Full Description: {job['full_description'][:300]}...")
        else:
            print(f"Description: {job['description'][:300]}..." if job['description'] else "No description")
        print()
    
    # Save to JSON file
    output_file = f"jobs_{searchKeyWord}_{searchLocation}_{int(time.time())}.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(jobs, f, indent=2, ensure_ascii=False)
    
    print(f"✓ Saved {len(jobs)} jobs to {output_file}")

if __name__ == "__main__":
    url = f'https://www.jobindex.dk/jobsoegning/{searchLocation}?q={searchKeyWord}'
    
    # Set scrape_full_details=False if you only want listing data
    main(url, scrape_full_details=True)


    # TODO:
    # fix the id to be taken from the url from the title link.
    # add that url to the data. 
    # scrape the job add page for more data expecially the whole text.


    # notes to features. clean text, get links to the whole job add. in time scrape that too.
    # save to json file or a db
    # make it run as a cron job.s
    # get an id for the add from the url of the link to the add.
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

