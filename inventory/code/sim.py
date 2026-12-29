import pandas as pd, numpy as np
S,W,weeks=pd.read_pickle('sel.pkl'); R,best,fcst,T=pd.read_pickle('fc.pkl'); P,A=pd.read_pickle('params.pkl')
L=A['LeadTime']; z=A['Z']; Rv=A['ReviewWeeks']; H=A['HoldPct']; K=A['OrderCost']
POL=['Min/Max','ROP+EOQ (static)','ROP+EOQ (dynamic)','Periodic (R,S)']
def run(p,pol):
    c=p.StockCode; y=W.loc[c].values.astype(float); f=fcst[(c,p.ForecastMethod)]
    ss=p.SS; q=p.EOQ
    start={'Min/Max':p.Max,'ROP+EOQ (static)':p.ROP+q,'ROP+EOQ (dynamic)':p.ROP+q,'Periodic (R,S)':p.S_per}[pol]
    oh=start; pipe={}; dem=sold=lost=ohsum=0; orders=0; log=[]
    for t in range(T,len(y)):
        oh+=pipe.pop(t,0)
        d=y[t]; s=min(oh,d); oh-=s; dem+=d; sold+=s; lost+=d-s
        ip=oh+sum(pipe.values()); ft=f[t+1] if t+1<len(f) and not np.isnan(f[t+1]) else f[t]
        o=0
        if pol=='Min/Max':
            if ip<=p.Min: o=p.Max-ip
        elif pol.startswith('ROP'):
            rop=p.ROP if 'static' in pol else np.ceil(ft*L+ss)
            while ip+o<=rop: o+=q
        else:
            if (t-T)%Rv==0:
                Sx=np.ceil(ft*(Rv+L)+z*p.Sigma*np.sqrt(Rv+L)); o=max(0,Sx-ip)
        if o>0: pipe[t+L]=pipe.get(t+L,0)+o; orders+=1
        ohsum+=oh; log.append(dict(StockCode=c,Policy=pol,Week=weeks[t].date(),Demand=d,Sold=s,Lost=d-s,OnHandEnd=oh,OrderPlaced=o))
    n=len(y)-T; avg=ohsum/n
    hold=avg*p.Cost*H*n/52; ordc=orders*K; lostc=lost*(p.Price-p.Cost)
    return dict(StockCode=c,Description=p.Description,DemandClass=p.DemandClass,Policy=pol,Demand=dem,Sold=sold,LostUnits=lost,
        FillRate=sold/dem if dem else 1,AvgOnHand=avg,AvgInvValue=avg*p.Cost,Orders=orders,HoldingCost=hold,OrderingCost=ordc,
        LostMarginCost=lostc,TotalCost=hold+ordc+lostc),log
res=[];logs=[]
for p in P.itertuples():
    for pol in POL:
        r,l=run(p,pol); res.append(r); logs+=l
Rz=pd.DataFrame(res); Lg=pd.DataFrame(logs)
agg=Rz.groupby('Policy').agg(Demand=('Demand','sum'),Sold=('Sold','sum'),AvgInvValue=('AvgInvValue','sum'),Orders=('Orders','sum'),
   HoldingCost=('HoldingCost','sum'),OrderingCost=('OrderingCost','sum'),LostMarginCost=('LostMarginCost','sum'),TotalCost=('TotalCost','sum')).reindex(POL)
agg['FillRate%']=agg.Sold/agg.Demand*100
cls=Rz.groupby(['DemandClass','Policy']).apply(lambda g:pd.Series({'FillRate%':g.Sold.sum()/g.Demand.sum()*100,'AvgInvValue':g.AvgInvValue.sum(),'TotalCost':g.TotalCost.sum()}),include_groups=False).round(1)
pd.set_option('display.width',200)
print(agg.round(0).to_string()); print(cls.to_string())
pd.to_pickle((Rz,Lg,agg,cls),'sim.pkl')
