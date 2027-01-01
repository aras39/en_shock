import csv, sys
out=sys.argv[1]
U={
'q1_2017':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/documents/pdf_listing/2017-11/1494838720.e3f9a47ae4901bc4ecb33ca90c9e6d30.pdf',
'q1_2019':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/2022-02/1q_2019_mer_secform17q.pdf',
'h1_2020':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/2022-02/1h_2020_mer_secform17q.pdf',
'9m_2016':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/2018-03/1488265022.daa1958429fcac04ff6af90ff17a30a7.pdf',
'9m_2018':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/2018-11/sec_17-q_quarterly_report_3q_2018.pdf',
'9m_2020':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/2022-02/9m_2020_mer_secform17q.pdf',
'brief_9m2016':'https://meralcomain.s3.ap-southeast-1.amazonaws.com/documents/pdf_listing/2017-10/oct_24.pdf',
}
R=[ # period, year, item, php_per_kwh, source, note
('Q1',2015,'generation_charge_captive',4.93,'q1_2017',''),
('Q1',2016,'generation_charge_captive',3.94,'q1_2017','same report also gives 4.05 for Q1 2016 in the 2017 comparison'),
('Q1',2017,'generation_charge_captive',4.95,'q1_2017','the Q1 2019 report gives 4.21 for Q1 2017'),
('Q1',2018,'generation_charge_captive',4.68,'q1_2019',''),
('Q1',2015,'transmission_charge',0.95,'q1_2017',''),
('Q1',2016,'transmission_charge',0.91,'q1_2017',''),
('Q1',2017,'transmission_charge',0.86,'q1_2017',''),
('Q1',2018,'transmission_charge',0.85,'q1_2019',''),
('Q1',2015,'distribution_charge',1.55,'q1_2017',''),
('Q1',2016,'distribution_charge',1.42,'q1_2017',''),
('Q1',2019,'average_retail_rate',9.13,'q1_2019','stated as 8% higher than Q1 2018'),
('H1',2019,'average_retail_rate',9.25,'h1_2020','stated as 5% higher than H1 2018'),
('H1',2019,'generation_charge',5.50,'h1_2020','"to consumers"; stated as 0.57 (12%) above H1 2018'),
('H1',2019,'transmission_charge',0.80,'h1_2020',''),
('H1',2018,'transmission_charge',0.84,'h1_2020',''),
('9M',2014,'generation_charge_captive',5.15,'9m_2016','before PEMC adjustment'),
('9M',2015,'generation_charge_captive',4.72,'9m_2016','the same report gives 4.67 in the 2016 comparison; the Oct 2016 briefing also gives 4.67'),
('9M',2016,'generation_charge_captive',3.87,'9m_2016','also in the 9M 2018 report and the Oct 2016 briefing'),
('9M',2017,'generation_charge_captive',4.30,'9m_2018',''),
('9M',2018,'generation_charge_captive',5.06,'9m_2018',''),
('9M',2019,'generation_charge',5.32,'9m_2020','"to consumers"; stated as 0.26 (5%) above 9M 2018'),
('9M',2014,'transmission_charge',0.95,'9m_2016',''),
('9M',2015,'transmission_charge',0.89,'9m_2016',''),
('9M',2016,'transmission_charge',0.88,'9m_2016',''),
('9M',2017,'transmission_charge',0.82,'9m_2018',''),
('9M',2018,'transmission_charge',0.79,'9m_2018',''),
('9M',2014,'distribution_charge',1.63,'9m_2016',''),
('9M',2015,'distribution_charge',1.52,'9m_2016',''),
('9M',2016,'distribution_charge',1.43,'9m_2016',''),
('9M',2018,'distribution_charge',1.41,'9m_2018','stated as 0.01 lower than 9M 2017'),
('9M',2018,'average_retail_rate',8.92,'9m_2018','stated as 0.99 (12%) higher than 9M 2017, which implies 7.93 for 9M 2017'),
('9M',2019,'average_retail_rate',9.00,'9m_2020','stated as 8% higher than 9M 2018, which does not agree with 8.92 in the 9M 2018 report (1% apart); check in the PDF'),
]
with open(out+'/meralco_average_rates_2014_2019.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['period','year','item','php_per_kwh','note','source_url'])
    for p,y,i,v,s,n in R: w.writerow([p,y,i,v,n,U[s]])
# consistency: 9M 2019 gen 5.32 - 0.26 = 5.06 (9M 2018)
print('9M2018 gen implied from 2019 report:', round(5.32-0.26,2), 'reported 5.06')
print('9M2018 retail implied from 2019 report:', round(9.00/1.08,2), 'reported 8.92')
