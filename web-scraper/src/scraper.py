from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import sys
import time
import threading
import re
import csv
import os
from urllib.parse import urljoin

# searchKeyWordList = ("python", "php", "C#", ".net", "javascript", "vue", "react", "angular", "next", "nuxt")
searchKeyWord = "javascript"
searchLocation = "danmark"
BASE_URL = "https://www.jobindex.dk"
MAX_PAGES = 100  # Number of pagination pages to scrape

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
            
            # Wait for job listings to load - using jobsearch-result instead of PaidJob
            page.wait_for_selector('.jobsearch-result', timeout=10000)
            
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
    
    # Match pattern like /jobannonce/h123456 or /job/h123456/
    match = re.search(r'/(?:jobannonce)/h(\d+)', url)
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
            
            # Wait for job content to load - try multiple selectors
            try:
                page.wait_for_selector('.jobad, .jix-job-description, .job-description, article', timeout=10000)
            except:
                # If no specific selector found, wait a bit and continue
                page.wait_for_timeout(2000)
            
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
            
            # Try multiple selectors for job content
            job_content = (soup.select_one('.jobad') or 
                          soup.select_one('.jix-job-description') or 
                          soup.select_one('.job-description') or
                          soup.select_one('article') or
                          soup.select_one('main'))
            
            if job_content:
                # Get full text description
                details['full_description'] = job_content.get_text(separator='\n', strip=True)
                
                # Try to extract structured sections
                # Look for headings that might indicate different sections
                all_sections = job_content.find_all(['h2', 'h3', 'h4', 'strong', 'b'])
                
                current_section = None
                section_content = []
                
                for element in all_sections:
                    section_title = element.get_text(strip=True).lower()
                    
                    # Get the content after this heading
                    content_parts = []
                    for sibling in element.find_next_siblings():
                        if sibling.name in ['h2', 'h3', 'h4']:
                            break
                        if sibling.name == 'p' or sibling.name == 'ul' or sibling.name == 'div':
                            content_parts.append(sibling.get_text(strip=True))
                    
                    section_text = '\n'.join(content_parts) if content_parts else ''
                    
                    # Categorize based on keywords
                    if any(keyword in section_title for keyword in ['krav', 'requirement', 'kvalifikation', 'kompetenc', 'skill', 'erfaring', 'experience']):
                        if details['requirements']:
                            details['requirements'] += '\n\n' + section_text
                        else:
                            details['requirements'] = section_text
                    elif any(keyword in section_title for keyword in ['tilbud', 'benefit', 'vi tilbyder', 'we offer', 'fordele']):
                        if details['benefits']:
                            details['benefits'] += '\n\n' + section_text
                        else:
                            details['benefits'] = section_text
                    elif any(keyword in section_title for keyword in ['kontakt', 'contact', 'ansøg', 'apply']):
                        if details['contact_info']:
                            details['contact_info'] += '\n\n' + section_text
                        else:
                            details['contact_info'] = section_text
                    elif any(keyword in section_title for keyword in ['løn', 'salary', 'kompensation', 'compensation']):
                        if details['salary_info']:
                            details['salary_info'] += '\n\n' + section_text
                        else:
                            details['salary_info'] = section_text
            else:
                # Fallback: try to get any text content from the page
                main_content = soup.select_one('main, #content, .content, body')
                if main_content:
                    details['full_description'] = main_content.get_text(separator='\n', strip=True)
            
            return details
            
    except Exception as e:
        print(f"\nWarning: Could not scrape job details from {full_url}: {e}")
        return {}

def extract_job_data(job_element):
    """Extract comprehensive job data from jobsearch-result element"""
    
    # Check if this is a paid job or organic job
    is_paid = bool(job_element.select_one('.PaidJob'))
    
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
        'is_paid_job': is_paid,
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
        
        # Extract all job listings with class="jobsearch-result" to get both paid and organic jobs
        all_jobs = soup.find_all('div', class_='jobsearch-result')
        
        job_data = []
        for job in all_jobs:
            job_info = extract_job_data(job)
            job_data.append(job_info)
        
        loader.stop()
        print(f"✓ Found {len(job_data)} job listings\n")
        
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

def load_existing_jobs(csv_file):
    """Load existing jobs from CSV to check for duplicates"""
    existing_jobs = set()
    existing_statuses = {}  # Track job statuses to preserve them
    
    if not os.path.exists(csv_file):
        return existing_jobs
    
    try:
        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Create a unique key from title, company, published_date, and description
                key = (
                    row.get('job_title', ''),
                    row.get('company_name', ''),
                    row.get('published_date', ''),
                    row.get('description', '')[:200]  # First 200 chars of description
                )
                existing_jobs.add(key)
                # Store status if job_id exists
                if row.get('job_id'):
                    existing_statuses[row.get('job_id')] = row.get('status', '')
    except Exception as e:
        print(f"Warning: Could not load existing jobs: {e}")
    
    return existing_jobs

