import csv, sys
out = sys.argv[1]
S = {
 'q17_2019':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/2022-02/1q_2019_mer_secform17q.pdf',
 'q17_2017':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/documents/pdf_listing/2017-11/1494838720.e3f9a47ae4901bc4ecb33ca90c9e6d30.pdf',
 'q17_2022':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/2022-05/1q_2022_mer_secform17q.pdf',
 'h17_2015':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/documents/pdf_listing/2017-11/1439779371.2f188fed467e09f4021966554128183f.pdf',
 'h17_2020':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/2022-02/1h_2020_mer_secform17q.pdf',
 'h_news_2017':'https://poweredbycoal.blogspot.com/2017/08/revenue-rise-fails-to-lift-meralcos.html',
 'h_news_2016':'https://poweredbycoal.blogspot.com/2016/08/meralco-h1-net-income-drops-8-to-p108b.html',
 'n17_2016':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/2018-03/1488265022.daa1958429fcac04ff6af90ff17a30a7.pdf',
 'n17_2018':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/2018-11/sec_17-q_quarterly_report_3q_2018.pdf',
 'n17_2020':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/2022-02/9m_2020_mer_secform17q.pdf',
 'ar_2018':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/2019-05/meralco_unified_2018_ar_spreads_for_website.pdf',
 'ar_2021':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/2022-06/2021_meralco_ar_-_digital_060322.pdf',
 'ar_2017':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/images/ckeditor-documents/meralco_ar_05292018.pdf',
}
# period, year: (res, com, ind, street, total, source, kind)
R = [
 ('Q1',2015,2262,3213,2584,33,8092,'q17_2017','SEC 17-Q table'),
 ('Q1',2016,2714,3620,2709,34,9077,'q17_2017','SEC 17-Q table'),
 ('Q1',2017,2746,3742,2795,34,9317,'q17_2019','SEC 17-Q table'),
 ('Q1',2018,2999,4036,3076,34,10145,'q17_2019','SEC 17-Q table'),
 ('Q1',2019,3010,4124,3212,35,10381,'q17_2019','SEC 17-Q table'),
 ('Q1',2020,3366,4343,3135,35,10879,'q17_2022','SEC 17-Q table'),
 ('Q1',2021,3616,3560,3262,35,10473,'q17_2022','SEC 17-Q table'),
 ('H1',2014,5147,6753,5334,65,17299,'h17_2015','SEC 17-Q table'),
 ('H1',2015,5289,6997,5401,66,17753,'h17_2015','SEC 17-Q table'),
 ('H1',2016,6173,None,None,None,19717,'h_news_2016','press report of Meralco H1 release (residential and total only)'),
 ('H1',2017,6333,8045,5892,None,20338,'h_news_2017','press report of Meralco H1 release'),
 ('H1',2018,6715,8502,6379,69,21665,'h17_2020','SEC 17-Q table'),
 ('H1',2019,7146,8951,6656,70,22823,'h17_2020','SEC 17-Q table'),
 ('H1',2020,8115,7430,5523,71,21139,'h17_2020','SEC 17-Q table'),
 ('9M',2014,7796,10278,8081,98,26253,'n17_2016','SEC 17-Q table'),
 ('9M',2015,8240,10849,8308,99,27496,'n17_2016','SEC 17-Q table'),
 ('9M',2016,9412,11856,8735,100,30103,'n17_2016','SEC 17-Q table'),
 ('9M',2017,9815,12382,9102,102,31401,'n17_2018','SEC 17-Q table'),
 ('9M',2018,10111,12938,9768,104,32921,'n17_2018','SEC 17-Q table'),
 ('9M',2019,10920,13712,10268,105,35005,'n17_2020','SEC 17-Q table'),
 ('9M',2020,12543,11063,8827,106,32539,'n17_2020','SEC 17-Q table'),
 ('FY',2014,10364,13814,10850,None,35160,'ar_2018','Annual report five-year table (total from 2015 release)'),
 ('FY',2015,11121,14654,11216,None,37124,'ar_2018','Annual report five-year table'),
 ('FY',2016,12444,15867,11697,None,40142,'ar_2018','Annual report five-year table'),
 ('FY',2017,13060,16597,12309,136,42102,'ar_2021','Annual report five-year table'),
 ('FY',2018,13555,17463,13156,139,44313,'ar_2021','Annual report five-year table'),
 ('FY',2019,14589,18483,13659,140,46871,'ar_2021','Annual report five-year table'),
 ('FY',2020,16488,14766,12176,142,43572,'ar_2021','Annual report five-year table'),
]
with open(out+'/meralco_sales_by_class_cumulative_2014_2021.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['period','year','residential_gwh','commercial_gwh','industrial_gwh','streetlight_gwh','total_gwh','source_kind','source_url'])
    for p,y,r,c,i,s,t,src,k in R: w.writerow([p,y,r,c,i,s,t,k,S[src]])
# checks
for p,y,r,c,i,s,t,src,k in R:
    if None not in (r,c,i,s):
        d=r+c+i+s-t
        if abs(d)>2: print('SUM MISMATCH',p,y,d)
    elif None not in (r,c,i):
        print('implied streetlight',p,y,t-r-c-i)
# quarterly
cum={(p,y):dict(zip(['res','com','ind','tot'],[r,c,i,t])) for p,y,r,c,i,s,t,src,k in R}
rows=[]
order=[('Q1',None),('Q2','Q1','H1'),('Q3','H1','9M'),('Q4','9M','FY')]
for y in range(2015,2021):
    for q in ['Q1','Q2','Q3','Q4']:
        for cls in ['res','com','ind','tot']:
            if q=='Q1': v=cum.get(('Q1',y),{}).get(cls); note='reported'
            else:
                a,b={'Q2':('Q1','H1'),'Q3':('H1','9M'),'Q4':('9M','FY')}[q]
                va=cum.get((a,y),{}).get(cls); vb=cum.get((b,y),{}).get(cls)
                v = vb-va if (va is not None and vb is not None) else None; note=f'{b} minus {a}'
            rows.append([y,q,cls,v,note])
# Q2+Q3 2016 combined where H1 split missing
with open(out+'/meralco_sales_by_class_quarterly_2015_2020.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['year','quarter','customer_class','gwh','derivation'])
    for r in rows: w.writerow(r)
    for cls,i in [('com',1),('ind',2)]:
        w.writerow([2016,'Q2+Q3',cls, cum[('9M',2016)][['res','com','ind'][i]]-cum[('Q1',2016)][['res','com','ind'][i]],'9M minus Q1 (H1 split not published in sources found)'])
import collections
print('missing quarterly:',[ (r[0],r[1],r[2]) for r in rows if r[3] is None])
# show residential quarterly growth yoy
tab=collections.defaultdict(dict)
for y,q,cls,v,n in rows: tab[(cls,q)][y]=v
for cls in ['res','com','ind']:
  print(cls, {q:[tab[(cls,q)].get(y) for y in range(2015,2021)] for q in ['Q1','Q2','Q3','Q4']})
