import pandas as pd, itertools
from engine import simulate, P
def best(p,years=4000):
    R=pd.DataFrame([simulate(st,S,years=years,seed=11,p=p) for st in ['single','dual','backup'] for S in range(4)])
    b=R.loc[R.exp_cost.idxmin()]; return f"{b.strategy}+{int(b.S)}", round(b.exp_cost), round(b.p95_cost)
rows=[]
for down in [1200,5000,15000]:
    for dd in [42,120]:
        for lt in [14,56]:
            p=dict(P,down=down,dis_days=dd,lt=lt,bk_lt=min(14,lt)); rows.append(dict(down_per_day=down,disruption_days=dd,lead_time=lt,best=best(p)))
print(pd.DataFrame(rows).to_string(index=False))
