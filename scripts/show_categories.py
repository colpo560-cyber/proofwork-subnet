"""Categorize the whole default feed and print the per-vertical distribution.
Run: PYTHONPATH=/app python /app/scripts/show_categories.py
"""
from pop.extract import fetch_postings
from pop.categorize import category_counts

jobs = fetch_postings([], 168)   # all default Maneki boards
counts = category_counts(jobs)
print(f"total verified-feed postings: {len(jobs)}\n")
for cat, n in counts.items():
    bar = "#" * n
    print(f"  {cat:12} {n:3}  {bar}")
