import pandas as pd, numpy as np
df,wk,stats,log,weeks=pd.read_pickle('clean.pkl')
s=stats[stats.ActiveSpan].copy()
mx=wk.max(axis=1); med=wk.where(wk>0).median(axis=1)
s['MaxToMedian']=(mx/med).reindex(s.index)
s=s[s.MaxToMedian<15]
pd.set_option('display.width',250)
cols=['Description','UnitPrice','SalesValue','WeeksWithDemand','ADI','CV2','ABC','MaxToMedian']
for c in ['Smooth','Erratic','Intermittent','Lumpy']:
    print('==',c); print(s[s.DemandClass==c][cols].head(10).round(2).to_string())
