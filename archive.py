import csv
import os

def append_csv(filepath, fieldnames, rows, dedupe_keys):
    if not rows:
        return 0
        
    existing = set()
    file_exists = os.path.exists(filepath)
    
    if file_exists:
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                key = tuple(str(row.get(k, '')) for k in dedupe_keys)
                existing.add(key)
                
    added = 0
    mode = 'a' if file_exists else 'w'
    with open(filepath, mode, newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
            
        for row in rows:
            key = tuple(str(row.get(k, '')) for k in dedupe_keys)
            if key not in existing:
                writer.writerow(row)
                existing.add(key)
                added += 1
                
    return added
