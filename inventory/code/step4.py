import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
S,W,weeks=pd.read_pickle('sel.pkl'); R,best,fcst,T=pd.read_pickle('fc.pkl')
cls=R.groupby(['DemandClass','Method'])['MASE'].mean().unstack()[['Naive','MA-4','MA-12','SES','Croston','SBA']].round(2)
cls['Chosen (per SKU)']=best.groupby('DemandClass')['MASE'].mean().round(2)
ch=best[['Description','DemandClass','Method','Alpha','ValMASE','MASE','BiasPct']].copy().round(2)
ch.columns=['Description','DemandClass','Chosen Method','Alpha','Validation MASE (2010 H2)','Test MASE (Dec 2010-Dec 2011)','Test Bias % (+ = over-forecast)']
tw=weeks[T:]
FA=[]
for c in W.index:
    m=best.loc[c,'Method']; f=fcst[(c,m)][T:]; y=W.loc[c].values[T:]
    for d,a,b in zip(tw,y,f): FA.append(dict(StockCode=c,Week=d.date(),Actual=a,Forecast=round(b,1),Method=m))
FA=pd.DataFrame(FA)
gl=pd.DataFrame({'Item':['Naive','MA-4 / MA-12','SES','Croston','SBA','Train / Validate / Test','MAE','MASE','Bias %'],
'Meaning':['Next week = this week','Average of the last 4 or 12 weeks','Simple exponential smoothing: weighted average, recent weeks count more (alpha = weight on the newest week)',
'For intermittent demand: forecasts the size of a sale and the gap between sales separately, then divides size by gap',
'Syntetos-Boylan Approximation: Croston with a small correction because plain Croston over-forecasts',
'Weeks 1-26 tune alphas, weeks 27-52 pick the method per SKU, weeks 53-105 (Dec 2010-Dec 2011) are the untouched test year',
'Mean absolute error in units per week','MAE divided by the naive error in the training year. Below 1 = better than the naive baseline',
'Total forecast minus total actual, as % of actual. Positive = over-forecast (extra stock), negative = under-forecast (stockouts)']})
with pd.ExcelWriter('Step4_Forecasting.xlsx',engine='openpyxl') as x:
    cls.to_excel(x,'Accuracy_by_Class'); ch.to_excel(x,'Chosen_Method_per_SKU')
    R.round(3).to_excel(x,'All_Results',index=False); FA.to_excel(x,'Forecast_vs_Actual',index=False); gl.to_excel(x,'Glossary',index=False)
ex=[('85099B','Smooth'),('84879','Erratic'),('22080','Intermittent'),('22114','Lumpy')]
fig,ax=plt.subplots(4,1,figsize=(11,9),sharex=True)
for a,(c,k) in zip(ax,ex):
    m=best.loc[c,'Method']; a.bar(tw,W.loc[c].values[T:],width=5,color='#c9d6df',label='Actual')
    a.plot(tw,fcst[(c,m)][T:],color='#1f5f8b',lw=2,label=f'Forecast ({m})')
    a.set_title(f"{k}: {S.loc[c,'Description'].title()}   test MASE {best.loc[c,'MASE']:.2f}, bias {round(best.loc[c,'BiasPct']) or 0:+.0f}%",loc='left',fontsize=11)
    a.legend(loc='upper left',frameon=False,fontsize=9); a.spines[['top','right']].set_visible(False); a.set_ylabel('Units / week')
fig.suptitle('Test year: forecast vs actual (Dec 2010 – Dec 2011)',fontsize=13,x=0.01,ha='left')
fig.tight_layout(); fig.savefig('Step4_Forecast_vs_Actual.png',dpi=110)
print(cls)
