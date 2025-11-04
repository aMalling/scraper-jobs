"""
Script to add 'status' column to existing CSV files
Run this once to update your existing CSV files
"""
import csv
import os
from pathlib import Path

def add_status_column_to_csv(csv_file):
    """Add status column to CSV if it doesn't exist"""
    if not os.path.exists(csv_file):
        print(f"File not found: {csv_file}")
        return
    
    rows = []
    fieldnames = []
    
    # Read existing data
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames)
        
        # Check if status column already exists
        if 'status' in fieldnames:
            print(f"✓ {csv_file.name} already has 'status' column")
            return
        
        # Add status column
        fieldnames.append('status')
        
        for row in reader:
            row['status'] = ''  # Empty status by default
            rows.append(row)
    
    # Write back with new column
    with open(csv_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    
    print(f"✓ Added 'status' column to {csv_file.name}")

if __name__ == "__main__":
    # Find all CSV files in the parent directory
    csv_dir = Path(__file__).resolve().parent
    csv_files = list(csv_dir.glob('jobs_*.csv'))
    
    if not csv_files:
        print("No CSV files found matching pattern 'jobs_*.csv'")
    else:
        print(f"Found {len(csv_files)} CSV file(s)\n")
        for csv_file in csv_files:
            add_status_column_to_csv(csv_file)
        print(f"\n✓ Migration complete!")
