import csv
import os
from datetime import datetime
from django.shortcuts import render
from django.conf import settings
from pathlib import Path


def load_jobs_from_csv():
    """Load all jobs from CSV files in the parent directory"""
    jobs = []
    csv_dir = Path(settings.CSV_DIR)
    
    # Find all CSV files matching pattern jobs_*.csv
    csv_files = list(csv_dir.glob('jobs_*.csv'))
    
    for csv_file in csv_files:
        # Extract keyword from filename (e.g., jobs_python_danmark.csv -> python)
        filename = csv_file.stem  # Remove .csv extension
        parts = filename.split('_')
        keyword = parts[1] if len(parts) > 1 else 'unknown'
        
        try:
            with open(csv_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    job = {
                        'keyword': keyword,
                        'csv_file': csv_file.name,
                        'job_id': row.get('job_id', ''),
                        'job_title': row.get('job_title', ''),
                        'company_name': row.get('company_name', ''),
                        'location': row.get('location', ''),
                        'job_url': row.get('job_url', ''),
                        'company_url': row.get('company_url', ''),
                        'published_date': row.get('published_date', ''),
                        'description': row.get('description', ''),
                        'full_description': row.get('full_description', ''),
                        'requirements': row.get('requirements', ''),
                        'benefits': row.get('benefits', ''),
                        'contact_info': row.get('contact_info', ''),
                        'salary_info': row.get('salary_info', ''),
                        'rating_stars': row.get('rating_stars', '0'),
                        'rating_count': row.get('rating_count', ''),
                        'has_quickapply': row.get('has_quickapply', 'False') == 'True',
                        'is_paid_job': row.get('is_paid_job', 'False') == 'True',
                    }
                    jobs.append(job)
        except Exception as e:
            print(f"Error reading {csv_file}: {e}")
    
    return jobs


def filter_jobs(jobs, filters):
    """Filter jobs based on provided filters"""
    filtered = jobs
    
    # Search across all fields
    if filters.get('search'):
        search_term = filters['search'].lower()
        filtered = [
            job for job in filtered
            if search_term in job['job_title'].lower()
            or search_term in job['company_name'].lower()
            or search_term in job['location'].lower()
            or search_term in job['description'].lower()
            or search_term in job['keyword'].lower()
        ]
    
    # Filter by keyword
    if filters.get('keyword') and filters['keyword'] != 'all':
        filtered = [job for job in filtered if job['keyword'] == filters['keyword']]
    
    # Filter by location
    if filters.get('location'):
        location_filter = filters['location'].lower()
        filtered = [job for job in filtered if location_filter in job['location'].lower()]
    
    # Filter by company
    if filters.get('company'):
        company_filter = filters['company'].lower()
        filtered = [job for job in filtered if company_filter in job['company_name'].lower()]
    
    # Filter by paid/organic
    if filters.get('job_type') and filters['job_type'] != 'all':
        is_paid = filters['job_type'] == 'paid'
        filtered = [job for job in filtered if job['is_paid_job'] == is_paid]
    
    # Filter by date range
    if filters.get('date_from'):
        try:
            date_from = datetime.strptime(filters['date_from'], '%Y-%m-%d').date()
            filtered = [
                job for job in filtered
                if job['published_date'] and datetime.strptime(job['published_date'], '%Y-%m-%d').date() >= date_from
            ]
        except ValueError:
            pass
    
    if filters.get('date_to'):
        try:
            date_to = datetime.strptime(filters['date_to'], '%Y-%m-%d').date()
            filtered = [
                job for job in filtered
                if job['published_date'] and datetime.strptime(job['published_date'], '%Y-%m-%d').date() <= date_to
            ]
        except ValueError:
            pass
    
    return filtered


def sort_jobs(jobs, sort_by, sort_order='asc'):
    """Sort jobs by specified field"""
    reverse = sort_order == 'desc'
    
    if sort_by == 'date':
        return sorted(jobs, key=lambda x: x['published_date'] or '', reverse=reverse)
    elif sort_by == 'company':
        return sorted(jobs, key=lambda x: x['company_name'].lower(), reverse=reverse)
    elif sort_by == 'location':
        return sorted(jobs, key=lambda x: x['location'].lower(), reverse=reverse)
    elif sort_by == 'keyword':
        return sorted(jobs, key=lambda x: x['keyword'].lower(), reverse=reverse)
    
    return jobs


def job_list(request):
    """Main view to display job listings"""
    # Load all jobs
    all_jobs = load_jobs_from_csv()
    
    # Get filter parameters
    filters = {
        'search': request.GET.get('search', ''),
        'keyword': request.GET.get('keyword', 'all'),
        'location': request.GET.get('location', ''),
        'company': request.GET.get('company', ''),
        'job_type': request.GET.get('job_type', 'all'),
        'date_from': request.GET.get('date_from', ''),
        'date_to': request.GET.get('date_to', ''),
    }
    
    # Get sort parameters
    sort_by = request.GET.get('sort', 'date')
    sort_order = request.GET.get('order', 'desc')
    
    # Apply filters
    jobs = filter_jobs(all_jobs, filters)
    
    # Apply sorting
    jobs = sort_jobs(jobs, sort_by, sort_order)
    
    # Get unique keywords for filter dropdown
    keywords = sorted(set(job['keyword'] for job in all_jobs))
    
    context = {
        'jobs': jobs,
        'total_jobs': len(all_jobs),
        'filtered_jobs': len(jobs),
        'keywords': keywords,
        'filters': filters,
        'sort_by': sort_by,
        'sort_order': sort_order,
    }
    
    return render(request, 'jobs/job_list.html', context)

