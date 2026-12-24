from pathlib import Path
import json,csv
root=Path(__file__).resolve().parents[1]
base=root/'07_Power_BI'
def save(path,obj):
    f=base/path
    f.parent.mkdir(parents=True,exist_ok=True)
    f.write_text(json.dumps(obj,indent=2),encoding='utf8')
def schema(name,v='1.0.0'):
    return {'$schema':'https://developer.microsoft.com/json-schemas/fabric/'+('item/'+name).replace('item/../','')+'/'+v+'/schema.json'}
save('Close.pbip',{**schema('../pbip/pbipProperties'),'version':'1.0','artifacts':[{'report':{'path':'Close.Report'}}],'settings':{'enableAutoRecovery':True}})
save('Close.Report/definition.pbir',{**schema('report/definitionProperties','2.0.0'),'version':'4.0','datasetReference':{'byPath':{'path':'../Close.SemanticModel'}}})
save('Close.SemanticModel/definition.pbism',{'version':'1.0','settings':{}})
path=root/'03_Cleaned_Data/cases.csv'
cols=next(csv.reader(path.open()))
types={'postings':'int64','expected':'decimal','booked':'decimal','delta':'decimal','lag_hours':'double','cross_month':'boolean'}
mt={'int64':'Int64.Type','decimal':'Currency.Type','double':'type number','boolean':'type logical','string':'type text'}
columns=[dict(name=c,sourceColumn=c,dataType=types.get(c,'string')) for c in cols]
m=['let',f'  Source = Csv.Document(File.Contents("{path}"),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),','  Headers = Table.PromoteHeaders(Source),','  Typed = Table.TransformColumnTypes(Headers, {'+', '.join('{"'+c['name']+'", '+mt[c['dataType']]+'}' for c in columns)+'}, "en-US")','in Typed']
usd='$#,0.00;($#,0.00);$0.00'
measures=[dict(name=n,expression=e.replace("Cases","'Cases'"),formatString=f) for n,e,f in [
('Case count','COUNTROWS(Cases)', '#,0'),('Review cases','COALESCE(CALCULATE(COUNTROWS(Cases), KEEPFILTERS(Cases[outcome] <> "Matched")),0)','#,0'),
('Gross USD','SUMX(Cases,ABS(Cases[delta]))',usd),('Net USD','SUM(Cases[delta])',usd),
('Match rate','DIVIDE(CALCULATE(COUNTROWS(Cases), Cases[outcome]="Matched"), CALCULATE(COUNTROWS(Cases),REMOVEFILTERS(Cases[outcome]),Cases[expected]>0))','0.00%')]]
table=dict(name='Cases',columns=columns,measures=measures,partitions=[dict(name='Cases',mode='import',source=dict(type='m',expression=m))])
save('Close.SemanticModel/model.bim',dict(name='Close',compatibilityLevel=1600,model=dict(culture='en-US',defaultPowerBIDataSourceVersion='powerBI_V3',sourceQueryCulture='en-US',annotations=[dict(name='PBI_QueryOrder',value='["Cases"]')],tables=[table])))
r='Close.Report/definition/'
save(r+'version.json',{**schema('report/definition/versionMetadata'),'version':'2.0.0'})
save(r+'report.json',{**schema('report/definition/report','2.0.0'),'themeCollection':{'baseTheme':{'name':'CY24SU10','reportVersionAtImport':'5.59','type':'SharedResources'}}})
pg='a1010000000000000001'
save(r+'pages/pages.json',{**schema('report/definition/pagesMetadata'),'pageOrder':[pg],'activePageName':pg})
r+='pages/'+pg+'/'
save(r+'page.json',{**schema('report/definition/page','2.0.0'),'name':pg,'displayName':'November reconciliation | Synthetic USD','displayOption':'FitToPage','width':1280,'height':760})
def visual(i,t,x,y,w,h,**roles):
    name=f'{i:020x}'
    q={}
    for role,fields in roles.items():
        q[role]={'projections':[{'field':{('Column' if c in cols else 'Measure'):{'Expression':{'SourceRef':{'Entity':'Cases'}},'Property':c}},'queryRef':'Cases.'+c} for c in fields]}
    save(r+'visuals/'+name+'/visual.json',{**schema('report/definition/visualContainer','2.1.0'),'name':name,'position':dict(x=x,y=y,width=w,height=h,z=i,tabOrder=i),'visual':dict(visualType=t,query=dict(queryState=q))})
for i,n in enumerate(['Match rate','Review cases','Gross USD','Net USD']):
    visual(i+1,'card',i*320,0,316,145,Values=[n])
visual(5,'barChart',0,155,620,270,Category=['outcome'],Y=['Gross USD'])
visual(6,'tableEx',630,155,465,270,Values=['outcome','Case count','Net USD'])
visual(7,'slicer',1100,155,180,270,Values=['channel'])
visual(8,'tableEx',0,440,1280,310,Values=['case_id','outcome','channel','postings','expected','booked','delta','first_id'])



