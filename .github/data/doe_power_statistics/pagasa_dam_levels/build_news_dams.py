"""Build the news-sourced dam level table (PAGASA/NWRB/PDRRMO figures as reported in the press)."""
import csv, sys
# dam, date, precision, rwl_m, kind, episode, source, url, note
R = []
def a(dam, date, rwl, src, url, prec="day", kind="observed", ep="", note=""):
    R.append(dict(dam=dam, date=date, date_precision=prec, rwl_m=rwl, kind=kind, episode=ep,
                  source=src, source_url=url, note=note))
E97, E02, E04, E06, E09, E14, E15, E18, E23, E26 = ("1997-98 El Nino", "2002-03 El Nino", "2004-05 El Nino",
    "2006-07 El Nino", "2009-10 El Nino", "2014 (El Nino watch)", "2015-16 El Nino", "2018-19 El Nino",
    "2023-24 El Nino", "2026-27 El Nino")
U = {
 "pag10": "https://coms.u-tokyo.ac.jp/project/AWCI/meetings/Tokyo_Oct2010/pdf/5-4.pdf",
 "mb19lm": "https://mb.com.ph/2019/3/14/la-mesa-dam-water-at-its-lowest",
 "inq19lm": "https://newsinfo.inquirer.net/?p=1094088",
 "ps02": "https://www.philstar.com/nation/2002/07/01/166612/145angat-water-receding-alarming-level146",
 "ps04": "https://philstar.com/nation/2004/01/20/235721/angat-dam146s-water-level-continues-recede",
 "ps06": "https://philstar.com/nation/2006/10/26/365180/water-crisis-looms-angat-dam-water-level-drops",
 "ss10": "https://www.sunstar.com.ph/article/173269/angat-dams-water-level-drops-further",
 "inq14": "https://newsinfo.inquirer.net/?p=600949",
 "ps10": "https://philstar.com/metro/2010/07/07/590645/angat-dam-level-nears-lowest-record",
 "ps19b": "https://www.philstar.com/headlines/2019/06/27/1929974/netflix",
 "mt14": "https://manilatimes.net/water-shortage-looms/93817",
 "inq14b": "https://newsinfo.inquirer.net/601054/angat-water-level-drops",
 "inq15": "https://newsinfo.inquirer.net/700038/angat-dams-water-level-nears-critical-level",
 "pna15": "https://philippinestoday.net/archives/22526",
 "searca17": "https://climatechange.searca.org/news/harvested/philippines/el-nino-haunts-angat-dam-anew",
 "ss16": "https://www.sunstar.com.ph/article/63559/angat-dam-water-supply-to-survive-el-nino-",
 "inq16": "https://newsinfo.inquirer.net/777538/farmers-warned-of-water-cutoff/amp",
 "bw19lm": "https://www.pressreader.com/philippines/businessmirror/20190311/281599536813733",
 "mb19lm2": "https://www.pressreader.com/philippines/manila-bulletin/20190309/281479277726665",
 "ps19a": "https://www.philstar.com/headlines/2019/03/25/1904262/headlines",
 "bw19": "https://www.bworldonline.com/?p=227707",
 "ps19c": "https://www.philstar.com/headlines/2019/04/28/1913220/netflix",
 "tempo19": "https://www.pressreader.com/philippines/tempo-9gc1/20190614/281505047730776",
 "inq19a": "https://newsinfo.inquirer.net/1132629/water-rationing-looms-as-angat-nears-critical-low",
 "inq19b": "https://newsinfo.inquirer.net/1132952/angat-water-for-metro-manila-cut-further-reduction-till-june-30/amp",
 "mb19b": "https://mb.com.ph/2019/06/22/nwrb-to-cut-water-allocation-as-angat-dam-breaches-critical-level",
 "inq19c": "https://newsinfo.inquirer.net/?p=1133181",
 "inq19d": "https://newsinfo.inquirer.net/?p=1133412",
 "ss19": "https://www.sunstar.com.ph/pampanga/local-news/consumers-urged-to-conserve-water",
 "jesam": "https://journals.uplb.edu.ph/index.php/JESAM/article/download/1038/861",
 "mb19c": "https://mb.com.ph/2019/7/6/water-level-at-angat-dam-goes-down-anew",
 "ss19b": "https://www.sunstar.com.ph/pampanga/local-news/water-woes-return-as-angat-dam-level-dips-anew",
 "inq19e": "https://newsinfo.inquirer.net/1139509/angat-dam-water-level-dips-further-nears-critical-level-again",
 "ps19d": "https://philstar.com/headlines/2019/07/11/1933867/angat-water-level-dips-critical-anew",
 "inq19f": "https://newsinfo.inquirer.net/1140898/angat-dam-water-level-continues-to-drop-friday-july-12",
 "inq19g": "https://newsinfo.inquirer.net/?p=1141474",
 "inq23": "https://newsinfo.inquirer.net/1799142/angat-dam-now-below-minimum-operating-level/amp",
 "inq23b": "https://newsinfo.inquirer.net/1901096/angat-dam-level-dips-farms-still-to-get-supply",
 "abs23": "https://abs-cbn.com/news/08/03/23/angat-dam-level-rises-to-198-meters-after-monsoon-rains",
 "ps24a": "https://philstar.com/nation/2024/02/13/2332900/angat-dams-water-level-continues-decline",
 "ps24b": "https://www.pressreader.com/philippines/the-philippine-star/20240305/281715504571262",
 "ps24c": "https://www.pressreader.com/philippines/the-philippine-star/20240308/281736979414616",
 "ps24d": "https://www.pressreader.com/philippines/the-philippine-star/20240313/281706914653706",
 "mb24a": "https://mb.com.ph/2024/3/20/san-roque-pantabangan-dams-hit-lowest-water-levels-since-2018-pagasa",
 "ps24e": "https://www.pressreader.com/philippines/the-philippine-star/20240326/281749864353782",
 "mb24b": "https://mb.com.ph/2024/4/20/angat-dam-water-level-continues-to-drop-pagasa",
 "mb24c": "https://mb.com.ph/2024/5/17/pagasa-continues-to-call-for-water-conservation-amid-angat-dam-s-declining-levels",
 "inq24a": "https://newsinfo.inquirer.net/?p=1942361",
 "rap24": "https://rappler.com/?p=2680634",
 "inq24b": "https://newsinfo.inquirer.net/1944975/angat-dam-water-level-at-178-meters-still-below-operating-level-of-180",
 "inq24c": "https://newsinfo.inquirer.net/?p=1950609",
 "inq26a": "https://newsinfo.inquirer.net/2259455/nia-banks-on-rains-as-angat-dam-level-dips-further",
 "mb26a": "https://mb.com.ph/2026/05/11/angat-dam-drops-below-180-meter-minimum-operating-level-pagasa",
 "inq26b": "https://newsinfo.inquirer.net/2229360/dam-watch-water-levels-dip-in-key-dams-as-el-nino-threat-looms",
 "inq26c": "https://newsinfo.inquirer.net/2229766/pagasa-dam-water-levels-start-to-decrease",
 "mb26b": "https://mb.com.ph/2026/05/26/pagasa-says-angat-dam-unlikely-to-hit-critical-level-this-year-despite-continued-decline",
 "mb26c": "https://mb.com.ph/2026/06/17/angat-dam-water-level-continues-to-drop-despite-rains",
 "mb26d": "https://mb.com.ph/2026/06/24/angat-dam-may-hit-critical-level-as-water-level-continues-to-decline-pagasa",
 "gma26": "https://www.gmanetwork.com/news/weather/content/993051/explainer-what-happens-when-angat-dam-hits-critical-level/story/",
 "bw26": "https://bworldonline.com/the-nation/2026/06/29/759759/angat-dam-less-than-a-meter-from-critical-level-lpa-may-slow-depletion-pagasa/",
 "mb26e": "https://mb.com.ph/2026/06/30/angat-dam-breaches-critical-160-meter-level",
 "inq26d": "https://newsinfo.inquirer.net/2256301/maynilads-buffers-to-ensure-adequate-water-supply-despite-el-nino",
 "mb26f": "https://mb.com.ph/2026/07/22/angat-dam-water-level-falls-to-record-low-15212-meters",
 "mb26g": "https://mb.com.ph/2026/08/03/angat-dam-slowly-recovering-from-record-low-water-level-pagasa-says",
 "tr26a": "https://tribune.net.ph/2026/08/10/angat-dam-records-nearly-9-meter-increase-over-past-24-hours-other-dams-monitored-pagasa",
 "tr26b": "https://tribune.net.ph/2026/08/23/five-ph-dams-post-water-level-rise-others-record-slight-decrease-pagasa",
 "ps26": "https://www.philstar.com/nation/2026/10/18/2564072/angat-dam-water-level-inches-amid-strong-el-nio",
 "inq26e": "https://newsinfo.inquirer.net/2335533/el-nino-alert-how-a-strong-event-could-threaten-metro-manilas-water-supply",
}
A = "Angat"
# 1997-98
a(A,"1998-09-15",158.15,"PAGASA (E. Juanillo, AWCI meeting, Oct 2010)",U["pag10"],kind="episode_low",ep=E97,note="lowest level of the 1997-98 El Nino")
a("La Mesa","1998",68.75,"Manila Bulletin, 14 Mar 2019 (PAGASA)",U["mb19lm"],prec="year",kind="record_low",ep=E97,note="La Mesa record low until 2019; date in 1998 not given")
# 2002-07
a(A,"2002-06-27",179.09,"Philippine Star, 1 Jul 2002 (MWSS)",U["ps02"],ep=E02,note="'last Thursday' before 1 Jul 2002")
a(A,"2004-01",175.23,"Philippine Star, 20 Jan 2004 (Bulacan PDMO)",U["ps04"],prec="month",ep=E04,note="day not given")
a(A,"2006-10-25",192.80,"Philippine Star, 26 Oct 2006 (MWSS)",U["ps06"],ep=E06,note="'lowest recorded level this year'; announced 25 Oct")
# 2009-10
a(A,"2010-01-13",201.6,"SunStar, 14 Jan 2010 (PAGASA)",U["ss10"],ep=E09)
a(A,"2010-01-14",201.2,"SunStar, 14 Jan 2010 (PAGASA)",U["ss10"],ep=E09)
for d,v,rc in [("Angat",190.21,196.44),("Pantabangan",201.58,207.45),("Ambuklao",740.28,752.00),("Binga",560.40,574.00),("San Roque",246.32,249.06),("Magat",155.39,182.78)]:
    a(d,"2010-03-05",v,"PAGASA (E. Juanillo, AWCI meeting, Oct 2010)",U["pag10"],ep=E09,note=f"06:00; PAGASA rule curve {rc} m")
