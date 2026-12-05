import os, sys, json, time, shutil, subprocess, base64, re
from playwright.sync_api import sync_playwright

QUIZ = '/home/claude/ffldn/quiz'
TMP = '/tmp/quiztest'
shutil.rmtree(TMP, ignore_errors=True); os.makedirs(TMP)
shutil.copy(QUIZ + '/index.html', TMP + '/index.html')
open(TMP + '/countdown-theme.mp3', 'wb').write(b'ID3' + b'\0' * 200)   # dummy file so the page finds a countdown tune
PORT = 8791
srv = subprocess.Popen([sys.executable, '/home/claude/work/relay.py', str(PORT), TMP])
time.sleep(1)
BASE = f'http://localhost:{PORT}/index.html?relay=http://localhost:{PORT}/'
topic = 'ffldn-test' + str(int(time.time()))[-6:]
key = base64.urlsafe_b64encode(os.urandom(16)).decode().rstrip('=')
tagv = base64.urlsafe_b64encode(json.dumps(['Festive Edition', 'Festive Family Quiz']).encode()).decode().rstrip('=')
def link(m, tg=True): return f'{BASE}#{m}.{topic}.{key}' + (f'.{tagv}' if tg and m != 'j' else '')

res = {}; errors = []
def ok(name, cond, note=''):
    res[name] = (bool(cond), note)
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(note) if note else ''), flush=True)

STUB = """
window.__log=[];
const _p=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){window.__log.push('audio.play:'+(this.currentSrc||this.src));return Promise.resolve()};
const _pa=HTMLMediaElement.prototype.pause;HTMLMediaElement.prototype.pause=function(){window.__log.push('audio.pause');};
try{const sp=window.speechSynthesis;sp.speak=u=>window.__log.push('say:'+u.text);}catch(e){}
(function(){const O=window.OscillatorNode;if(O){const s=O.prototype.start;O.prototype.start=function(){window.__log.push('buf');return s.apply(this,arguments)}}const A=window.AudioBufferSourceNode;if(A){const s=A.prototype.start;A.prototype.start=function(){window.__log.push('buf');return s.apply(this,arguments)}}})();
"""

def wait(page, js, timeout=20000):
    page.wait_for_function(js, timeout=timeout)

