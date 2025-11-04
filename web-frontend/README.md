# Job Scraper Frontend

A Django web application to browse, filter, and search job listings scraped from JobIndex.

## Setup

1. Install dependencies:

```bash
cd c:\Repos\scraper-jobs\web-frontend
pip install -r requirements.txt
```

2. Run migrations:

```bash
python manage.py migrate
```

3. Start the development server:

```bash
python manage.py runserver
```

4. Open your browser to: http://127.0.0.1:8000/

## Features

- View all job listings from multiple CSV files
- Filter by keyword, location, company, date range, paid/organic status
- Sort by date, company, location
- Search across all fields
- Click job titles to open actual job listings
- Clean, modern UI with Tailwind CSS

## CSV Files

The app automatically reads all `jobs_*.csv` files from the parent directory (`c:\Repos\scraper-jobs\`).