a(A,"2010-05-09",174.0,"Inquirer, 9 May 2014 (PAGASA, R. Orendain)",U["inq14"],ep=E09,note="rounded to the metre in the source")
a(A,"2010-07-06",159.37,"Philippine Star, 7 Jul 2010 (Angat dam official)",U["ps10"],ep=E09,note="'yesterday'")
a(A,"2010-07-18",157.57,"Philippine Star, 27 Jun 2019 (PAGASA, S. Serrano: 157.56)",U["ps19b"],kind="episode_low",ep=E09,
  note="record low until 2026; sources give 157.55-157.76 and 13 or 18 July; PAGASA's hydrologist gives 18 July")
# 2014
a(A,"2014-05-01",183.62,"Manila Times, May 2014",U["mt14"],ep=E14)
a(A,"2014-05-09",180.85,"Inquirer, 10 May 2014 (PAGASA)",U["inq14b"],ep=E14,note="'Friday morning'")
# 2015-16
a(A,"2015-06-21",172.85,"Inquirer, 22 Jun 2015 (PAGASA)",U["inq15"],ep=E15)
a(A,"2015-06-22",172.66,"Inquirer, 22 Jun 2015 (PAGASA)",U["inq15"],ep=E15)
for d,v in [("Ipo",100.37),("Binga",570.84),("San Roque",236.00),("Magat",181.9)]:
    a(d,"2015-06-21",v,"Inquirer, 22 Jun 2015 (PAGASA)",U["inq15"],ep=E15,note="'on Sunday'")
