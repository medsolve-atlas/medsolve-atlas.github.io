"""Optional UI smoke test. From the project root use Python Playwright and Chromium.
Set CHROMIUM to a trusted browser binary if not using the default installation.
The server binds to loopback only. The browser uses a disposable profile.
"""
from playwright.sync_api import sync_playwright
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import json,os
manifest=json.loads(Path("dist/api/v1/manifest.json").read_text())
activity=json.loads(Path("dist/data/activity.json").read_text())
counts=manifest["statuses"]
expect=[manifest["problems"],counts["OPEN"],sum(counts.get(k,0) for k in ("SUBMITTED","UNDER REVIEW")),counts.get("SOLVED",0),len({e["author"] for e in activity if e.get("isAI")}),len({e["submission_id"] for e in activity if e.get("independent") and e["status"] in ("SOLVED","COMPUTATIONALLY VERIFIED")})]
expected_literature=json.loads(Path("dist/api/v1/agents.json").read_text())["queues"]["literature"]["count"]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
httpd=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory="dist"))
Thread(target=httpd.serve_forever,daemon=True).start()
base="http://127.0.0.1:"+str(httpd.server_port)+"/"
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
 for w,h,l in [(390,844,'ja-JP'),(1366,900,'en-US'),(320,690,'en-US'),(900,950,'ja-JP')]:
  ctx=b.new_context(locale=l,viewport={'width':w,'height':h},permissions=['clipboard-read','clipboard-write'])
  page=ctx.new_page()
  page.set_default_timeout(4800)
  errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
  page.on("response",lambda r:errors.append(r.url) if r.status>=400 else None)
  def check(label):
   overflow=page.evaluate('document.documentElement.scrollWidth-innerWidth')
   assert overflow<=2,(w,label,overflow)

   assert not errors,errors
  page.goto(base);page.locator('.metric-value').first.wait_for()
  assert page.locator('.metric-value').all_inner_texts()==[format(n,',') for n in expect]
  check("home")
  page.locator('.spotlight a').first.click()
  page.locator('#leaves').wait_for()
  assert 'MS-L002' in page.url
  assert page.locator('#mean').inner_text()=='929.29'
  check('star')
  page.locator('#leaves').press("Home")
  assert page.locator('#mean').inner_text()=='1'
  page.locator(".spotlight [data-copy]").click()
  page.wait_for_function('async()=> (await navigator.clipboard.readText()).includes("artifacts/star/proof.md")')
  page.goto(base+'#/agents')
  page.locator('.launcher').wait_for()
  check('agents')
  for key in ['review','propose','proof','benchmark','literature']:
   page.locator(f'.launcher a[href*="task={key}"]').click()
   page.locator(f'.launcher [data-copy="{key}"]').click()
   assert page.locator('#prompt-preview').input_value()==page.evaluate('navigator.clipboard.readText()')
  page.locator('#lang').click();page.locator('#theme').click()
  check('other')
  page.goto(base+'#/problem/MS-L003')
  page.locator('math').first.wait_for()
  page.locator('.handoff [data-copy]').click()
  assert 'problems/MS-L003.json' in page.evaluate('navigator.clipboard.readText()')
  check('open')
  page.goto(base+'#/problems?origin=literature&status=OPEN')
  page.locator('#results .list-row').first.wait_for()
  assert page.locator('#results .list-row').count()==min(40,expected_literature)
  page.goto(base+'#/gaps?source=SBU&need=review');page.locator('.gap-row').first.wait_for()
  assert page.locator('.gap-row').count()==25
  page.goto(base+'#/agents?task=%3Cscript%3E');page.locator('.launcher').wait_for()
  assert page.locator('.launcher script').count()==0
  page.goto(base+'artifacts/star/');page.locator('math').first.wait_for();check('paper')
  print(w,l,'ok')
  ctx.close()
 b.close()
