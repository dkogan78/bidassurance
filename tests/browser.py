from playwright.sync_api import sync_playwright
import os
from pathlib import Path
import sys, tempfile, threading
from werkzeug.serving import make_server
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'webapp'))
tmp=tempfile.TemporaryDirectory()
origin='http://localhost:18271'
os.environ.update(AUTH_DB=tmp.name+'/test.db',APP_ORIGIN=origin,
                  GOOGLE_CLIENT_ID='test',GOOGLE_CLIENT_SECRET='test')
import server
server.identity.exchange=lambda *args: ('google:test','Test Contractor')
http=make_server('127.0.0.1',18271,server.app)
threading.Thread(target=http.serve_forever,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROMIUM'))
 t=b.new_page(viewport={'width':1300,'height':940})
 t.set_default_timeout(5000)
 errors=[]
 t.on('pageerror',lambda e:errors.append(str(e)))
 t.goto(origin)
 assert t.url.endswith('/login')
 server.identity.authorize=lambda name,callback,state,nonce:callback+"?code=test&state="+state
 t.click('a[href="/auth/google"]')
 t.wait_for_selector('article')
 for w in [360,768,1300]:
  t.set_viewport_size(dict(width=w,height=850))
  assert t.evaluate('document.documentElement.scrollWidth<=innerWidth'),w
 assert not errors,errors
 t.set_viewport_size(dict(width=375,height=750))
 t.select_option('#radius','5')
 assert t.locator('article').count()==3
 t.select_option('#type','Repair')
 assert t.locator('article').count()==1
 t.click('article .primary')
 t.fill('#amount','375')
 t.fill('#start',t.get_attribute('#start','min'))
 with t.expect_response(lambda r:r.request.method=='POST'):
  t.click('#submitBid')
 assert '$375.00' in t.inner_text('article')
 t.reload()
 t.click('#mine')
 t.click('article .primary')
 assert t.input_value('#amount')=='375'
 t.fill('#amount','325')
 with t.expect_response(lambda r:r.request.method=='POST'):
  t.click('#submitBid')
 assert '$325.00' in t.inner_text('article')
 t.click('article .primary')
 t.on('dialog',lambda d:d.accept())
 t.click('#withdraw')
 assert not t.locator('article').count()
 assert not errors,errors
 t.click('#publicBtn')
 t.wait_for_function("document.getElementById('checked').textContent.includes('Collected')")
 t.select_option('#status','all')
 assert t.locator('#results article').count()==len(t.request.get(origin+'/api/v1/opportunities').json()['rows'])
 assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
 t.click('#find')
 with t.expect_response(lambda r:r.request.method=='POST'):
  t.locator('.star').first.click()
 t.reload()
 t.click('#savedOnly')
 assert t.locator('#grid article').count()==1
 assert not errors,errors
 t.click('.account button')
 t.wait_for_url('**/login')
 assert t.request.get(origin+'/api/v1/workspace').status==401
http.shutdown()