a(A,"2015-07-17",176.20,"PNA, 18 Jul 2015 (PAGASA)",U["pna15"],ep=E15)
a(A,"2015-07-18",178.40,"PNA, 18 Jul 2015 (PAGASA)",U["pna15"],ep=E15)
a(A,"2016-03-03",205.86,"Manila Bulletin via SEARCA, 3 Mar 2017 (PAGASA)",U["searca17"],ep=E15,note="'exactly a year ago' from 3 Mar 2017")
a(A,"2016-03-10",204.41,"SunStar (PAGASA)",U["ss16"],ep=E15,note="year inferred from the article's El Nino context (strong El Nino weakening)")
a(A,"2016-04-02",198.57,"Inquirer, 3 Apr 2016",U["inq16"],ep=E15)
a(A,"2017-03-03",209.89,"Manila Bulletin via SEARCA, 3 Mar 2017 (PAGASA)",U["searca17"],ep="2017 (neutral)",note="comparison year")
# 2018-19
a("La Mesa","2019-03-05",69.47,"BusinessMirror, 11 Mar 2019 (MWSS)",U["bw19lm"],ep=E18)
a("La Mesa","2019-03-07",69.25,"Manila Bulletin, 9 Mar 2019 (PAGASA)",U["mb19lm2"],ep=E18,note="'Thursday'")
a("La Mesa","2019-03-14",68.74,"Manila Bulletin, 14 Mar 2019 (PAGASA)",U["mb19lm"],ep=E18,note="new record low")
a(A,"2019-03-14",199.63,"Manila Bulletin, 14 Mar 2019 (PAGASA)",U["mb19lm"],ep=E18)
a(A,"2019-03-24",195.91,"Philippine Star, 25 Mar 2019 (PAGASA)",U["ps19a"],ep=E18)
a(A,"2019-04-26",180.73,"BusinessWorld, 26 Apr 2019 (NWRB)",U["bw19"],ep=E18)
a(A,"2019-04-27",180.32,"Philippine Star, 28 Apr 2019 (PAGASA)",U["ps19c"],ep=E18)
a(A,"2019-04-28",179.97,"Philippine Star, 28 Apr 2019 (PAGASA)",U["ps19c"],ep=E18,note="dam operator gave 179.83")
a(A,"2019-06-12",164.48,"Tempo, 14 Jun 2019 (PAGASA)",U["tempo19"],ep=E18)
a(A,"2019-06-13",164.02,"Tempo, 14 Jun 2019 (PAGASA)",U["tempo19"],ep=E18)
a(A,"2019-06-17",161.20,"Inquirer, 21 Jun 2019 (PAGASA)",U["inq19a"],ep=E18,note="'Monday'")
a(A,"2019-06-20",160.50,"Inquirer, 21 Jun 2019 (PAGASA)",U["inq19a"],ep=E18,note="'Thursday'")
a(A,"2019-06-21",160.28,"Inquirer, 22 Jun 2019 (PAGASA)",U["inq19b"],ep=E18,note="'Friday'")
a(A,"2019-06-22",159.78,"Manila Bulletin, 22 Jun 2019 (PAGASA)",U["mb19b"],ep=E18)
a(A,"2019-06-23",159.43,"Inquirer, 23 Jun 2019 (PAGASA)",U["inq19c"],ep=E18)
a(A,"2019-06-24",159.09,"Inquirer, 24 Jun 2019 (PAGASA)",U["inq19d"],ep=E18)
a(A,"2019-06-25",158.77,"SunStar, 25 Jun 2019",U["ss19"],ep=E18)
a(A,"2019-06-26",158.40,"Philippine Star, 27 Jun 2019 (PAGASA)",U["ps19b"],ep=E18,note="'yesterday'; lowest figure found for 2019")
a(A,"2019-06-30",159.54,"JESAM (UPLB journal), citing Sabillo 2019",U["jesam"],ep=E18)
a(A,"2019-07-05",161.69,"Manila Bulletin, 6 Jul 2019 (PAGASA)",U["mb19c"],ep=E18)
a(A,"2019-07-06",161.45,"Manila Bulletin, 6 Jul 2019 (PAGASA)",U["mb19c"],ep=E18)
a(A,"2019-07-07",161.22,"SunStar, 7 Jul 2019 (PAGASA)",U["ss19b"],ep=E18)
a(A,"2019-07-08",161.01,"Inquirer, 9 Jul 2019 (PAGASA)",U["inq19e"],ep=E18)
a(A,"2019-07-09",160.58,"Inquirer, 9 Jul 2019 (PAGASA)",U["inq19e"],ep=E18)
a(A,"2019-07-10",160.30,"Philippine Star, 11 Jul 2019 (PAGASA)",U["ps19d"],ep=E18)
a(A,"2019-07-11",159.93,"Philippine Star, 11 Jul 2019 (PAGASA)",U["ps19d"],ep=E18)
a(A,"2019-07-12",159.69,"Inquirer, 12 Jul 2019 (PAGASA)",U["inq19f"],ep=E18)
a(A,"2019-07-14",159.15,"Inquirer, 14 Jul 2019 (PAGASA)",U["inq19g"],ep=E18,note="given as 0.85 m below 160 m")
# 2023-24
a(A,"2023-07-07",180.45,"Inquirer, Jul 2023 (PAGASA)",U["inq23"],ep=E23,note="'Friday'")
a(A,"2023-07-08",179.99,"Inquirer, Jul 2023 (PAGASA)",U["inq23"],ep=E23,note="'Saturday'")
a(A,"2023-07-10",179.23,"Inquirer, 8 Feb 2024 (photo caption)",U["inq23b"],ep=E23)
a(A,"2023-08-03",198.0,"ABS-CBN, 3 Aug 2023 (NWRB)",U["abs23"],ep=E23,note="rounded to the metre; NWRB said about 178 m on 14 Jul")
a(A,"2024-01-24",212.11,"Inquirer, 8 Feb 2024",U["inq23b"],ep=E23,note="year's high")
a(A,"2024-02-11",209.10,"Philippine Star, 13 Feb 2024 (PAGASA)",U["ps24a"],ep=E23)
a(A,"2024-02-12",208.92,"Philippine Star, 13 Feb 2024 (PAGASA)",U["ps24a"],ep=E23)
a(A,"2024-03-04",204.96,"Philippine Star, 5 Mar 2024 (PAGASA)",U["ps24b"],ep=E23,note="date taken as the day before publication")
a(A,"2024-03-07",204.06,"Philippine Star, 8 Mar 2024 (PAGASA)",U["ps24c"],ep=E23)
a(A,"2024-03-12",202.78,"Philippine Star, 13 Mar 2024 (PAGASA)",U["ps24d"],ep=E23)
a(A,"2024-03-20",200.99,"Manila Bulletin, 20 Mar 2024 (PAGASA)",U["mb24a"],ep=E23)
a("San Roque","2024-03-20",236.38,"Manila Bulletin, 20 Mar 2024 (PAGASA)",U["mb24a"],ep=E23,note="lowest since 2018 per article")
a("Pantabangan","2024-03-20",179.59,"Manila Bulletin, 20 Mar 2024 (PAGASA)",U["mb24a"],ep=E23,note="lowest since 2018 per article")
a(A,"2024-03-25",200.05,"Philippine Star, 26 Mar 2024 (PAGASA)",U["ps24e"],ep=E23)
a(A,"2024-04-19",192.52,"Manila Bulletin, 20 Apr 2024 (PAGASA)",U["mb24b"],ep=E23)
a(A,"2024-04-20",192.11,"Manila Bulletin, 20 Apr 2024 (PAGASA)",U["mb24b"],ep=E23)
a(A,"2024-05-16",181.85,"Manila Bulletin, 17 May 2024 (PAGASA)",U["mb24c"],ep=E23)
a(A,"2024-05-17",181.59,"Manila Bulletin, 17 May 2024 (PAGASA)",U["mb24c"],ep=E23)
a(A,"2024-05-20",180.73,"Inquirer, 20 May 2024 (PAGASA, 08:00)",U["inq24a"],ep=E23)
a(A,"2024-05-22",180.07,"Rappler, 23 May 2024 (PAGASA)",U["rap24"],ep=E23)
a(A,"2024-05-23",179.68,"Rappler, 23 May 2024 (PAGASA)",U["rap24"],ep=E23)
a(A,"2024-05-26",178.8,"Inquirer, 26 May 2024 (PAGASA)",U["inq24b"],ep=E23)
for d,v in [("San Roque",225.8),("Magat",177.1),("Ambuklao",743.3)]:
    a(d,"2024-05-26",v,"Inquirer, 26 May 2024 (PAGASA)",U["inq24b"],ep=E23)
