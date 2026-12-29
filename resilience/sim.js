// Critical part resilience simulator: Monte Carlo engine (mirrors engine.py)
function rng(seed){let a=seed>>>0;return()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function lognorm(r,mean,cv){const s=Math.sqrt(Math.log(1+cv*cv)),m=Math.log(mean)-s*s/2;const z=Math.sqrt(-2*Math.log(1-r()))*Math.cos(2*Math.PI*r());return Math.exp(m+s*z)}
function expo(r,mean){return -Math.log(1-r())*mean}
function disruptions(r,rate,days,T){const out=[];if(rate<=0)return out;let t=0;for(;;){t+=expo(r,365/rate);if(t>=T)return out;const d=lognorm(r,days,0.5);out.push([t,t+d]);t+=d}}
function deliver(t,lt,iv){let cur=t,rem=lt;for(const [s,e] of iv){if(e<=cur)continue;if(s<=cur){cur=e;continue}if(s<cur+rem){rem-=s-cur;cur=e;continue}break}return cur+rem}
function simulate(strategy,S,p,years,seed){
  const r=rng(seed),T=years*365;
  const A=disruptions(r,p.disRate,p.disDays,T),B=disruptions(r,p.disRate,p.disDays,T);
  const fails=[];let t=0;const rate=p.units*p.lam/365;if(rate>0)for(;;){t+=expo(r,1/rate);if(t>=T)break;fails.push(t)}
  const down=new Float64Array(years),buy=new Float64Array(years),area=new Float64Array(years);
  const span=(arr,a,b,w)=>{while(a<b){const y=Math.floor(a/365);if(y>=years)break;const y1=Math.min(b,(y+1)*365);arr[y]+=w*(y1-a);a=y1}};
  let onhand=S,last=0;const waiting=[],pend=[];
  const arrive=at=>{span(area,last,at,onhand);last=at;if(waiting.length){span(down,waiting.shift(),at,1)}else onhand++};
  for(const f of fails){
    pend.sort((x,y)=>x-y);while(pend.length&&pend[0]<=f)arrive(pend.shift());
    span(area,last,f,onhand);last=f;
    let da=deliver(f,lognorm(r,p.lt,p.ltCv),A),price=0;
    if(strategy==='dual'){const db=deliver(f,lognorm(r,p.lt,p.ltCv),B);da=Math.min(da,db);price=p.cost*p.dualPrem}
    else if(strategy==='backup'){const db=deliver(f,lognorm(r,p.bkLt,p.ltCv),B);if(da>f+2*p.lt&&db<da){da=db;price=p.cost*p.bkPrem}}
    buy[Math.min(Math.floor(f/365),years-1)]+=price;pend.push(da);
    if(onhand>0)onhand--;else waiting.push(f);
  }
  pend.sort((x,y)=>x-y);while(pend.length&&pend[0]<T)arrive(pend.shift());
  span(area,last,T,onhand);for(const w of waiting)span(down,w,T,1);
  const fee=strategy==='dual'?p.dualFee:strategy==='backup'?p.bkFee:0;
  const tot=new Float64Array(years);let sum=0,sd=0,out=0,sh=0,sp=0,sdc=0;
  for(let y=0;y<years;y++){const h=area[y]/365*p.cost*p.hold;tot[y]=h+buy[y]+down[y]*p.down+fee;sum+=tot[y];sd+=down[y];if(down[y]>0)out++;sh+=h;sp+=buy[y];sdc+=down[y]*p.down}
  const sorted=Array.from(tot).sort((a,b)=>a-b),k=Math.max(1,Math.floor(years/20));let tail=0;for(let i=years-k;i<years;i++)tail+=sorted[i];
  return{strategy,S,exp:sum/years,tail:tail/k,down:sd/years,pOut:out/years,hold:sh/years,prem:sp/years,downCost:sdc/years,fee};
}
function runAll(p,years,seed){const res=[];for(const st of['single','dual','backup'])for(let S=0;S<=3;S++)res.push(simulate(st,S,p,years,seed+S*7+(st==='dual'?101:st==='backup'?211:0)));return res}
if(typeof module!=='undefined')module.exports={simulate,runAll};
