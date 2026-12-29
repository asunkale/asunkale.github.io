import pandas as pd, numpy as np
df=pd.read_pickle('raw.pkl')
n0=len(df); log=[('Raw rows',n0)]
df['Invoice']=df['Invoice'].astype(str); df['StockCode']=df['StockCode'].astype(str).str.strip().str.upper()
m=df['Invoice'].str.startswith('C'); log.append(('Cancelled invoices removed',int(m.sum()))); df=df[~m]
m=(df['Quantity']<=0)|(df['Price']<=0); log.append(('Zero/negative qty or price removed',int(m.sum()))); df=df[~m]
m=~df['StockCode'].str.match(r'^\d{5}'); log.append(('Non-product codes removed (postage, fees, adjustments)',int(m.sum()))); df=df[~m]
d=df.duplicated(); log.append(('Exact duplicate rows removed',int(d.sum()))); df=df[~d]
log.append(('Clean rows',len(df)))
df['Value']=df['Quantity']*df['Price']
df['Week']=df['InvoiceDate'].dt.to_period('W-SUN').dt.start_time
# full weeks only
weeks=pd.date_range('2009-11-30','2011-12-04',freq='W-MON')  # weeks starting Mon
df=df[(df['Week']>=weeks[0])&(df['Week']<=weeks[-1])]
log.append(('Rows in full weeks (30 Nov 2009 - 4 Dec 2011)',len(df)))
desc=df.groupby('StockCode')['Description'].agg(lambda s:s.dropna().str.strip().mode().iloc[0] if s.dropna().size else '')
price=df.groupby('StockCode')['Price'].median()
wk=df.groupby(['StockCode','Week'])['Quantity'].sum().unstack(fill_value=0).reindex(columns=weeks,fill_value=0)
val=df.groupby('StockCode')['Value'].sum()
# stats over full 105 weeks
nz=(wk>0)
stats=pd.DataFrame({'Description':desc,'UnitPrice':price,'SalesValue':val,
 'WeeksWithDemand':nz.sum(axis=1),'TotalUnits':wk.sum(axis=1)})
stats['ADI']=len(weeks)/stats['WeeksWithDemand'].replace(0,np.nan)
pos=wk.where(nz)
stats['CV2']=(pos.std(axis=1,ddof=0)/pos.mean(axis=1))**2
# active across both years: sold in first 8 and last 8 weeks
stats['ActiveSpan']=nz.iloc[:,:8].any(axis=1)&nz.iloc[:,-8:].any(axis=1)
def cls(r):
    if r.ADI<1.32 and r.CV2<0.49: return 'Smooth'
    if r.ADI<1.32: return 'Erratic'
    if r.CV2<0.49: return 'Intermittent'
    return 'Lumpy'
stats['DemandClass']=stats.apply(cls,axis=1)
stats=stats.sort_values('SalesValue',ascending=False)
stats['CumShare']=stats['SalesValue'].cumsum()/stats['SalesValue'].sum()
stats['ABC']=np.where(stats.CumShare<=0.8,'A',np.where(stats.CumShare<=0.95,'B','C'))
print(pd.DataFrame(log,columns=['Step','Rows']).to_string(index=False))
print('SKUs:',len(stats),'weeks:',len(weeks))
print(stats.groupby(['ABC','DemandClass']).size().unstack(fill_value=0))
pd.to_pickle((df,wk,stats,log,weeks),'clean.pkl')
