"""Optional sources. Supply public feed URLs and secrets through environment variables."""
import os, re, json, ssl, smtplib
from datetime import datetime, timedelta
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen
from urllib.robotparser import RobotFileParser
from zoneinfo import ZoneInfo
from lxml import etree, html

def today():
    return datetime.now(ZoneInfo("America/Chicago")).date()

def zipcodes(text):
    return sorted(set(re.findall(r'\b(?:TX|Texas)[,\s]+(\d{5})\b',text,re.I)))

def valid(url):
    parts=urlsplit(url)
    return parts.scheme=='https' and parts.hostname and not parts.username

def federal(trade, read):
    end=today()
    params=dict(api_key=os.environ['SAM_API_KEY'],state='TX',postedFrom=(end-timedelta(days=29)).strftime('%m/%d/%Y'),
                postedTo=end.strftime('%m/%d/%Y'),limit=1000,ptype='o,k')
    for offset in range(0,5000,1000):
        data=json.loads(read('https://api.sam.gov/opportunities/v2/search?'+urlencode(dict(params,offset=offset))))
        for item in data['opportunitiesData']:
            title=item.get('title') or ''
            if not trade.search(title) or str(item.get('active')).lower()=='no':
                continue
            loc=item.get('placeOfPerformance') or {}
            code=re.match(r'^(\d{5})\b',str(loc.get('zip')))
            due=(item.get('responseDeadLine') or item.get('responseDeadline') or '')[:10]
            ident=item['noticeId']
            yield dict(id='SAM-'+ident,trade='SAM.gov',excerpt=title+' · '+((loc.get('city') or {}).get('name') or 'TX'),
                       due=due if re.fullmatch(r'\d{4}-\d\d-\d\d',due) else '',
                       zips=[code[1]] if code else [],url='https://sam.gov/opp/'+ident+'/view')
        if offset+1000>=int(data['totalRecords']):
            return
    raise ValueError('SAM result limit exceeded')

def rss(page, name, trade, due):
    root=etree.fromstring(page,etree.XMLParser(resolve_entities=False,no_network=True))
    if root.find('channel') is None:
        raise ValueError('Expected RSS 2.0')
    for item in root.findall('channel/item'):
        link=(item.findtext('link') or '').strip()
        body=html.fromstring(item.findtext('description') or '<p/>').text_content()
        text=' '.join(((item.findtext('title') or '')+' '+body).split())
        if not valid(link) or not trade.search(text):
            continue
        import hashlib
        yield dict(id='RSS-'+hashlib.sha256(link.encode()).hexdigest()[:12],trade=name,excerpt=text[:320],
                   zips=zipcodes(text),due=due(text),url=link)

def extras(trade,due,agent):
    providers={}
    def read(url):
        with urlopen(url,timeout=25) as response:
            return response.read()
    if os.getenv('SAM_API_KEY'):
        providers['SAM.gov']=lambda:list(federal(trade,read))
    for name in ['School','Municipal','Property']:
        url=os.getenv(name.upper()+'_RSS')
        if not url:
            continue
        def load(url=url,name=name):
            if not valid(url):
                raise ValueError()
            rules=RobotFileParser()
            rules.parse(read('https://'+urlsplit(url).netloc+'/robots.txt').decode().splitlines())
            if not rules.can_fetch(agent,url):
                raise PermissionError()
            return list(rss(read(url),name,trade,due))
        providers[name]=load
    return providers

def candidates(rows,seen,areas):
    return [r for r in rows if r['due']>today().isoformat() and
            (not areas or areas.intersection(r['zips'])) and (r['id'],r['due']) not in seen]

def alert(rows):
    if not os.getenv('ALERT_TO'):
        return
    areas=set(os.getenv('ALERT_ZIPS','').replace(',',' ').split())
    if not all(re.fullmatch(r'\d{5}',a) for a in areas):
        raise ValueError('Invalid ALERT_ZIPS')
    state=Path(__file__).with_name('.sent.json')
    seen=set(map(tuple,json.loads(state.read_text()))) if state.exists() else set()
    fresh=candidates(rows,seen,areas)
    if not fresh:
        return
    msg=EmailMessage()
    msg['Subject']=f'BidAssurance | {len(fresh)} new HVAC opportunities'
    msg['From']=os.environ['SMTP_FROM']
    msg['To']=os.environ['ALERT_TO']
    msg.set_content('\n\n'.join(f"{r['trade']} · {r['id']} · due {r['due']}\n{r['excerpt']}\n{r['url']}" for r in fresh))
    with smtplib.SMTP_SSL(os.environ['SMTP_HOST'],465,context=ssl.create_default_context(),timeout=30) as client:
        client.login(os.environ['SMTP_USER'],os.environ['SMTP_PASSWORD'])
        client.send_message(msg)
    seen.update((r['id'],r['due']) for r in fresh)
    temp=state.with_suffix('.tmp')
    temp.write_text(json.dumps(sorted(seen)))
    temp.replace(state)
