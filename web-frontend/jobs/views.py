import csv
import os
from datetime import datetime
from django.shortcuts import render, redirect
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from pathlib import Path


def load_jobs_from_csv():
    """Load all jobs from the combined CSV file"""
    jobs = []
    csv_dir = Path(settings.CSV_DIR)
    
    # Load from single combined CSV file
    csv_file = csv_dir / 'jobs_danmark.csv'
    
    if not csv_file.exists():
        print(f"Warning: CSV file not found: {csv_file}")
        return jobs
    
    try:
        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # The keyword is now stored in the 'search_keyword' column
                keyword = row.get('search_keyword', 'unknown')
                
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
                    'status': row.get('status', ''),  # Can be comma-separated: "Applied,Interested"
                    'is_applied': 'Applied' in row.get('status', ''),
                    'is_interested': 'Interested' in row.get('status', ''),
                    'deleted': row.get('deleted', 'False') == 'True',  # Soft delete flag
                    'csv_source': csv_file.name,  # Track which file this job came from
                    # Create a unique identifier for jobs without job_id
                    'unique_key': f"{row.get('job_title', '')}|{row.get('company_name', '')}|{row.get('published_date', '')}",
                }
                jobs.append(job)
    except Exception as e:
        print(f"Error reading {csv_file}: {e}")
    
    return jobs


def filter_jobs(jobs, filters):
    """Filter jobs based on provided filters"""
    filtered = jobs
    
    # Filter deleted jobs by default (unless show_deleted is True)
    show_deleted = filters.get('show_deleted', False)
    if not show_deleted:
        filtered = [job for job in filtered if not job.get('deleted', False)]
    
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
    
    # Filter by status
    if filters.get('status') and filters['status'] != 'all':
        if filters['status'] == 'none':
            filtered = [job for job in filtered if not job['status']]
        elif filters['status'] == 'Applied':
            filtered = [job for job in filtered if job['is_applied']]
        elif filters['status'] == 'Interested':
            filtered = [job for job in filtered if job['is_interested']]
    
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
        'status': request.GET.get('status', 'all'),
        'date_from': request.GET.get('date_from', ''),
        'date_to': request.GET.get('date_to', ''),
        'show_deleted': request.GET.get('show_deleted', 'false').lower() == 'true',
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


@require_http_methods(["POST"])
def update_job_status(request):
    """Toggle job status (Applied/Interested) in CSV file - supports multiple statuses"""
    
    unique_key = request.POST.get('unique_key')
    status_to_toggle = request.POST.get('status')  # 'Applied' or 'Interested'
    csv_filename = request.POST.get('csv_file')
    
    # Debug logging
    print(f"Received request - unique_key: {unique_key}, toggle_status: {status_to_toggle}, csv_file: {csv_filename}")
    
    if not unique_key or csv_filename is None:
        return JsonResponse({'error': 'Missing required parameters', 'details': f'unique_key={unique_key}, csv_file={csv_filename}'}, status=400)
    
    csv_path = Path(settings.CSV_DIR) / csv_filename
    
    print(f"CSV path: {csv_path}")
    
    if not csv_path.exists():
        return JsonResponse({'error': f'CSV file not found: {csv_path}'}, status=404)
    
    # Parse unique key
    try:
        title, company, pub_date = unique_key.split('|')
    except ValueError:
        return JsonResponse({'error': 'Invalid unique_key format'}, status=400)
    
    # Read all rows from CSV
    rows = []
    fieldnames = []
    updated = False
    new_status = ''
    
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            
            # Add 'status' field if it doesn't exist
            if 'status' not in fieldnames:
                fieldnames = list(fieldnames) + ['status']
            
            for row in reader:
                # Create unique key for this row
                row_key = f"{row.get('job_title', '')}|{row.get('company_name', '')}|{row.get('published_date', '')}"
                
                # Update status for matching job
                if row_key == unique_key:
                    current_status = row.get('status', '')
                    statuses = [s.strip() for s in current_status.split(',') if s.strip()]
                    
                    # Toggle the status
                    if status_to_toggle in statuses:
                        # Remove it
                        statuses.remove(status_to_toggle)
                    elif status_to_toggle:
                        # Add it
                        statuses.append(status_to_toggle)
                    
                    # Join back into comma-separated string
                    new_status = ','.join(statuses)
                    row['status'] = new_status
                    updated = True
                    print(f"Updated job '{title}' at {company} to status: {new_status}")
                # Ensure all rows have status field
                elif 'status' not in row:
                    row['status'] = ''
                rows.append(row)
        
        if not updated:
            return JsonResponse({'error': f'Job not found in CSV'}, status=404)
        
        # Write back to CSV
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        
        print(f"Successfully saved to CSV")
        return JsonResponse({'success': True, 'status': new_status})
    
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
def delete_job(request):
    """Soft delete a job by setting deleted flag to True"""
    
    unique_key = request.POST.get('unique_key')
    csv_filename = request.POST.get('csv_file')
    delete_flag = request.POST.get('deleted', 'True')  # 'True' to delete, 'False' to restore
    
    print(f"Received delete request - unique_key: {unique_key}, deleted: {delete_flag}, csv_file: {csv_filename}")
    
    if not unique_key or csv_filename is None:
        return JsonResponse({'error': 'Missing required parameters'}, status=400)
    
    csv_path = Path(settings.CSV_DIR) / csv_filename
    
    if not csv_path.exists():
        return JsonResponse({'error': f'CSV file not found: {csv_path}'}, status=404)
    
    # Parse unique key
    try:
        title, company, pub_date = unique_key.split('|')
    except ValueError:
        return JsonResponse({'error': 'Invalid unique_key format'}, status=400)
    
    # Read all rows from CSV
    rows = []
    fieldnames = []
    updated = False
    
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            
            # Add 'deleted' field if it doesn't exist
            if 'deleted' not in fieldnames:
                fieldnames = list(fieldnames) + ['deleted']
            
            for row in reader:
                # Create unique key for this row
                row_key = f"{row.get('job_title', '')}|{row.get('company_name', '')}|{row.get('published_date', '')}"
                
                # Update deleted flag for matching job
                if row_key == unique_key:
                    row['deleted'] = delete_flag
                    updated = True
                    action = "deleted" if delete_flag == 'True' else "restored"
                    print(f"{action.capitalize()} job '{title}' at {company}")
                # Ensure all rows have deleted field
                elif 'deleted' not in row:
                    row['deleted'] = 'False'
                rows.append(row)
        
        if not updated:
            return JsonResponse({'error': f'Job not found in CSV'}, status=404)
        
        # Write back to CSV
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        
        print(f"Successfully saved to CSV")
        return JsonResponse({'success': True, 'deleted': delete_flag})
    
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'error': str(e)}, status=500)