a(A,"2024-06-03",179.04,"Inquirer, Jun 2024 (Bulacan PDRRMO)",U["inq24c"],ep=E23)
# 2026-27
for d,v in [("2025-12-17",213.62),("2026-01-18",210.39),("2026-02-19",206.47),("2026-03-18",201.18),("2026-04-15",191.35),("2026-05-19",177.43),("2026-06-20",165.51),("2026-07-02",160.34),("2026-07-03",160.00),("2026-07-04",159.57),("2026-07-07",157.68)]:
    a(A,d,v,"Inquirer, 8 Jul 2026 (Bulacan PDRRMO / PAGASA)",U["inq26a"],ep=E26,note="'Tuesday' = 7 Jul" if d=="2026-07-07" else "")
a(A,"2026-05-11",179.78,"Manila Bulletin, 11 May 2026 (PAGASA)",U["mb26a"],ep=E26)
a(A,"2026-05-12",179.12,"Inquirer Dam Watch, May 2026 (PAGASA)",U["inq26b"],ep=E26,note="day inferred from the next two readings")
a(A,"2026-05-13",178.85,"Inquirer, May 2026 (PAGASA)",U["inq26c"],ep=E26,note="day inferred: 'a day earlier' than Thursday 14 May")
a(A,"2026-05-14",178.52,"Inquirer, May 2026 (PAGASA)",U["inq26c"],ep=E26,note="'Thursday'")
a(A,"2026-05-26",174.83,"Manila Bulletin, 26 May 2026 (PAGASA)",U["mb26b"],ep=E26)
for d,v in [("2026-06-06",171.14),("2026-06-07",170.58),("2026-06-09",169.86),("2026-06-15",167.48)]:
    a(A,d,v,"Manila Bulletin, 17 Jun 2026 (Bulacan PDRRMO)",U["mb26c"],ep=E26)
