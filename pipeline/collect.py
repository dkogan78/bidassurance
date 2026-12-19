"""Collect public HVAC notices and publish a versioned JSON snapshot."""
import re, sys, time
from datetime import datetime, timezone
from publish import publish
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser
from lxml import html
from sources import extras, alert, zipcodes

ROOT = 'https://tpwd.texas.gov'
BASE = ROOT + '/business/bidops/current_bid_opportunities/'
AGENT = 'BidAssurance/0.1'
TRADE = re.compile(r'\b(?:HVACR?|air[- ]conditioning|heat pumps?|chillers?|air handlers?|furnaces?|boilers?|ventilation|ductwork)\b', re.I)
DUE = re.compile(r'(?:bids? (?:are )?due|due date(?:/deadline)?|responses? due|deadline for bids)[: ]+([a-z]+ \d{1,2},? \d{4}|\d{1,2}/\d{1,2}/\d{4})', re.I)

def fetch(url):
    with urlopen(Request(url, headers={'User-Agent':AGENT}), timeout=25) as response:
        if response.url.rstrip('/') != url.rstrip('/'):
            raise ValueError('Unexpected redirect: '+response.url)
        return response.read().decode('utf-8', 'replace')

def deadline(text):
    dates = set()
    for raw in DUE.findall(text):
        for fmt in ('%B %d %Y','%b %d %Y','%m/%d/%Y'):
            try:
                dates.add(datetime.strptime(raw.replace(',',''),fmt).date().isoformat())
                break
            except ValueError:
                pass
    return next(iter(dates)) if len(dates)==1 else ""

def parse(page, url):
    if 'Texas Parks and Wildlife' not in page or not re.search(r'<hr\b',page,re.I):
        raise ValueError('Unrecognized board layout')
    rows = []
    for block in re.split(r'<hr\b[^>]*>',page,flags=re.I)[1:]:
        node = html.fragment_fromstring(re.split(r'<(?:ul|footer|script)\b',block,flags=re.I)[0],create_parent=True)
        text = ' '.join(' '.join(node.itertext()).split())
        match = TRADE.search(text)
        if not match:
            continue
        ref = re.search(r'\b802-\d{2}-\d{4,6}\b', text) or re.search(r'Project No[.: ]+([\w-]+)',text,re.I)
        if not ref:
            print('Skipped unnumbered match on',url,file=sys.stderr)
            continue
        key = ref.group(1) if ref.lastindex else ref.group()
        start = text.rfind(" ",0,max(0,match.start()-42))+1
        excerpt = text[start:match.end()+165].split(", as per")[0].replace("- ", "-")
        rows.append(dict(id=key,trade=match.group(),excerpt=('…' if start else '')+excerpt+'…',
                         due=deadline(text),zips=zipcodes(text),url=url))
    return rows

def merge(rows):
    unique = {}
    for row in rows:
        old = unique.setdefault(row['id'],row.copy())
        if old['due'] != row['due']:
            old['due']=''
    return list(unique.values())

def main():
    rules = RobotFileParser()
    rules.parse(fetch(ROOT+'/robots.txt').splitlines())
    rows, sources, errors = [], [], []
    for board in ('construction','services','goods_or_commodities'):
        url = BASE+board+'/'
        try:
            if not rules.can_fetch(AGENT,url):
                raise PermissionError('Robots excludes '+url)
            time.sleep(max(1,rules.crawl_delay(AGENT) or 0))
            matches = parse(fetch(url),url)
            rows.extend(matches)
            sources.append(board)
            print(board,len(matches),'matches')
        except Exception as exc:
            errors.append(board)
            print(board,exc,file=sys.stderr)
    for name,load in extras(TRADE,deadline,AGENT).items():
        try:
            rows.extend(load())
            sources.append(name)
        except Exception as exc:
            errors.append(name)
            print(name,type(exc).__name__,file=sys.stderr)
    if errors:
        sys.exit('Refresh incomplete. Previous snapshot retained.')
    data = dict(checked=datetime.now(timezone.utc).isoformat(), sources=sources,rows=merge(rows))
    publish(data)
    alert(data['rows'])
    print(len(data['rows']),'unique notices')

if __name__=='__main__':
    main()