def save_jobs_to_csv(jobs, csv_file):
    """Save jobs to CSV file, skipping duplicates"""
    
    # Load existing jobs to check for duplicates
    existing_jobs = load_existing_jobs(csv_file)
    
    # Check if file exists to determine if we need to write headers
    file_exists = os.path.exists(csv_file)
    
    # Filter out duplicates
    new_jobs = []
    duplicate_count = 0
    
    for job in jobs:
        key = (
            job.get('job_title', ''),
            job.get('company_name', ''),
            job.get('published_date', ''),
            job.get('description', '')[:200]
        )
        
        if key not in existing_jobs:
            new_jobs.append(job)
            existing_jobs.add(key)  # Add to set to avoid duplicates within the same batch
        else:
            duplicate_count += 1
    
    if not new_jobs:
        print(f"\n✓ No new jobs to save (found {duplicate_count} duplicates)")
        return 0
    
    # Define CSV fieldnames
    fieldnames = [
        'job_id', 'job_title', 'company_name', 'location', 
        'job_url', 'company_url', 'published_date', 
        'description', 'full_description', 'requirements', 
        'benefits', 'contact_info', 'salary_info',
        'rating_stars', 'rating_count', 
        'has_quickapply', 'is_paid_job', 'status'
    ]
    
    # Append to CSV file
    with open(csv_file, 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        
        # Write header only if file is new
        if not file_exists:
            writer.writeheader()
        
        # Write new jobs
        for job in new_jobs:
            writer.writerow(job)
    
    print(f"\n✓ Saved {len(new_jobs)} new jobs to {csv_file}")
    if duplicate_count > 0:
        print(f"  (Skipped {duplicate_count} duplicates)")
    
    return len(new_jobs)

def main(base_url, scrape_full_details, max_pages):
    print(f"Searching for '{searchKeyWord}' jobs in {searchLocation}...")
    print(f"Scraping up to {max_pages} pages\n")
    
    all_jobs = []
    
    # Loop through pagination pages
    for page_num in range(1, max_pages + 1):
        # Construct URL with page parameter
        if page_num == 1:
            url = base_url
        else:
            # JobIndex uses &page=X for pagination
            separator = '&' if '?' in base_url else '?'
            url = f"{base_url}{separator}page={page_num}"
        
        print(f"\n--- Scraping page {page_num}/{max_pages} ---")
        print(f"URL: {url}\n")
        
        try:
            html = fetch_page(url)
            jobs = extract_data(html, scrape_full_details=scrape_full_details)
            
            if not jobs:
                print(f"No jobs found on page {page_num}. Stopping pagination.")
                break
            
            all_jobs.extend(jobs)
            
            # Add a delay between pages to be polite
            if page_num < max_pages:
                time.sleep(2)
                
        except Exception as e:
            print(f"Error scraping page {page_num}: {e}")
            break
    
    print(f"\n{'='*60}")
    print(f"Total jobs scraped from {page_num} page(s): {len(all_jobs)}")
    print(f"{'='*60}\n")
    
    # Print summary
    for i, job in enumerate(all_jobs, 1):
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
    
    # Save to CSV file with duplicate detection
    csv_file = f"jobs_{searchKeyWord}_{searchLocation}.csv"
    save_jobs_to_csv(all_jobs, csv_file)

if __name__ == "__main__":
    base_url = f'https://www.jobindex.dk/jobsoegning/{searchLocation}?q={searchKeyWord}&sort=date'
    
    # Configuration
    scrape_full_details = False  # Set to True to scrape individual job pages
    
    main(base_url, scrape_full_details=scrape_full_details, max_pages=MAX_PAGES)


    # bugs to fix: C# is not a valid keyword because # is a special character in URLs.
    
    # TODO:

    # make them save in the same csv file.
    # refactor the app
    # maybe make it more efficient posibly by only scraping when there is new jobs, so make a check i first page is only duplicates then it goes to the next keyword.
    # make some kinde of ui to browse the data
    # make it a crudapp that allows create, read, update, delete of job entries, and may run the scraper
    # and config it too.
    # 
    # make it a cronjob. 
    # make it run on a list of keywords. only add new ids to the db. 
        # figure out if they ever change.
    # the user story is to make it easy to see when there is new and exciting jobs
        # a long perspective could be to make it very easy to apply for alots of jobs

    # another scrape ideer is to get the jobs from linkedin.
    # use the linkedin API if possible.
    # 
    # a complelty different idea is to scrape shoes from different shoe stores as a price agent then let me know when the price drops.
    # make a database of the shoe prices over time

