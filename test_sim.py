# Unit tests for the core money math in sim(pos, test, cost): cash interest, borrowing, shorting, costs.
import asyncio
from playwright.async_api import async_playwright
import http.server,threading,functools
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8912),functools.partial(Q,directory='/home/claude/trade/site'));threading.Thread(target=srv.serve_forever,daemon=True).start()
CHECKS="""(()=>{const {sim}=window.__t,out=[],ok=(n,c,v)=>out.push([n,!!c,v]),near=(a,b,t=1e-9)=>Math.abs(a-b)<t;
 const N=252,test=Array.from({length:N},(_,i)=>({nx:i%2?0.01:-0.005,rf:0.0002}));const prod=f=>test.reduce((v,r,i)=>v*(1+f(r,i)),1);
 const end=s=>s.E[s.E.length-1];
 let s=sim(test.map(()=>0),test,0);ok('all cash earns the T-bill rate',near(end(s),prod(r=>r.rf)),[end(s),prod(r=>r.rf)]);
 s=sim(test.map(()=>1),test,0);ok('fully invested earns the market, no cash interest',near(end(s),prod(r=>r.nx)),[end(s),prod(r=>r.nx)]);
 s=sim(test.map(()=>0.5),test,0);ok('half invested: half market + half T-bill',near(end(s),prod(r=>.5*r.nx+.5*r.rf)),end(s));
 s=sim(test.map(()=>2),test,0);ok('2x pays T-bill + 1%/yr on the borrowed half',near(end(s),prod(r=>2*r.nx-(r.rf+.01/252))),end(s));
 s=sim(test.map(()=>-1),test,0);ok('short earns no cash interest',near(end(s),prod(r=>-r.nx)),end(s));
 const c=5e-4;s=sim(test.map(()=>1),test,c);ok('one-time cost on entry',near(end(s),prod((r,i)=>r.nx-(i===0?c:0))),[end(s)]);
 const alt=test.map((_,i)=>i%2);s=sim(alt,test,c);ok('cost on every position change',near(end(s),prod((r,i)=>alt[i]*r.nx+(1-alt[i])*r.rf-(i===0?(alt[0]?c:0):Math.abs(alt[i]-alt[i-1])*c))),end(s));
 s=sim(test.map(()=>1),test,0);ok('max drawdown is negative and finite',s.mdd<0&&isFinite(s.mdd),s.mdd);
 const t0=test.map(r=>({nx:r.nx}));s=sim(t0.map(()=>0),t0,0);ok('missing rf means cash earns 0',near(end(s),1),end(s));
 return out})()"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto('http://127.0.0.1:8912/index.html');await pg.wait_for_function("window.__t",timeout=240000)
    res=await pg.evaluate(CHECKS)
    for r in res:print(('PASS ' if r[1] else 'FAIL ')+r[0],'' if r[1] else r[2])
    print('errors',errs+[r[0] for r in res if not r[1]])
    await b.close()
asyncio.run(main())
