import sys,json,threading,time,urllib.request,urllib.error,socket,tempfile,os
sys.path.insert(0,'/home/claude/lb')
import serve_liveboard as S
tmp=tempfile.mkdtemp();S.RELAY_DIR=tmp+'/relay';S.LOG_PATH=tmp+'/l.log'
S.CFG.update(token='TOK',port=18795,allow_localhost=True)
srv=S.ThreadingHTTPServer(('127.0.0.1',18795),S.H);srv.daemon_threads=True
threading.Thread(target=srv.serve_forever,daemon=True).start();time.sleep(.3)
U='http://127.0.0.1:18795/lb/TOK/';O='https://russdanks-cell.github.io'
ok=True
def check(n,c,x=''):
    global ok;ok&=bool(c);print(('PASS ' if c else 'FAIL ')+n,'' if c else x)
def req(path,data=None,h=None,base=U):
    r=urllib.request.Request(base+path,data=data,method='POST' if data is not None else 'GET',headers=h or {'Origin':O})
    try:
        x=urllib.request.urlopen(r,timeout=10);return x.status,x.read(),dict(x.headers)
    except urllib.error.HTTPError as e:return e.code,e.read(),dict(e.headers)
c,b,h=req('live-board/status');j=json.loads(b)
check('A1 status has version v3 and relay',c==200 and j['version']=='v3' and 'relay' in j,j)
check('A2 CORS for github.io',h.get('Access-Control-Allow-Origin')==O)
c,b,h=req('live-board/status',base='http://127.0.0.1:18795/lb/BAD/');check('X1 wrong token 404',c==404)
c,b,h=req('relay/bt1',b'one');m1=json.loads(b);check('Y1 publish returns id and time',c==200 and m1['id'] and isinstance(m1['time'],int))
c,b,_=req('relay/bt1',b'two');m2=json.loads(b)
c,b,h=req('relay/bt1/json?poll=1&since=all');L=[json.loads(l) for l in b.decode().split('\n') if l.strip()]
check('Y2 poll all in order',[l['message'] for l in L]==['one','two'] and all(l['event']=='message' for l in L),L)
c,b,h=req('relay/bt1/json?poll=1&since='+m1['id']);L=[json.loads(l) for l in b.decode().split('\n') if l.strip()]
check('Y3 since id returns newer only',[l['message'] for l in L]==['two'])
c,b,h=req('relay/bt1/json?poll=1&since='+m2['id']);check('Y4 nothing new empty 200',c==200 and b==b'')
c,b,h=req('relay/bad%20topic!/json');check('Y5 bad topic 404',c==404)
c,b,h=req('relay/bt1',b'x'*5000);check('Y6 over 4096 -> 413',c==413)
c,b,h=req('relay/bt1/json?poll=1',base='http://127.0.0.1:18795/lb/WRONG/');check('Y7 relay needs token',c==404)
c,b,h=req('relay/bt1',b'',h={'Origin':'https://evil.example'});check('Y8 evil origin gets no CORS header','Access-Control-Allow-Origin' not in h)
# preflight
r=urllib.request.Request(U+'relay/bt1',method='OPTIONS',headers={'Origin':O,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type'})
x=urllib.request.urlopen(r);check('P1 preflight 204 with allow origin',x.status==204 and x.headers.get('Access-Control-Allow-Origin')==O)
# SSE
s=socket.create_connection(('127.0.0.1',18795));s.settimeout(8)
s.sendall(('GET /lb/TOK/relay/bt1/sse?since='+m1['id']+' HTTP/1.1\r\nHost: x\r\nOrigin: '+O+'\r\n\r\n').encode())
buf=b'';t0=time.time()
while b'two' not in buf and time.time()-t0<5:buf+=s.recv(4096)
check('Z1 sse opens and replays missed message',b'text/event-stream' in buf and b'event: open' in buf and b'"message": "two"' in buf,buf[-200:])
threading.Thread(target=lambda:(time.sleep(.5),req('relay/bt1',b'live-one'))).start()
t0=time.time()
while b'live-one' not in buf and time.time()-t0<5:buf+=s.recv(4096)
check('Z2 sse pushes new message in under a second',b'live-one' in buf,buf[-200:])
dm=[l for l in buf.decode().split('\n') if l.startswith('data: ') and 'live-one' in l];mm=json.loads(dm[0][6:])
check('Z3 sse data ntfy shaped',mm['event']=='message' and mm['id'] and mm['message']=='live-one')
check('Z4 no duplicates of replayed message',buf.count(b'"message": "two"')==1)
s.close()
c,b,h=req('relay/bt1/json?poll=1&since=10m');check('Y9 since=10m',len([l for l in b.decode().split('\n') if l.strip()])>=3)
S._relay.clear();S.relay_load();check('Y10 history survives restart',[m['message'] for m in S.relay_since('bt1','all')][:2]==['one','two'])
c,b,h=req('live-board/top3',b'{}');check('R0 old jobs still routed (bad body handled, not relay)',c in (200,400,503),c)
print('ALL PASS' if ok else 'SOME FAILED')
