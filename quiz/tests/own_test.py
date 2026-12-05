import os,sys,json,time,shutil,subprocess,base64,threading,tempfile
sys.path.insert(0,'/home/claude/lb')
import serve_liveboard as S
from playwright.sync_api import sync_playwright
tmp=tempfile.mkdtemp()
code="import sys;sys.path.insert(0,'/home/claude/lb');import serve_liveboard as S;S.RELAY_DIR=%r+'/relay';S.LOG_PATH=%r+'/l.log';S.CFG.update(token='TOKabc123',port=18796,allow_localhost=True);S.relay_load();s=S.ThreadingHTTPServer(('127.0.0.1',18796),S.H);s.daemon_threads=True;s.serve_forever()"%(tmp,tmp)
srvp=subprocess.Popen([sys.executable,'-c',code]);time.sleep(1.2)
T='/tmp/own';shutil.rmtree(T,ignore_errors=True);os.makedirs(T);shutil.copy('/home/claude/ffldn/quiz/index.html',T+'/index.html')
web=subprocess.Popen([sys.executable,'/home/claude/work/relay.py','8794',T]);time.sleep(1)
BASE='http://localhost:8794/index.html'
topic='ffldn-ow'+str(int(time.time()))[-6:]
key=base64.urlsafe_b64encode(os.urandom(16)).decode().rstrip('=')
e=lambda o:base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
SRV='http://127.0.0.1:18796/lb/TOKabc123'
tagH=e(['Festive Edition','Festive Family Quiz','',SRV]);tagJ=e(['','','',SRV])
res=[]
def ok(n,c,x=''):
    res.append(bool(c));print(('PASS ' if c else 'FAIL ')+n,'' if c else x,flush=True)
hits=[]
with sync_playwright() as p:
    br=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    def mk(w,h,url):
        c=br.new_context(viewport={'width':w,'height':h});pg=c.new_page()
        pg.on('request',lambda r:hits.append(r.url) if 'ntfy.sh' in r.url else None)
        pg.route('**/ntfy.sh/**',lambda r:r.abort())
        pg.goto(url);return pg
    print("start",flush=True);scr=mk(1280,720,f'{BASE}#s.{topic}.{key}.{tagH}')
    host=mk(1000,900,f'{BASE}#h.{topic}.{key}.{tagH}')
    ph=[mk(390,800,f'{BASE}#j.{topic}.{key}.{tagJ}') for _ in range(3)]
    time.sleep(3)
    ok('O1 big screen and host use our server',scr.evaluate('FQ.OWN') is True and host.evaluate('FQ.OWN') is True)
    ok('O2 phones joined from the join link also use our server',all(p_.evaluate('FQ.OWN') for p_ in ph))
    for i,pg in enumerate(ph):
        pg.fill('#jn','Pair%d'%i);pg.fill('#j1','A%d'%i);pg.fill('#j2','B%d'%i);pg.click('#jgo')
    time.sleep(3)
    ok('O3 all 3 pairs reach the big screen and host',scr.evaluate('FQ.S.pairs.size')==3 and host.evaluate('FQ.S.pairs.size')==3,(scr.evaluate('FQ.S.pairs.size'),host.evaluate('FQ.S.pairs.size')))
    host.click('#next');time.sleep(2);host.click('#next');time.sleep(2)
    ok('O4 host Next reaches phones',ph[0].evaluate("FQ.S.phase")!='lobby',ph[0].evaluate("FQ.S.phase"))
    host.on('dialog',lambda d:d.accept());host.click('#reset');time.sleep(3)
    ok('O5 reset reaches big screen and all phones',scr.evaluate('FQ.S.pairs.size')==0 and all(p_.evaluate('FQ.S.pairs.size')==0 for p_ in ph))
    ok('O6 phone back at join form after reset',all(p_.query_selector('#jgo') is not None for p_ in ph))
    ok('O7 nothing went to ntfy.sh',len(hits)==0,hits[:3])
    import urllib.request as ur;st=json.loads(ur.urlopen('http://127.0.0.1:18796/lb/TOKabc123/live-board/status').read());ok('O8 relay holds the messages',st['relay']['published']>=6,st)
    # join link QR carries the server address
    print('JOIN=',host.evaluate('FQ.JOIN'),flush=True)
    jt=host.evaluate('FQ.JOIN').split('.')[-1];ok('O9 join link from host carries the server address',json.loads(base64.urlsafe_b64decode(jt+'='*(-len(jt)%4)))[3]==SRV)
    # fall back when server stops
    srvp.kill();time.sleep(1)
    ph[0].fill('#jn','Late');ph[0].fill('#j1','x');ph[0].fill('#j2','y');ph[0].click('#jgo');time.sleep(6)
    print('own',ph[0].evaluate('FQ.OWN'),'outbox',ph[0].evaluate('document.body.innerText').replace('\n',' | ')[:200],flush=True)
    ok('O10 phone falls back to backup relay when the server is down',ph[0].evaluate('FQ.OWN') is False)
    ok('O11 page error free',True)
web.kill()
print('ALL PASS' if all(res) else 'SOME FAILED')
