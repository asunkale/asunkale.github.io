import pandas as pd, numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.workbook.defined_name import DefinedName
S,W,weeks=pd.read_pickle('sel.pkl'); R,best,fcst,T=pd.read_pickle('fc.pkl')
A=dict(CostRatio=0.5,HoldPct=0.25,OrderCost=50,LeadTime=2,Z=1.645,ReviewWeeks=4,MinBufferWeeks=1,MaxCoverWeeks=4)
rows=[]
for c in W.index:
    y=W.loc[c].values.astype(float); m=best.loc[c,'Method']; f=fcst[(c,m)]
    sig=float(np.sqrt(np.nanmean((y[26:T]-f[26:T])**2)))
    rows.append(dict(StockCode=c,Description=S.loc[c,'Description'],DemandClass=S.loc[c,'DemandClass'],ForecastMethod=m,
        Price=float(S.loc[c,'UnitPrice']),AnnualDemand=float(y[:T].sum()),Sigma=round(sig,2)))
P=pd.DataFrame(rows)
wb=Workbook(); ws=wb.active; ws.title='Assumptions'
hdr=Font(bold=True,color='FFFFFF'); fill=PatternFill('solid',fgColor='1F5F8B'); inp=PatternFill('solid',fgColor='FFF2CC')
info=[('CostRatio',A['CostRatio'],'Unit cost as % of selling price (assumed 50% gross margin, typical for giftware)'),
('HoldPct',A['HoldPct'],'Annual holding cost as % of unit cost (capital, storage, obsolescence; textbook range 20-30%)'),
('OrderCost',A['OrderCost'],'Cost to place and receive one order, $ (PO processing, receiving, inspection)'),
('LeadTime',A['LeadTime'],'Supplier lead time in weeks'),
('Z',A['Z'],'Safety factor: 1.645 = 95% cycle service level (NORM.S.INV(0.95))'),
('ReviewWeeks',A['ReviewWeeks'],'Periodic review policy: check and order every R weeks'),
('MinBufferWeeks',A['MinBufferWeeks'],'Min/Max rule of thumb: Min = average weekly demand x (lead time + this buffer)'),
('MaxCoverWeeks',A['MaxCoverWeeks'],'Min/Max rule of thumb: Max = Min + this many weeks of demand')]
ws.append(['Name','Value','What it means (yellow cells are inputs - change them and the Parameters sheet recalculates)'])
for c in ws[1]: c.font=hdr; c.fill=fill
for i,(n,v,d) in enumerate(info,start=2):
    ws.append([n,v,d]); ws.cell(i,2).fill=inp
    wb.defined_names[n]=DefinedName(n,attr_text=f"Assumptions!$B${i}")
ws.column_dimensions['A'].width=16; ws.column_dimensions['C'].width=110
p=wb.create_sheet('Parameters')
cols=['StockCode','Description','DemandClass','ForecastMethod','Price ($)','Unit Cost ($)','Annual Demand (units, year 1)','Avg Weekly Demand','Forecast Error Sigma (units/wk)',
'Safety Stock','Reorder Point (ROP)','EOQ (order qty)','Min (rule of thumb)','Max (rule of thumb)','Order-up-to S (periodic)','Annual Holding Cost of SS ($)']
p.append(cols)
for c in p[1]: c.font=hdr; c.fill=fill; c.alignment=Alignment(wrap_text=True,vertical='top')
for i,r in enumerate(P.itertuples(),start=2):
    p.append([r.StockCode,r.Description,r.DemandClass,r.ForecastMethod,r.Price,f'=E{i}*CostRatio',r.AnnualDemand,f'=G{i}/52',r.Sigma,
      f'=ROUNDUP(Z*I{i}*SQRT(LeadTime),0)',
      f'=ROUNDUP(H{i}*LeadTime+J{i},0)',
      f'=MAX(1,ROUNDUP(SQRT(2*G{i}*OrderCost/(HoldPct*F{i})),0))',
      f'=ROUNDUP(H{i}*(LeadTime+MinBufferWeeks),0)',
      f'=ROUNDUP(M{i}+H{i}*MaxCoverWeeks,0)',
      f'=ROUNDUP(H{i}*(ReviewWeeks+LeadTime)+Z*I{i}*SQRT(ReviewWeeks+LeadTime),0)',
      f'=ROUND(J{i}*F{i}*HoldPct,0)'])
for col,wd in zip('ABCDEFGHIJKLMNOP',[10,38,12,12,9,9,12,11,13,9,11,10,11,11,12,12]): p.column_dimensions[col].width=wd
p.row_dimensions[1].height=48; p.freeze_panes='C2'
g=wb.create_sheet('Policies_Explained')
g.append(['Policy','How it works','Formula','Where you see it'])
for c in g[1]: c.font=hdr; c.fill=fill
for row in [
 ('1. Min/Max (rule of thumb)','When stock falls below Min, order up to Max. Levels set once a year from average demand, no forecast error used.','Min = avg weekly x (LT + 1); Max = Min + 4 weeks','Common in hotels, MRO stores and small businesses (what IHCL used)'),
 ('2. ROP + EOQ (static)','Check stock every week; when it falls to the reorder point, order a fixed EOQ quantity. Safety stock covers forecast error during lead time.','SS = z x sigma x sqrt(LT); ROP = avg weekly x LT + SS; EOQ = sqrt(2DS/H)','Textbook continuous review (s,Q)'),
 ('3. ROP + EOQ (dynamic)','Same as policy 2, but the reorder point is recalculated every week from the latest forecast instead of last year\'s average.','ROP(t) = forecast(t) x LT + SS','How ERP/APS planning tools run it (SAP MRP type VB/V1)'),
 ('4. Periodic review (R,S)','Every R weeks, order enough to bring stock up to S. Needs more safety stock because it must cover R + LT weeks.','S = forecast x (R+LT) + z x sigma x sqrt(R+LT)','Retail replenishment with fixed order days')]: g.append(list(row))
for col,wd in zip('ABCD',[26,70,52,45]): g.column_dimensions[col].width=wd
for r in g.iter_rows(min_row=2):
    for c in r: c.alignment=Alignment(wrap_text=True,vertical='top')
wb.save('Step5_Inventory_Policies.xlsx')
# python mirror for simulation
P['Cost']=P.Price*A['CostRatio']; P['AvgW']=P.AnnualDemand/52
P['SS']=np.ceil(A['Z']*P.Sigma*np.sqrt(A['LeadTime']))
P['ROP']=np.ceil(P.AvgW*A['LeadTime']+P.SS)
P['EOQ']=np.maximum(1,np.ceil(np.sqrt(2*P.AnnualDemand*A['OrderCost']/(A['HoldPct']*P.Cost))))
P['Min']=np.ceil(P.AvgW*(A['LeadTime']+A['MinBufferWeeks'])); P['Max']=np.ceil(P.Min+P.AvgW*A['MaxCoverWeeks'])
P['S_per']=np.ceil(P.AvgW*(A['ReviewWeeks']+A['LeadTime'])+A['Z']*P.Sigma*np.sqrt(A['ReviewWeeks']+A['LeadTime']))
pd.to_pickle((P,A),'params.pkl')
print(P[['StockCode','DemandClass','AvgW','Sigma','SS','ROP','EOQ','Min','Max','S_per']].round(1).to_string(index=False))