a(A,"2026-06-24",163.51,"Manila Bulletin, 24 Jun 2026 (PAGASA)",U["mb26d"],ep=E26,note="also given as 163.5")
a(A,"2026-06-25",162.94,"GMA, Jun 2026 (PAGASA)",U["gma26"],ep=E26)
a(A,"2026-06-28",161.33,"BusinessWorld, 29 Jun 2026 (PAGASA)",U["bw26"],ep=E26,note="another site gave 161.23")
a(A,"2026-06-29",160.71,"BusinessWorld, 29 Jun 2026 (PAGASA)",U["bw26"],ep=E26)
a(A,"2026-06-30",159.95,"Manila Bulletin, 30 Jun 2026 (PAGASA)",U["mb26e"],ep=E26,note="Inquirer (PDRRMO) gave 159.97")
a(A,"2026-07-01",159.90,"Inquirer, Jul 2026 (PAGASA)",U["inq26d"],ep=E26,note="'Wednesday'")
a(A,"2026-07-22",152.12,"Manila Bulletin, 22 Jul 2026 (PAGASA)",U["mb26f"],ep=E26)
a(A,"2026-07-25",150.60,"Manila Bulletin, 3 Aug 2026 (PAGASA)",U["mb26g"],kind="episode_low",ep=E26,note="new all-time record low; another outlet gave 150.55")
a(A,"2026-08-03",155.41,"Manila Bulletin, 3 Aug 2026 (PAGASA)",U["mb26g"],ep=E26)
a(A,"2026-08-10",170.47,"Daily Tribune, 10 Aug 2026 (PAGASA)",U["tr26a"],ep=E26,note="rise of nearly 9 m in 24 h")
a(A,"2026-08-22",190.47,"Daily Tribune, 23 Aug 2026 (PAGASA)",U["tr26b"],ep=E26)
a(A,"2026-08-23",191.10,"Daily Tribune, 23 Aug 2026 (PAGASA)",U["tr26b"],ep=E26)
a(A,"2026-10-17",209.47,"Philippine Star, 18 Oct 2026 (PAGASA)",U["ps26"],ep=E26)
a(A,"2026-10-18",209.51,"Philippine Star, 18 Oct 2026 (PAGASA)",U["ps26"],ep=E26)
a(A,"2026-11-03",208.70,"Inquirer, Nov 2026 (PAGASA)",U["inq26e"],ep=E26)
out = sys.argv[1] if len(sys.argv) > 1 else "dam_levels_news_1998_2026.csv"
R.sort(key=lambda r: (r["date"], r["dam"]))
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(R[0])); w.writeheader(); w.writerows(R)
print(len(R), "rows ->", out)
