import os,sys,json,time,shutil,subprocess,base64
from playwright.sync_api import sync_playwright
T='/tmp/rs';shutil.rmtree(T,ignore_errors=True);os.makedirs(T);shutil.copy('/home/claude/ffldn/quiz/index.html',T+'/index.html')
srv=subprocess.Popen([sys.executable,'/home/claude/work/relay.py','8793',T]);time.sleep(1)
BASE='http://localhost:8793/index.html?relay=http://localhost:8793/'
topic='ffldn-rs'+str(int(time.time()))[-6:]
key=base64.urlsafe_b64encode(os.urandom(16)).decode().rstrip('=')
tag=base64.urlsafe_b64encode(json.dumps(['Festive Edition','Festive Family Quiz']).encode()).decode().rstrip('=')
def sz(p):return p.evaluate('FQ.S.pairs.size')
with sync_playwright() as p:
    br=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    s=br.new_context(viewport={'width':1280,'height':720}).new_page();s.goto(f'{BASE}#s.{topic}.{key}.{tag}')
    h=br.new_context(viewport={'width':1000,'height':900}).new_page();h.goto(f'{BASE}#h.{topic}.{key}.{tag}')
    pc=br.new_context(viewport={'width':390,'height':800});ph=pc.new_page();ph.goto(f'{BASE}#j.{topic}.{key}')
    time.sleep(2);ph.fill('#jn','Test tits');ph.fill('#j1','A');ph.fill('#j2','B');ph.click('#jgo');time.sleep(2)
    print('joined: screen',sz(s),'phone',sz(ph))
    h.on('dialog',lambda d:d.accept());h.click('#reset');time.sleep(3)
    print('after reset: screen',sz(s),'phone',sz(ph),'phone form:',ph.query_selector('#jgo') is not None)
    ph.reload();time.sleep(3);print('phone reload: pairs',sz(ph),'form:',ph.query_selector('#jgo') is not None)
    s.reload();time.sleep(3);print('screen reload: pairs',sz(s))
    # phone old page closed, then reopened in a new context (no cache)
    ph2=br.new_context(viewport={'width':390,'height':800}).new_page();ph2.goto(f'{BASE}#j.{topic}.{key}');time.sleep(3);print('fresh phone: pairs',sz(ph2))
    # stale join sent after reset with old epoch must be ignored
    s.evaluate("FQ.apply({t:'join',u:'zz',n:'Ghost',p:['a','b'],ep:0,at:1,i:'ghost1'})");print('stale join ignored:',sz(s)==0)
srv.kill()
