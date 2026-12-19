from tempfile import TemporaryDirectory
from pathlib import Path
import json
from publish import publish

with TemporaryDirectory() as folder:
    row = dict(id='1', trade='HVAC', url='https://example.org/',
               excerpt='Replacement', zips=['78701'], due='')
    feed = dict(checked='2026-12-01T00:00:00+00:00', sources=['test'], rows=[row])
    publish(feed, folder)
    path = Path(folder) / 'opportunities.json'
    before = path.read_bytes()
    assert json.loads(before)['version'] == 1
    for bad in [dict(row,url='javascript:alert(1)'), dict(row,due='invalid'), row]:
        try:
            publish(dict(feed, rows=[row,bad]),folder)
        except ValueError:
            assert path.read_bytes()==before
        else:
            raise AssertionError('Invalid feed accepted')