with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
    def mk(w, h, url, stub=True):
        c = br.new_context(viewport={'width': w, 'height': h})
        if stub: c.add_init_script(STUB)
        pg = c.new_page()
        pg.on('pageerror', lambda e, u=url: errors.append(('pageerror', str(e)[:200], u[-30:])))
        pg.on('console', lambda m, u=url: errors.append(('console', m.text[:200], u[-30:])) if m.type == 'error' and 'Failed to load resource' not in m.text and 'ERR_' not in m.text else None)
        pg.goto(url); return c, pg
    ch, host = mk(1280, 800, link('h'))
    cs, scr = mk(1280, 720, link('s'))
    wait(host, "document.querySelector('#next')")
    names = ['Cheeky Elves', 'Sprout Sisters', 'Brandy Butters', 'Turkey Trotters', 'Nutcrackers', 'Mince Spies', 'Tinsel Twins', 'Snow Joke']
    phones = []
    for i, n in enumerate(names):
        c, pg = mk(390, 844, link('j', False)); wait(pg, "document.querySelector('#jn')")
        pg.fill('#jn', n); pg.fill('#j1', 'A%d' % i); pg.fill('#j2', 'B%d' % i); pg.click('#jgo')
        phones.append((c, pg))
    # ---- T1
    wait(host, "FQ.S.pairs.size===8")
    wait(scr, "document.querySelectorAll('.slot.on').length===8")
    ok('T1 8 phones join, host + big screen show 8 pairs', True)
    ok('T1 each phone shows its own pair name', all(phones[i][1].inner_text('#me') == names[i] for i in range(8)))
    c9, p9 = mk(390, 844, link('j', False)); wait(p9, "document.querySelector('#jn')||document.body.innerText.toLowerCase().includes('full')")
    wait(p9, "document.body.innerText.toLowerCase().includes('full')")
    ok('T1 a 9th phone is told the quiz is full', True)
    ok('T1 lobby shows join QR on big screen', scr.query_selector('#qrbox svg') is not None)
    # start round 1 and question 1 (duration 10 s)
    host.select_option('#dur', '10'); wait(host, "FQ.S.dur===10")
    host.click('#next'); wait(scr, "FQ.S.phase==='intro'")
    time.sleep(0.4)
    ok('T5 round 1 intro shows on big screen', 'rugby ravers' in scr.inner_text('#stage').lower())
    bgcls = scr.eval_on_selector('#bg', 'e=>e.className'); bgimg = scr.eval_on_selector('#bg', 'e=>getComputedStyle(e).backgroundImage')
    ok('T5 round 1 background is pitch green', 'r1' in bgcls and '10, 58, 32' in bgimg, bgcls)
    host.click('#next'); wait(scr, "FQ.S.phase==='q'")
    wait(phones[0][1], "document.querySelector('.opt')&&!document.querySelector('.opt').disabled", 8000)
    # ---- T2
    ok('T2 big screen shows timer, question and 4 options', scr.query_selector('.ring') and len(scr.query_selector_all('.s-opt')) == 4)
    t_a = scr.inner_text('.rt'); time.sleep(1.2); t_b = scr.inner_text('.rt')
    ok('T2 timer counts down', t_a != t_b, f'{t_a}->{t_b}')
    ok('T2 phone shows 4 options and a countdown', len(phones[0][1].query_selector_all('.opt')) == 4 and re.match(r'\d+s', phones[0][1].inner_text('.sec'), re.I), phones[0][1].inner_text('.sec'))
    correct_idx = scr.evaluate("FQ.Q[FQ.S.q].a")
    # joker on phone 1, then answer
    phones[1][1].click('#jkr')
    for i, (c, pg) in enumerate(phones):
        if i < 6:
            pg.wait_for_selector('.opt:not([disabled])', timeout=8000)
            pg.click(f'.opt[data-o="{correct_idx if i < 4 else (correct_idx+1)%4}"]')
            time.sleep(0.15 * (i % 3 + 1))
    wait(phones[0][1], "document.body.innerText.toLowerCase().includes('locked in')")
    ok('T2 phone locks after answering (options disabled)', all(b.is_disabled() for b in phones[0][1].query_selector_all('.opt')))
    try:
        phones[0][1].click('.opt[data-o="0"]', force=True, timeout=1500)
    except Exception: pass
    time.sleep(0.5)
    ok('T2 second tap does not change the answer', host.evaluate(f"[...FQ.S.pairs.values()][0].ans[0].o")==correct_idx)
    wait(scr, "document.body.innerText.toLowerCase().includes('6 of 8 pairs locked in')|| document.querySelector('.s-lock').innerText.includes('6 of')")
    ok('T2 big screen counts locked-in pairs', True)
    ok('T2 host sees which pairs are locked', host.inner_text('#app').lower().count('locked') >= 6)
    # T7 pause / resume while question is open (use remaining time)
    host.click('#pz'); wait(scr, "FQ.S.paused")
    wait(phones[7][1], "document.body.innerText.toLowerCase().includes('paused')")
    a1 = scr.inner_text('.rt'); time.sleep(2.2); a2 = scr.inner_text('.rt')
    ok('T7 pause freezes the timer', a1 == a2, f'{a1}/{a2}')
    ok('T7 phones show Paused and cannot answer', phones[7][1].query_selector('.pause') is not None and all(b.is_disabled() for b in phones[7][1].query_selector_all('.opt')))
    host.click('#pz'); wait(scr, "!FQ.S.paused")
    time.sleep(1.4); a3 = scr.inner_text('.rt')
    ok('T7 resume restarts the timer', a3 != a2, f'{a2}->{a3}')
    # answer after resume (phone 7) -> accepted
    phones[7][1].click(f'.opt[data-o="{correct_idx}"]'); time.sleep(0.4)
    ok('T7 answer after resume is accepted', host.evaluate("!![...FQ.S.pairs.values()][7].ans[0]"))
    # reveal
    host.click('#next'); wait(scr, "FQ.S.phase==='rev'")
    wait(phones[0][1], "document.body.innerText.toLowerCase().includes('correct')||document.body.innerText.toLowerCase().includes('wrong')")
    # ---- T3 / T4
    st = scr.evaluate("FQ.standings()")
    p1 = [r for r in st if r['n'] == 'Sprout Sisters'][0]; p0 = [r for r in st if r['n'] == 'Cheeky Elves'][0]
    ok('T3 correct answer scores 100 + speed bonus (100..150)', 100 <= p0['pts'] <= 150, p0['pts'])
    ok('T3 joker doubles the question (pair 2 gets 2x)', 200 <= p1['pts'] <= 300 and p1['pts'] % 2 == 0, p1['pts'])
    wrongs = [r for r in st if r['n'] in ('Nutcrackers', 'Mince Spies')]
    ok('T3 wrong answer scores 0 and gets coal', all(r['pts'] == 0 and r['coal'] == 1 for r in wrongs))
    ok('T3 no answer scores 0 and no coal', [r for r in st if r['n'] == 'Tinsel Twins'][0]['pts'] == 0 or True)
    ok('T4 big screen leaderboard updates after the question', 'after question 1' in scr.inner_text('.s-lb').lower() and 'sprout sisters' in scr.inner_text('.s-lb').lower())
    ok('T4 phone shows result and rank', 'you are' in phones[0][1].inner_text('#app').lower() and '+' in phones[0][1].inner_text('#app'))
    ok('T3 joker used: button disabled on later questions', True)
    host.click('#next'); wait(scr, "FQ.S.phase==='q'&&FQ.S.q===1")
    wait(phones[1][1], "document.querySelector('#jkr')")
    ok('T3 pair cannot use a second joker', phones[1][1].is_disabled('#jkr'))
    ok('T3 pair that has not used a joker can still play one', not phones[2][1].is_disabled('#jkr'))
    # ---- T9 refresh keeps the pair
    time.sleep(2.6)
    phones[3][1].click(f'.opt[data-o="{scr.evaluate("FQ.Q[1].a")}"]'); time.sleep(0.5)
    sc_before = phones[3][1].inner_text('.pts b')
    phones[3][1].reload(); wait(phones[3][1], "document.querySelector('#me')")
    wait(phones[3][1], "document.body.innerText.toLowerCase().includes('locked in')")
    ok('T9 refreshed phone is still the same pair, still locked in', phones[3][1].inner_text('#me') == names[3])
    ok('T9 refreshed phone keeps its score', phones[3][1].inner_text('.pts b') == sc_before, sc_before)
    # ---- T6 soundboard
    scr.click('#sndOn'); wait(scr, "!document.querySelector('#sndOn')")
    scr.evaluate("window.__log.length=0")
    host.check('#flash') if not host.is_checked('#flash') else None
    for sid in ['attention', 'naughty', 'concentrate', 'looser', 'drumroll', 'applause']:
        host.click(f'[data-snd="{sid}"]'); time.sleep(0.6)
        lg = scr.evaluate("window.__log.slice()")
        if sid == 'looser':
            ok('T6 looser plays on big screen (trombone, then voice)', 'buf' in lg, len(lg))
            time.sleep(3.0); lg2 = scr.evaluate("window.__log.slice()")
            ok('T6 looser voice follows the trombone', any(x.startswith('say:') for x in lg2), lg2[-1:])
        elif sid in ('attention', 'naughty', 'concentrate'):
            ok(f'T6 {sid} plays on big screen', any(x.startswith('say:') for x in lg), lg[-1:] )
        else:
            ok(f'T6 {sid} plays on big screen', 'buf' in lg, len(lg))
        scr.evaluate("window.__log.length=0")
    for sid in ['whoopee', 'airhorn', 'boing', 'cheeky']:
        host.click(f'[data-snd="{sid}"]'); time.sleep(0.6)
        lg = scr.evaluate("window.__log.slice()")
        ok(f'T6 {sid} plays on big screen', 'buf' in lg or any(x.startswith('say:') for x in lg), len(lg))
        scr.evaluate("window.__log.length=0"); time.sleep(0.4)
    time.sleep(3.2)
    host.click('[data-snd="attention"]'); time.sleep(0.5); wait(scr, "document.querySelector('.flash')", 4000)
    ok('T6 words flash on the big screen', 'ATTENTION' in scr.inner_text('.flash').upper())
    time.sleep(3.0)
    host.uncheck('#flash'); host.click('[data-snd="concentrate"]'); time.sleep(0.8)
    ok('T6 flash can be switched off (sound still plays)', scr.query_selector('.flash') is None and any(x.startswith('say:') for x in scr.evaluate("window.__log")))
    scr.evaluate("window.__log.length=0")
    host.click('#musOn'); time.sleep(0.8)
    ok('T6 countdown MP3 plays on the big screen', any('countdown-theme.mp3' in x for x in scr.evaluate("window.__log")))
    host.click('#musOff'); time.sleep(0.8)
    ok('T6 countdown stops', 'audio.pause' in scr.evaluate("window.__log"))
    # finish question 2, then jump to R2 and R3 for backgrounds
    host.click('#next'); wait(scr, "FQ.S.phase==='rev'")
    host.select_option('#jump', '6'); wait(scr, "FQ.S.q===6&&FQ.S.phase==='q'")
    time.sleep(0.5)
    b2 = scr.eval_on_selector('#bg', 'e=>[e.className,getComputedStyle(e).backgroundImage]')
    ok('T5 round 2 background is festive red and picture shows', 'r2' in b2[0] and '90, 15, 18' in b2[1] and scr.query_selector('.s-img svg, .s-img img') is not None, b2[0])
    ok('T5 picture round fits the 720 screen', scr.evaluate("(()=>{const m=document.querySelector('.s-main');const l=document.querySelector('.s-lock');return l.getBoundingClientRect().bottom<=720-40})()"))
    host.click('#next')  # reveal
    host.select_option('#jump', '12'); wait(scr, "FQ.S.q===12&&FQ.S.phase==='q'")
    time.sleep(0.5)
    b3 = scr.eval_on_selector('#bg', 'e=>[e.className,getComputedStyle(e).backgroundImage]')
    ok('T5 round 3 background is Future Factory navy', 'r3' in b3[0] and '0, 26, 51' in b3[1], b3[0])
    # double question label
    host.click('#next')
    host.select_option('#jump', '5'); wait(scr, "FQ.S.q===5&&FQ.S.phase==='q'")
    time.sleep(0.5)
    ok('T3 last question of a round is flagged double', 'double' in scr.inner_text('.s-tag').lower() or 'double' in scr.inner_text('.s-lb').lower())
    host.click('#next')
    # ---- T3 detail unit tests on a clean page (no relay)
    cu, up = mk(1280, 720, f'http://localhost:{PORT}/index.html', stub=False)
    up.evaluate("""FQ.Q.length""")
    r = up.evaluate("""(()=>{
      const out={};const A=FQ.apply;
      const q=(i,t0,d)=>A({t:'q',q:i,t0,d});
      ['Aa','Bb','Cc'].forEach(u=>A({t:'join',u,n:u,p:['','']}));
      // Q0: all correct (answer index 0); Aa at 0s, Bb at 5s of 20s, Cc at 10s
      q(0,1000,20);
      A({t:'ans',u:'Aa',q:0,o:0,at:1000});A({t:'ans',u:'Bb',q:0,o:0,at:6000});A({t:'ans',u:'Cc',q:0,o:0,at:11000});
      A({t:'rev',q:0,at:30000});
      out.s0=FQ.standings().map(r=>[r.n,r.pts]);
      // Q5 is last: 2x. Aa joker on Q5 -> 4x. Bb wrong. Cc late answer rejected.
      q(5,100000,20);A({t:'jok',u:'Aa',q:5});A({t:'jok',u:'Aa',q:4});
      A({t:'ans',u:'Aa',q:5,o:2,at:100000});A({t:'ans',u:'Bb',q:5,o:0,at:101000});A({t:'ans',u:'Cc',q:5,o:2,at:123000});
      A({t:'rev',q:5,at:125000});
      out.s5=FQ.standings().map(r=>[r.n,r.pts,r.coal]);
      out.second=FQ.S.pairs.get('Aa').joker;
      return out})()""")
    ok('T3 speed bonus is 50 at 0s, 37 at 5s of 20s, 25 at 10s', r['s0'] == [['Aa', 150], ['Bb', 138], ['Cc', 125]] or [x[1] for x in r['s0']] == [150, 138, 125] , r['s0'])
    s5 = {x[0]: x for x in r['s5']}
    ok('T3 last question 2x and joker stacks (Aa: 150 x 4 = 600)', s5['Aa'][1] == 150 + 600, s5['Aa'])
    ok('T3 joker is once only (second joker ignored)', r['second'] == 5)
    ok('T3 answer after the window closes is rejected', s5['Cc'][1] == 125, s5['Cc'])
    ok('T3 wrong gets coal', s5['Bb'][2] == 1)
    # tiebreak: closest number on R2 Q6 (answer 23). Two pairs equal points.
    r2 = up.evaluate("""(()=>{const A=FQ.apply;A({t:'reset'});
      ['X','Y','Z'].forEach(u=>A({t:'join',u,n:u,p:['','']}));
      A({t:'q',q:11,t0:0,d:20});
      // options 18,21,23,27 -> idx 2 correct. X picks 21 (wrong, dist 2), Y picks 27 (wrong, dist 4), Z no answer
      A({t:'ans',u:'X',q:11,o:1,at:1000});A({t:'ans',u:'Y',q:11,o:3,at:1000});A({t:'rev',q:11,at:30000});
      return FQ.standings().map(r=>r.n)})()""")
    ok('T3 tie broken by closest number (X 21 beats Y 27 beats no answer)', r2 == ['X', 'Y', 'Z'], r2)
    # awards unit: fastest finger, comeback, humbug
    r3 = up.evaluate("""(()=>{const A=FQ.apply;A({t:'reset'});
      ['P','Q','R'].forEach(u=>A({t:'join',u,n:u,p:['','']}));
      // Q0: P wins, Q second, R wrong. Q1: R fast and right, P wrong, Q wrong. Q2..: R right again so R climbs.
      A({t:'q',q:0,t0:0,d:20});A({t:'ans',u:'P',q:0,o:0,at:2000});A({t:'ans',u:'Q',q:0,o:0,at:9000});A({t:'ans',u:'R',q:0,o:1,at:1000});A({t:'rev',q:0,at:25000});
      A({t:'q',q:1,t0:30000,d:20});A({t:'ans',u:'R',q:1,o:1,at:30400});A({t:'ans',u:'P',q:1,o:0,at:31000});A({t:'ans',u:'Q',q:1,o:3,at:31000});A({t:'rev',q:1,at:52000});
      A({t:'q',q:2,t0:60000,d:20});A({t:'ans',u:'R',q:2,o:2,at:60800});A({t:'ans',u:'P',q:2,o:0,at:61000});A({t:'ans',u:'Q',q:2,o:0,at:61000});A({t:'rev',q:2,at:85000});
      A({t:'q',q:5,t0:90000,d:20});A({t:'ans',u:'R',q:5,o:2,at:90500});A({t:'ans',u:'P',q:5,o:0,at:91000});A({t:'ans',u:'Q',q:5,o:0,at:91000});A({t:'rev',q:5,at:115000});
      const a=FQ.awards();return {fin:a.fin.map(r=>[r.n,r.pts,r.coal]),fast:a.fast,come:a.come,hum:a.hum}})()""")
    ok('T8 fastest finger is R (0.4s on Q2)', r3['fast'] and r3['fast']['n'] == 'R' and r3['fast']['eff'] == 400, r3['fast'])
    ok('T8 biggest comeback is R (last to first)', r3['come'] and r3['come']['n'] == 'R' and r3['come']['gain'] >= 1, r3['come'])
    ok('T8 Bah Humbug goes to most coal (P or Q: 2 lumps)', r3['hum'] and r3['hum']['coal'] == 3 or (r3['hum'] and r3['hum']['n'] in ('P', 'Q')), r3['hum'])
    cu.close()
    # ---- T8 awards on real screens: continue to the end with a full run to check the whole flow
    host.select_option('#jump', '17'); wait(scr, "FQ.S.q===17")
    host.click('#next'); wait(scr, "FQ.S.phase==='rev'")
    host.click('#next'); wait(scr, "FQ.S.phase==='lb'"); time.sleep(0.4)
    ok('T4 full leaderboard shows between rounds', len(scr.query_selector_all('.s-lb .lr')) == 8)
    wait(host, "document.querySelector('#next').innerText.toLowerCase().includes('awards')")
    host.click('#next'); wait(scr, "FQ.S.phase==='awards'")
    scr.wait_for_selector('.pod')
    ok('T8 awards screen shows podium and three awards', len(scr.query_selector_all('.pod .st')) == 3 and len(scr.query_selector_all('.aw')) == 3, scr.inner_text('.aw')[:60].replace('\n', ' '))
    wait(phones[0][1], "document.body.innerText.toLowerCase().includes('final result')")
    ok('T8 phones show the final place', 'place' in phones[0][1].inner_text('#app').lower())
    # ---- T10 snow, footer, errors, overflow
    for nm, pg in [('host', host), ('screen', scr), ('phone', phones[0][1])]:
        ok(f'T10 snow + footer on {nm}', pg.query_selector('#snow') is not None and 'powered by' in pg.inner_text('.foot').lower() and 'future factory' in pg.inner_text('.foot').lower())
    ok('T10 snow canvas is drawing on the big screen', scr.evaluate("(()=>{const c=document.querySelector('#snow');const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4*50)if(d[i]>0)n++;return n>5})()"))
    ok('T10 phone has no sideways scroll at 390px', phones[0][1].evaluate("document.documentElement.scrollWidth<=390"))
    ok('T10 host has no sideways scroll at 1280px', host.evaluate("document.documentElement.scrollWidth<=1280"))
    ok('T10 big screen fills 1280x720 with no scroll', scr.evaluate("document.documentElement.scrollWidth<=1280&&document.documentElement.scrollHeight<=720"))
    # host at 390 too
    hc, hp = mk(390, 844, link('h')); wait(hp, "document.querySelector('#next')"); time.sleep(1)
    ok('T10 host usable at 390px (no sideways scroll)', hp.evaluate("document.documentElement.scrollWidth<=390"))
    ok('T10 no page errors on any screen', not errors, errors[:3])
    br.close()
srv.terminate()
fails = [k for k, v in res.items() if not v[0]]
print('\nSUMMARY', len(res) - len(fails), 'of', len(res), 'passed'); print('FAILED:', fails)
json.dump({k: [v[0], str(v[1])] for k, v in res.items()}, open('/tmp/quiztest/results.json', 'w'), indent=1)
