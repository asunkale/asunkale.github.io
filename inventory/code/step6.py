import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
Rz,Lg,agg,cls=pd.read_pickle('sim.pkl'); P,A=pd.read_pickle('params.pkl')
POL=list(agg.index)
summ=agg[['FillRate%','AvgInvValue','Orders','HoldingCost','OrderingCost','LostMarginCost','TotalCost']].round(1)
summ.columns=['Fill Rate %','Avg Inventory Value ($)','Orders Placed','Holding Cost ($)','Ordering Cost ($)','Lost Margin Cost ($)','Total Cost ($)']
sens=[]
for share in [1.0,0.5,0.25]:
    for pol in POL:
        a=agg.loc[pol]; sens.append(dict(LostSaleCostShare=f'{int(share*100)}% of margin',Policy=pol,TotalCost=round(a.HoldingCost+a.OrderingCost+a.LostMarginCost*share)))
sens=pd.DataFrame(sens).pivot(index='Policy',columns='LostSaleCostShare',values='TotalCost').reindex(POL)
with pd.ExcelWriter('Step6_Simulation_Results.xlsx',engine='openpyxl') as x:
    summ.to_excel(x,'Summary_All_SKUs'); cls.to_excel(x,'By_Demand_Class')
    sens.to_excel(x,'Sensitivity_LostSaleCost')
    Rz.round(2).to_excel(x,'By_SKU',index=False); Lg.to_excel(x,'Weekly_Simulation_Log',index=False)
    pd.DataFrame({'Rule':['Test period','Each week','Lost sales','Lead time','Costs','Start stock'],
     'Detail':['53 weeks, Dec 2010 - Dec 2011 (data the models never saw)',
     'Receive arriving orders -> serve demand from stock -> check inventory position (on hand + on order) -> place order if the policy says so',
     'Demand that cannot be served from stock is lost (online shoppers buy elsewhere). Cost = lost units x (price - unit cost)',
     f"{A['LeadTime']} weeks; orders arrive {A['LeadTime']} weeks after being placed",
     f"Holding {int(A['HoldPct']*100)}%/yr of unit cost on average on-hand stock; ${A['OrderCost']} per order",
     'Each policy starts at its own natural level (Max, ROP+EOQ, or S)']}).to_excel(x,'How_Simulation_Works',index=False)
fig,ax=plt.subplots(1,3,figsize=(13,4.3))
col=['#9aa5b1','#5b8db8','#1f5f8b','#d98c1f']
lab=['Min/Max','ROP+EOQ\nstatic','ROP+EOQ\ndynamic','Periodic\n(R,S)']
for a,(k,t,fmt) in zip(ax,[('FillRate%','Fill rate (%)','{:.1f}%'),('AvgInvValue','Avg inventory value ($)','${:,.0f}'),('TotalCost','Total cost ($/yr)','${:,.0f}')]):
    v=agg[k].values; b=a.bar(lab,v,color=col); a.set_title(t,loc='left',fontsize=12)
    for r,val in zip(b,v): a.text(r.get_x()+r.get_width()/2,val,fmt.format(val),ha='center',va='bottom',fontsize=9)
    a.spines[['top','right']].set_visible(False)
    if k=='FillRate%': a.set_ylim(90,100.5)
fig.suptitle('20 SKUs, test year Dec 2010 – Dec 2011: four inventory policies compared',x=0.01,ha='left',fontsize=13)
fig.tight_layout(); fig.savefig('Step6_Policy_Comparison.png',dpi=110)
print(sens)
