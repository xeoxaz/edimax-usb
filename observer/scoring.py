"""Time-aware post-observation scoring helpers; never train on future outcomes."""
from datetime import datetime

def elapsed_seconds(start,end):
    try:
        elapsed=(datetime.fromisoformat(end)-datetime.fromisoformat(start)).total_seconds()
        return elapsed if elapsed>=0 else None
    except (ValueError,TypeError): return None

def migrate_columns(db,table):
    columns={row[1] for row in db.execute(f'PRAGMA table_info({table})')}
    for name in ('horizon_s','frequency_baseline','frequency_brier'):
        if name not in columns: db.execute(f'ALTER TABLE {table} ADD COLUMN {name} REAL')
