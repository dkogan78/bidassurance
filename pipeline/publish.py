"""Validate the public contract before replacing the last good snapshot."""
import json
import os
import re
import tempfile
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit


def publish(data, directory=None):
    datetime.fromisoformat(data['checked'])
    ids = set()
    for row in data['rows']:
        if not all(isinstance(row[key], str) and row[key].strip()
                   for key in ('id', 'trade', 'excerpt', 'url')):
            raise ValueError('Missing notice fields')
        url = urlsplit(row['url'])
        if url.scheme != 'https' or not url.hostname or url.username:
            raise ValueError('Unsafe notice URL')
        if row['due']:
            date.fromisoformat(row['due'])
        if row['id'] in ids or not all(re.fullmatch(r'\d{5}', z) for z in row['zips']):
            raise ValueError('Duplicate ID or invalid ZIP')
        ids.add(row['id'])
    path = Path(directory or os.getenv('BID_DATA_DIR') or Path(__file__).resolve().parents[1] / 'data')
    path.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path, delete=False, mode='w', encoding='utf8') as f:
        temp = Path(f.name)
        json.dump({'version': 1, **data}, f, indent=2)
    try:
        temp.chmod(0o644)
        temp.replace(path / 'opportunities.json')
    finally:
        temp.unlink(missing_ok=True)
