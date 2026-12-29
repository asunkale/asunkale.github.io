import pandas as pd, numpy as np
df,wk,stats,log,weeks=pd.read_pickle('clean.pkl')
sel={'Smooth':['85123A','85099B','20725','21931','21212','21754'],
     'Erratic':['47566','84879','22197','48138','21843'],
     'Intermittent':['22080','22319','21277','21269'],
     'Lumpy':['22114','21181','22087','21258','21340']}
codes=[c for v in sel.values() for c in v]
S=stats.loc[codes,['Description','UnitPrice','SalesValue','TotalUnits','WeeksWithDemand','ADI','CV2','DemandClass','ABC']].copy()
S['AvgWeeklyUnits']=(S.TotalUnits/len(weeks)).round(1)
S=S.round({'UnitPrice':2,'SalesValue':0,'ADI':2,'CV2':2})
W=wk.loc[codes].T; W.index=W.index.date; W.index.name='WeekStarting'
pd.to_pickle((S,wk.loc[codes],weeks),'sel.pkl')
L=pd.DataFrame(log,columns=['Cleaning step','Rows'])
G=stats.groupby(['ABC','DemandClass']).size().unstack(fill_value=0)
with pd.ExcelWriter('Step2_Data_and_SKUs.xlsx',engine='openpyxl') as x:
    L.to_excel(x,'Cleaning_Log',index=False)
    S.to_excel(x,'Selected_20_SKUs')
    G.to_excel(x,'All_SKU_Classes')
    W.to_excel(x,'Weekly_Demand')
    pd.DataFrame({'Term':['ABC','ADI','CV2','Smooth','Erratic','Intermittent','Lumpy'],
     'Meaning':['A = SKUs making up the top 80% of sales value, B = next 15%, C = last 5%',
      'Average Demand Interval = total weeks / weeks with any demand. 1.0 = sells every week; 2.5 = sells roughly every 2-3 weeks',
      'Squared coefficient of variation of non-zero weekly demand = how much the size of each order swings',
      'ADI < 1.32 and CV2 < 0.49: steady, every week, similar size',
      'ADI < 1.32 and CV2 >= 0.49: sells every week, but size swings a lot',
      'ADI >= 1.32 and CV2 < 0.49: many zero weeks, but steady size when it sells',
      'ADI >= 1.32 and CV2 >= 0.49: many zero weeks AND big size swings (hardest to plan)']}).to_excel(x,'Glossary',index=False)
print(S[['Description','DemandClass','ABC','AvgWeeklyUnits','ADI','CV2']].to_string())
