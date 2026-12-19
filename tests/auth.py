"""Offline provider tests using ephemeral signing keys and isolated storage."""
import os
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch, Mock
from urllib.parse import parse_qs, urlsplit

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'webapp'))
tmp = tempfile.TemporaryDirectory()
os.environ.update(AUTH_DB=tmp.name+'/test.db', APP_ORIGIN='https://example.test')
import server
import identity

key = rsa.generate_private_key(public_exponent=65537,key_size=2048)
origin = server.ORIGIN
client = server.app.test_client()
for name in identity.PROVIDERS:
    os.environ[name.upper()+'_CLIENT_ID']='sample-id'
    os.environ[name.upper()+'_CLIENT_SECRET']='sample-secret'


def get(path):
    return client.get(path,base_url=origin)


def post(path, token='', **kw):
    return client.post(path,base_url=origin,headers={'X-CSRF-Token':token},**kw)


def login(name, bad=False):
    start = get('/auth/'+name)
    params = parse_qs(urlsplit(start.location).query)
    assert 'Secure' in start.headers['Set-Cookie']
    url = '/auth/'+name+'/callback?code=abc&state='
    assert get(url+'wrong').location=='/login?failed'
    url += params['state'][0]
    now=int(time.time())
    claims=dict(iss=identity.PROVIDERS[name][0],sub='123',aud='sample-id',
                iat=now,exp=now+300,nonce='bad' if bad else params['nonce'][0])
    signed=jwt.encode(claims,key,algorithm='RS256')
    with patch.object(identity,'keys') as keys, patch.object(identity.requests,'post') as exchange:
        keys.return_value.get_signing_key_from_jwt.return_value=Mock(key=key.public_key())
        exchange.return_value.json.return_value={'id_token':signed}
        assert get(url).location==('/login?failed' if bad else '/')
        assert get(url).location=='/login?failed'
        assert exchange.call_count==1


api='/api/v1/workspace'
assert get('/').location=='/login'
assert get('/api/v1/opportunities').status_code==401
assert get('/index.html').status_code==404
for provider in identity.PROVIDERS:
    login(provider,True)
    assert get(api).status_code==401
    login(provider)
    assert get(api).json['saved']==[]
    assert get('/').status_code==200
    token=get('/').text.split('name="csrf" value="')[1].split('"')[0]
    assert post(api,json={}).status_code==403
    assert post(api,token,json={'saved':[1],'bids':{}}).status_code==204
    assert post('/logout',token).status_code==303
    assert get(api).status_code==401
login('apple')
assert get(api).json['saved']==[1]
with server.sqlite3.connect(server.DB) as db:
    db.execute('UPDATE sessions SET expires=0')
assert get(api).status_code==401
print('Provider, state, replay, nonce, account separation, CSRF, logout and expiry passed')
