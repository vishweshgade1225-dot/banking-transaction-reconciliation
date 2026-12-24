from pathlib import Path
import duckdb,pandas as pd, hashlib
from decimal import Decimal
root=Path(__file__).resolve().parents[1]
out=root/'03_Cleaned_Data'
raw=root/'02_Raw_Data'
db=duckdb.connect()
for schema in ['raw','cleaned','analytics']:
    db.execute('create schema '+schema).fetchall()
for name,n in [('processor',24015),('ledger',22542)]:
    path=raw/(name+'.csv')
    assert hashlib.sha256(path.read_bytes()).hexdigest() in (raw/'MANIFEST.txt').read_text()
    db.read_csv(str(path),all_varchar=True).create_view('src_'+name)
    db.execute(f'create table raw.{name}_transactions as select * from src_{name}').fetchall()
    assert db.execute('select count(*) from src_'+name).fetchall()[0][0]==n
summary=db.execute((root/'04_SQL/04_Reconcile.sql').read_text()).df()
print(summary.to_string(index=False))
summary.to_csv(out/'summary.csv',index=False,float_format='%.2f')
for name in ['processor','ledger']:
    db.sql('select * from cleaned.nov_'+name+' order by 1').to_csv(str(out/(name+'_clean.csv')))
    print(name,db.sql('select count(*),sum(copies) from cleaned.nov_'+name).fetchall())
cases=db.sql('select * from analytics.nov_cases order by case_id').df()
assert cases.case_id.is_unique
cases['lag_hours']=(cases.first_post-cases.captured_at).dt.total_seconds()/3600
cases['lag_hours']=cases.lag_hours.round(3)
cases['cross_month']=(cases.first_post>='2026-12-01') & cases.captured_at.notna()
cases.to_csv(out/'cases.csv',index=False,float_format='%.3f')
exceptions=cases[cases.outcome!='Matched'].copy()
exceptions['priority_usd']=exceptions.delta.abs()
exceptions.sort_values('priority_usd',ascending=False).to_csv(out/'exceptions.csv',index=False,float_format='%.3f')
# Independent pandas controls, in integer cents
def read(name):
    data=pd.read_csv(raw/(name+'.csv'),dtype=str).drop_duplicates()
    data['key']=data.payment_ref.str.strip().str.upper()
    data['cents']=data.amount.map(lambda x:int(Decimal(x)*100))
    assert data.currency.eq('USD').all()
    return data
p,l=read('processor'),read('ledger')
p.status=p.status.str.upper().str.strip()
print(p.status.value_counts(),p.channel.isna().sum())
p=p[p.status=='CAPTURED']
assert p.key.is_unique and p.key.notna().all() and l.entry_id.is_unique and l.status.eq('POSTED').all()
l.key=l.key.fillna(l.entry_id)
check=pd.concat([p.set_index('key').cents,l.groupby('key').cents.sum(),l.groupby('key').size()],axis=1).fillna(0).astype(int)
check.columns=['expected','booked','postings']
a=cases.set_index('case_id').sort_index()
for col in check:
    assert (check[col].sort_index()==(a[col]*(1 if col=='postings' else 100)).round().astype(int)).all()
assert a.outcome.eq('Matched').equals((a.expected==a.booked)&(a.postings==1))
print(len(p),len(exceptions),a.delta.sum(),a.delta.abs().sum(),a.cross_month.sum(),a.lag_hours.gt(24).sum(),a.lag_hours.median(),a.lag_hours.quantile(.95))
print(a[['expected','booked']].sum(),a[a.outcome=='Matched'].cross_month.sum())
print('PASS')

