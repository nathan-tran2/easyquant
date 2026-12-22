# Regression tests for the risk tools: each check pins a known value or an invariant.
import asyncio,json
from playwright.async_api import async_playwright
import http.server,threading,functools
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8907),functools.partial(Q,directory='/home/claude/trade/site'));threading.Thread(target=srv.serve_forever,daemon=True).start()
CHECKS="""(()=>{const {S,stEval,stParse,stRender,rfNow,miRender,minvarW,MV8,$}=window.__t;const out=[],ok=(n,c,v)=>out.push([n,!!c,v]);
 // stress test: SPY 2008 worst drop about -55%, 60/40 about -33%, permanent portfolio about -15%
 const s=stEval({SPY:1},'2007-10-09','2009-03-09'),m=stEval({SPY:.6,IEF:.4},'2007-10-09','2009-03-09'),pp=stEval({SPY:.25,TLT:.25,GLD:.25,SHY:.25},'2007-10-09','2009-03-09');
 ok('stress SPY 2008 ~ -55%',s&&Math.abs(s.drop+.55)<.02,s&&s.drop);ok('stress 60/40 2008 ~ -33%',m&&Math.abs(m.drop+.33)<.03,m&&m.drop);ok('stress permanent 2008 shallower than 60/40',pp&&pp.drop>m.drop,pp&&pp.drop);
 ok('stress parse normalizes weights',JSON.stringify(stParse('spy 3, ief 1'))==JSON.stringify({SPY:.75,IEF:.25}),stParse('spy 3, ief 1'));
 const vx=stEval({VXUS:1},'2007-10-09','2009-03-09');ok('stress uses a stand-in fund before VXUS existed',vx&&vx.drop<-.4,vx&&vx.drop);
const grQ0=W=>{const s=W.map(w=>w.end).sort((a,b)=>a-b);return s[s.length>>1]};try{const T=window.__t,gR=[['2000-01',.01],['2000-02',.01],['2000-03',.01],['2000-04',.01]];ok('grow: zero years gives no windows',T.grCalc(gR,100,10,0,0).length===0);ok('grow: constant 1%/mo math',Math.abs(T.grCalc([['2000-01',.01]],100,10,1/12,0)[0].end-(100*1.01+10))<1e-9,T.grCalc([['2000-01',.01]],100,10,1/12,0)[0].end);
 ok('grow: fee lowers result',T.grCalc(gR.concat(gR.concat(gR)),1000,0,1,.01)[0].end<T.grCalc(gR.concat(gR.concat(gR)),1000,0,1,0)[0].end);
 const gf=T.grMonthly('ffus'),gs=T.grMonthly('spy');ok('grow: US market history from 1963',gf.length>700&&gf[0][0]==='1963-07',gf.length);ok('grow: SPY monthly from 1993',gs.length>390&&gs[0][0]<'1993-03',gs.length&&gs[0][0]);
 const g10=T.grCalc(gs,1000,100,10,.0003);ok('grow: SPY 10y windows sane',g10.length>250&&g10.every(w=>w.end>5000&&w.end<60000&&w.dd<=0&&w.dd>-.7),g10.length); const Wg=T.grCalc(gs,1000,100,10,.0003),w0=Wg[0],need=(50000-w0.grow)/w0.ann,chk=T.grCalc(gs.slice(0,120),1000,need,10,.0003)[0].end;ok('grow: goal math hits the goal exactly',Math.abs(chk-50000)<.01,chk);
 const I=T.grInfl();ok('grow: CPI loaded',I&&Math.abs(I['1980-03'])<.03&&I._last>-.01&&I._last<.02,I&&I._last);
 const Wr=T.grCalc(gs,1000,100,10,.0003,I);ok('grow: after inflation is lower',I&&grQ0(Wr)<grQ0(Wg),[grQ0(Wr),grQ0(Wg)]);
 const pl=T.miPause(10,'later'),pc=T.miPause(10,'cash');ok('pause: leaving cash in savings costs more than catching up',pl.length>400&&grQ0(pc.map(v=>({end:v})))<grQ0(pl.map(v=>({end:v})))&&grQ0(pc.map(v=>({end:v})))<0,[grQ0(pl.map(v=>({end:v}))),grQ0(pc.map(v=>({end:v})))]);
}catch(e){ok('grow block ran',false,String(e.stack).split(String.fromCharCode(10)).join(' ~ ').slice(0,400))}
 ok('stress parse rejects unknown tickers',stParse('ZZZZ 50')===null,stParse('ZZZZ 50'));
 // min-variance: weights sum to 1, respect the 35% cap, no negatives
 const i=S.data.tickers.SPY.c.length-1;
 const P={};MV8.forEach(k=>{const t=S.data.tickers[k],off=S.data.tickers.SPY.d.length-t.d.length;P[k]=Array(Math.max(0,off)).fill(NaN).concat(t.c)});
 const w=minvarW(P,i,MV8,.35),vals=Object.values(w),sum=vals.reduce((a,b)=>a+b,0);
 ok('min-var weights sum to 1',Math.abs(sum-1)<1e-6,sum);ok('min-var cap 35% and no shorts',vals.every(x=>x>=-1e-9&&x<=.35+1e-6),vals.map(x=>+x.toFixed(3)));
 // risk forecast: finite, sensible ranges, calm bond fund below stock fund
 const a=rfNow('SPY'),b=rfNow('SHY'),c=rfNow('NVDA');
 ok('risk forecast SPY finite',a&&isFinite(a.vol)&&isFinite(a.p),a&&[a.vol,a.p]);ok('risk vol in 3%..150%',[a,b,c].every(R=>R&&R.vol>.01&&R.vol<1.5),[a,b,c].map(R=>R&&+R.vol.toFixed(3)));
 ok('drop chance in 0..95%',[a,b,c].every(R=>R&&R.p>=0&&R.p<=.95),[a,b,c].map(R=>R&&+R.p.toFixed(3)));ok('NVDA riskier than SHY',c.vol>b.vol&&c.p>=b.p,[c.vol,b.vol]);
 // X-ray: risk shares sum to 1 (rendered table), mistakes panel: holding SPY from 2000 ends near $80k
 $('stw').value='SPY 60, IEF 40';stRender();const shares=[...document.querySelectorAll('#xrout tbody tr td:nth-child(3)')].map(td=>parseFloat(td.textContent));
 ok('x-ray risk shares sum ~100%',Math.abs(shares.reduce((x,y)=>x+y,0)-100)<=2,shares);
 $('mik').value='SPY';$('miy').value='2000';miRender();const first=document.querySelector('#miout tbody tr td:nth-child(2)').textContent.replace(/[$,]/g,'');
 ok('mistakes: SPY from 2000 hold ~$80k',Math.abs(+first-80015)<800,first);
 const rows=[...document.querySelectorAll('#miout > .scroll:first-child tbody tr td:nth-child(2)')].map(td=>+td.textContent.replace(/[$,]/g,''));ok('every mistake ends below staying invested',rows.slice(1).every(v=>v<rows[0]),rows);
 // live line and fair baseline exist
 ok('live holdout line shown',/frozen on Dec 18, 2026|Live since the rules were frozen/.test($('sblive').textContent),$('sblive').textContent.slice(0,60));
 ok('fair baseline row on scoreboard',S.res.table.some(r=>r.id==='bhexp'),S.res.table.map(r=>r.id).slice(0,5));
 return out})()"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto('http://127.0.0.1:8907/index.html#risk');await pg.wait_for_function("window.__eq.res&&window.__eq.res.table",timeout=300000);await pg.wait_for_timeout(1500)
    res=await pg.evaluate(CHECKS);bad=[r for r in res if not r[1]]
    for r in res:print(('PASS ' if r[1] else 'FAIL ')+r[0],'' if r[1] else r[2])
    print('errors',errs+[r[0] for r in bad])
    await b.close()
asyncio.run(main())
