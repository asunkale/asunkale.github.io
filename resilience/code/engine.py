import numpy as np, heapq
P=dict(units=4,lam=0.15,cost=15000,lt=14,lt_cv=0.3,down=1200,dis_rate=0.3,dis_days=42,
       hold=0.20,bk_prem=0.20,bk_lt=14,bk_fee=1500,dual_prem=0.05,dual_fee=3000)
def lognorm(rng,mean,cv,n=None):
    s=np.sqrt(np.log(1+cv**2)); m=np.log(mean)-s*s/2; return rng.lognormal(m,s,n)
def disruptions(rng,rate,mean_days,T):
    out=[];t=0
    while True:
        t+=rng.exponential(365/rate)
        if t>=T: return out
        d=lognorm(rng,mean_days,0.5); out.append((t,t+d)); t+=d
def deliver(t,lt,iv):
    cur,rem=t,lt
    for s,e in iv:
        if e<=cur: continue
        if s<=cur: cur=e; continue
        if s<cur+rem: rem-=s-cur; cur=e; continue
        break
    return cur+rem
def simulate(strategy,S,years=10000,seed=1,p=P):
    rng=np.random.default_rng(seed); T=years*365.0
    A=disruptions(rng,p['dis_rate'],p['dis_days'],T); B=disruptions(rng,p['dis_rate'],p['dis_days'],T)
    nf=rng.poisson(p['units']*p['lam']*years); ft=np.sort(rng.uniform(0,T,nf))
    ev=[(t,0,0.0) for t in ft]; heapq.heapify(ev)
    onhand=S; waiting=[]; yr_down=np.zeros(years); yr_buy=np.zeros(years); oh_area=np.zeros(years); last=0.0
    def acc(t0,t1,v):
        while t0<t1:
            y=int(t0//365); y1=min(t1,(y+1)*365); 
            if y>=years: break
            oh_area[y]+=v*(y1-t0); t0=y1
    def addspan(arr,t0,t1,w=1.0):
        while t0<t1:
            y=int(t0//365)
            if y>=years: break
            y1=min(t1,(y+1)*365); arr[y]+=w*(y1-t0); t0=y1
    while ev:
        t,kind,_=heapq.heappop(ev)
        if t>=T: break
        acc(last,t,onhand); last=t
        if kind==0:  # failure
            lt=lognorm(rng,p['lt'],p['lt_cv'])
            da=deliver(t,lt,A); price=p['cost']
            if strategy=='dual':
                db=deliver(t,lognorm(rng,p['lt'],p['lt_cv']),B); da=min(da,db); price*=1+p['dual_prem']
            elif strategy=='backup':
                db=deliver(t,lognorm(rng,p['bk_lt'],p['lt_cv']),B)
                if da>t+2*p['lt'] and db<da: da=db; price*=1+p['bk_prem']   # use backup only when main is disrupted
            yr_buy[min(int(t//365),years-1)]+=price-p['cost']   # premium over base price (base part cost is the same in every strategy)
            heapq.heappush(ev,(da,1,0.0))
            if onhand>0: onhand-=1
            else: waiting.append(t)
        else:  # arrival
            if waiting: w=waiting.pop(0); addspan(yr_down,w,t)
            else: onhand+=1
    for w in waiting: addspan(yr_down,w,T)
    hold=oh_area/365*p['cost']*p['hold']
    fee={'single':0,'dual':p['dual_fee'],'backup':p['bk_fee']}[strategy]
    total=hold+yr_buy+yr_down*p['down']+fee
    return dict(strategy=strategy,S=S,exp_cost=total.mean(),p95_cost=np.sort(total)[-max(1,years//20):].mean(),
                exp_down=yr_down.mean(),p_outage=(yr_down>0).mean(),hold=hold.mean(),premium=yr_buy.mean(),
                down_cost=(yr_down*p['down']).mean(),fee=fee)
if __name__=='__main__':
    import pandas as pd
    rows=[simulate(st,S,seed=7) for st in ['single','dual','backup'] for S in range(4)]
    R=pd.DataFrame(rows); pd.set_option('display.width',200)
    print(R.round({'exp_cost':0,'p95_cost':0,'exp_down':2,'p_outage':3,'hold':0,'premium':0,'down_cost':0}).to_string(index=False))
