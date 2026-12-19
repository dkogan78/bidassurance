"""Confidential OIDC clients. Never follow provider URLs supplied by a browser."""
import os
from functools import lru_cache
from urllib.parse import urlencode

import jwt
import requests

APPLE = 'https://appleid.apple.com'
LINKEDIN = 'https://www.linkedin.com/oauth'
GOOGLE = 'https://accounts.google.com'
PROVIDERS = {
    'google': (GOOGLE, GOOGLE+'/o/oauth2/v2/auth', 'https://oauth2.googleapis.com/token',
               'https://www.googleapis.com/oauth2/v3/certs'),
    'apple': (APPLE, APPLE+'/auth/authorize', APPLE+'/auth/token', APPLE+'/auth/keys'),
    'linkedin': (LINKEDIN, LINKEDIN+'/v2/authorization', LINKEDIN+'/v2/accessToken',
                 LINKEDIN+'/openid/jwks'),
}


def credentials(name):
    return tuple(os.getenv(name.upper() + suffix) for suffix in ('_CLIENT_ID', '_CLIENT_SECRET'))


def enabled(name, origin):
    return (name in PROVIDERS and all(credentials(name)) and
            (name != 'apple' or origin.startswith('https://')))


def authorize(name, callback, state, nonce):
    params = dict(client_id=credentials(name)[0], response_type='code',
                  redirect_uri=callback, state=state, nonce=nonce)
    # Apple code-only login needs no personal details or cross-site POST cookie.
    if name != 'apple':
        params['scope'] = 'openid profile'
    return PROVIDERS[name][1] + '?' + urlencode(params)


@lru_cache(maxsize=3)
def keys(url):
    return jwt.PyJWKClient(url, timeout=8)


def exchange(name, callback, code, nonce):
    issuer, _, endpoint, jwks = PROVIDERS[name]
    client, secret = credentials(name)
    response = requests.post(endpoint, data=dict(
        grant_type='authorization_code', client_id=client, client_secret=secret,
        redirect_uri=callback, code=code), timeout=12, allow_redirects=False)
    response.raise_for_status()
    token = response.json()['id_token']
    key = keys(jwks).get_signing_key_from_jwt(token).key
    claims = jwt.decode(token, key, algorithms=['RS256'], audience=client, issuer=issuer,
                        options={'require': ['exp', 'iat', 'sub', 'nonce'], 'strict_aud': True})
    if claims['nonce'] != nonce or not claims['sub'] or claims.get('azp', client) != client:
        raise ValueError('Invalid identity')
    return name + ':' + claims['sub'], str(claims.get('name') or name.title()+' user')[:60]
