import pandas as pd, time
t=time.time()
dfs=pd.read_excel('online_retail_II.xlsx',sheet_name=None,engine='openpyxl')
df=pd.concat(dfs.values(),ignore_index=True)
df.to_pickle('raw.pkl')
print(df.shape, time.time()-t)
