import pandas as pd, numpy as np
S,W,weeks=pd.read_pickle('sel.pkl')
T=52  # train weeks 0..51, test 52..104
def naive(y): f=np.r_[np.nan,y[:-1]]; return f
def ma(y,k): f=pd.Series(y).shift(1).rolling(k,min_periods=1).mean().values; return f
def ses(y,a):
    f=np.full(len(y),np.nan); l=y[:4].mean()
    for t in range(len(y)): f[t]=l; l=a*y[t]+(1-a)*l
    return f
def croston(y,a,sba=False):
    f=np.full(len(y),np.nan); nz=np.where(y[:T]>0)[0]
    z=y[nz].mean() if len(nz) else 0; p=(T/len(nz)) if len(nz) else 1; q=1
    for t in range(len(y)):
        fc=z/p; f[t]=fc*(1-a/2) if sba else fc
        if y[t]>0: z=a*y[t]+(1-a)*z; p=a*q+(1-a)*p; q=1
        else: q+=1
    return f
def mae(y,f): return np.nanmean(np.abs(y-f))
rows=[];fcst={}
for c in W.index:
    y=W.loc[c].values.astype(float)
    scale=np.mean(np.abs(np.diff(y[:T])))  # in-sample naive MAE (MASE denominator)
    # tune alphas on train (weeks 8..51)
    best_a=min([0.05,0.1,0.2,0.3,0.5],key=lambda a:mae(y[8:26],ses(y,a)[8:26]))
    best_c=min([0.05,0.1,0.2,0.3],key=lambda a:mae(y[8:26],croston(y,a,True)[8:26]))
    M={'Naive':naive(y),'MA-4':ma(y,4),'MA-12':ma(y,12),f'SES':ses(y,best_a),
       'Croston':croston(y,best_c),'SBA':croston(y,best_c,True)}
    for m,f in M.items():
        e=y[T:]-f[T:]
        rows.append(dict(StockCode=c,Description=S.loc[c,'Description'],DemandClass=S.loc[c,'DemandClass'],Method=m,
            ValMASE=np.mean(np.abs(y[26:T]-f[26:T]))/scale if scale>0 else np.nan,
            MAE=np.mean(np.abs(e)),MASE=np.mean(np.abs(e))/scale if scale>0 else np.nan,
            BiasPct=-e.sum()/y[T:].sum()*100 if y[T:].sum()>0 else np.nan,
            Alpha=best_a if m=='SES' else (best_c if m in('Croston','SBA') else None)))
        fcst[(c,m)]=f
R=pd.DataFrame(rows)
best=R.loc[R.groupby('StockCode')['ValMASE'].idxmin()].set_index('StockCode')
cls=R.groupby(['DemandClass','Method'])['MASE'].mean().unstack().round(2)
print(cls[['Naive','MA-4','MA-12','SES','Croston','SBA']])
print(best[['DemandClass','Method','ValMASE','MASE','BiasPct']].round(2).to_string())
print('Chosen-method avg test MASE by class:');print(best.groupby('DemandClass')['MASE'].mean().round(2))
nv=R[R.Method=='Naive'].set_index('StockCode')['MASE'];print('Naive avg',nv.groupby(best.DemandClass).mean().round(2))
pd.to_pickle((R,best,fcst,T),'fc.pkl')
