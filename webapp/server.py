"""BidAssurance web app. The ingestion process has no access to the account store."""
import json
import os
import secrets
import sqlite3
import time
from pathlib import Path
from urllib.parse import urlsplit

from flask import Flask, abort, g, redirect, render_template, request, send_file
from waitress import serve
import identity

ROOT = Path(__file__).resolve().parent
DATA = Path(os.getenv('BID_DATA_DIR') or ROOT.parent / 'data')
DB = Path(os.getenv('AUTH_DB') or ROOT.parent / 'private' / 'accounts.sqlite3')
PORT = int(os.getenv('PORT', '8080'))
ORIGIN = os.getenv('APP_ORIGIN', f'http://localhost:{PORT}').rstrip('/')
SECURE = ORIGIN.startswith('https://')
if not SECURE and urlsplit(ORIGIN).hostname not in ('localhost', '127.0.0.1'):
    raise RuntimeError('HTTPS required outside localhost')
COOKIE = '__Host-bid' if SECURE else 'bid'
app = Flask(__name__, static_folder=None, template_folder='static')
app.config.update(MAX_CONTENT_LENGTH=65536, TRUSTED_HOSTS=[urlsplit(ORIGIN).hostname])
DB.parent.mkdir(parents=True, exist_ok=True)
with sqlite3.connect(DB) as conn:
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS flows(handle TEXT PRIMARY KEY, provider TEXT, state TEXT, nonce TEXT, expires INTEGER);
    CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY, account TEXT, label TEXT, csrf TEXT, expires INTEGER);
    CREATE TABLE IF NOT EXISTS workspaces(account TEXT PRIMARY KEY, content TEXT);
    """)
conn.close()


@app.before_request
def prepare():
    g.db = sqlite3.connect(DB)
    g.db.row_factory = sqlite3.Row
    g.user = g.db.execute('SELECT * FROM sessions WHERE id=? AND expires>?',
                          (request.cookies.get(COOKIE), time.time())).fetchone()
    if request.method == 'POST':
        if not g.user:
            abort(401)
        if request.form.get('csrf', request.headers.get('X-CSRF-Token')) != g.user['csrf']:
            abort(403)


@app.teardown_request
def close(_error):
    if 'db' in g:
        g.db.close()


@app.after_request
def headers(response):
    response.headers.update({'Cache-Control':'no-store', 'Referrer-Policy':'no-referrer',
        'X-Content-Type-Options':'nosniff',
        'Content-Security-Policy':"default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"})
    return response


@app.get('/')
def home():
    if not g.user:
        return redirect('/login')
    return render_template('index.html', user=g.user)


@app.get('/login')
def login():
    return render_template('login.html', failed='failed' in request.args,
                           providers={k:identity.enabled(k, ORIGIN) for k in identity.PROVIDERS})


def callback(name):
    return ORIGIN + '/auth/' + name + '/callback'


def cookie(response, key, value, ttl):
    response.set_cookie(key, value, httponly=True, secure=SECURE, samesite='Lax', max_age=ttl)
    return response


@app.get('/auth/<name>')
def start(name):
    if not identity.enabled(name, ORIGIN):
        abort(404)
    handle, state, nonce = [secrets.token_urlsafe(32) for _ in range(3)]
    with g.db:
        g.db.execute('DELETE FROM flows WHERE expires<=?', (time.time(),))
        g.db.execute('DELETE FROM sessions WHERE expires<=?', (time.time(),))
        g.db.execute('INSERT INTO flows VALUES(?,?,?,?,?)',(handle,name,state,nonce,time.time()+600))
    return cookie(redirect(identity.authorize(name,callback(name),state,nonce)), COOKIE+'-flow',handle,600)


@app.get('/auth/<name>/callback')
def finish(name):
    if not identity.enabled(name, ORIGIN):
        abort(404)
    with g.db:
        g.db.execute('BEGIN IMMEDIATE')
        flow = g.db.execute('SELECT * FROM flows WHERE handle=? AND provider=? AND state=? AND expires>?',
                            (request.cookies.get(COOKIE+'-flow'), name, request.args.get('state'),time.time())).fetchone()
        if flow:
            g.db.execute('DELETE FROM flows WHERE handle=?',(flow['handle'],))
    if not flow or not request.args.get('code') or 'error' in request.args:
        return redirect('/login?failed')
    try:
        account, label = identity.exchange(name,callback(name),request.args['code'],flow['nonce'])
    except Exception as exc:
        app.logger.warning('Login failed for %s (%s)', name, type(exc).__name__)
        return redirect('/login?failed')
    sid = secrets.token_urlsafe(32)
    with g.db:
        g.db.execute('DELETE FROM sessions WHERE id=?',(request.cookies.get(COOKIE),))
        g.db.execute('INSERT INTO sessions VALUES(?,?,?,?,?)',
                     (sid,account,label,secrets.token_urlsafe(32),time.time()+28800))
    response = cookie(redirect('/'), COOKIE, sid, 28800)
    response.delete_cookie(COOKIE+'-flow',secure=SECURE)
    return response


@app.post('/logout')
def logout():
    with g.db:
        g.db.execute('DELETE FROM sessions WHERE id=?',(g.user['id'],))
    response = redirect('/login',303)
    response.delete_cookie(COOKIE, secure=SECURE)
    return response


@app.route('/api/v1/workspace',methods=['GET','POST'])
def workspace():
    if not g.user:
        abort(401)
    if request.method == 'GET':
        row = g.db.execute('SELECT content FROM workspaces WHERE account=?',(g.user['account'],)).fetchone()
        return json.loads(row[0]) if row else {'saved':[], 'bids':{}}
    data = request.get_json()
    if not isinstance(data,dict) or not isinstance(data.get('bids'),dict) or not isinstance(data.get('saved'),list):
        abort(400)
    if any(type(i)!=int or i not in range(6) for i in data['saved']):
        abort(400)
    for key,bid in data['bids'].items():
        if key not in list('012345') or not isinstance(bid,dict) or not all(
                isinstance(bid.get(field),str) for field in ('amount','start','notes')):
            abort(400)
        try:
            if not 1 <= float(bid['amount']) <= 1000000:
                abort(400)
        except ValueError:
            abort(400)
    with g.db:
        g.db.execute('INSERT OR REPLACE INTO workspaces VALUES(?,?)',
                     (g.user['account'],json.dumps(data)))
    return '',204


@app.get('/api/v1/opportunities')
def feed():
    if not g.user:
        abort(401)
    path = DATA / 'opportunities.json'
    if not path.exists():
        abort(503)
    return send_file(path)


@app.get('/styles.css')
def styles():
    return send_file(ROOT/'static/styles.css')


@app.get('/app.js')
def script():
    if not g.user:
        abort(401)
    return send_file(ROOT/'static/app.js')


if __name__ == '__main__':
    print('Open '+ORIGIN,flush=True)
    serve(app, host=os.getenv('BIND','127.0.0.1'), port=PORT)
