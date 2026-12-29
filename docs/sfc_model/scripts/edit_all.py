#!/usr/bin/env python3
"""Tracked changes and comments for pages 1-5 (Sections 1 and 2) of PH_SFC_Model_Specification.docx."""
import re
import subprocess
import sys
from xml.sax.saxutils import escape

SKILL = open('/home/claude/sfc/skilldir.txt').read().strip()
UN = '/home/claude/sfc/un'
DOC = f'{UN}/word/document.xml'
AUTH, INIT, DATE = 'Alper Aras', 'AA', '2026-12-29T00:00:00Z'

x = open(DOC, encoding='utf8').read()
rid = [9000]
cid = [0]


def nid():
    rid[0] += 1
    return rid[0]


def ins(text, rpr=''):
    return (f'<w:ins w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}"><w:r>{rpr}'
            f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:ins>')


def dele(text, rpr=''):
    return (f'<w:del w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}"><w:r>{rpr}'
            f'<w:delText xml:space="preserve">{escape(text)}</w:delText></w:r></w:del>')


def comment(text):
    cid[0] += 1
    c = cid[0]
    subprocess.run([sys.executable, f'{SKILL}/scripts/comment.py', UN, text, '--id', str(c),
                    '--author', AUTH, '--initials', INIT], check=True, capture_output=True)
    start = f'<w:commentRangeStart w:id="{c}"/>'
    end = (f'<w:commentRangeEnd w:id="{c}"/><w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr>'
           f'<w:commentReference w:id="{c}"/></w:r>')
    return start, end


RUN = re.compile(r'<w:r>(<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>)?(<w:lastRenderedPageBreak/>)?<w:t(?: xml:space="preserve")?>([^<]*)</w:t></w:r>', re.S)


def rep(old, new, why):
    """Replace old by new inside one run, as a tracked deletion plus insertion, with a comment."""
    global x
    eo = escape(old)
    hits = [m for m in RUN.finditer(x) if eo in m.group(3)]
    if len(hits) != 1:
        raise SystemExit(f'{len(hits)} runs contain: {old[:60]}')
    m = hits[0]
    rpr = m.group(1) or ''
    t = m.group(3)
    lrpb = m.group(2) or ''
    a, b = t.split(eo, 1)

    def plain(s, pb=''):
        return f'<w:r>{rpr}{pb}<w:t xml:space="preserve">{s}</w:t></w:r>' if s else ''
    s, e = comment(why) if why else ('', '')
    body = (dele(old, rpr) if old else '') + ((mk_runs(new, rpr) if ('_{' in new or '^{' in new) else ins(new, rpr)) if new else '')
    x = x[:m.start()] + plain(a, lrpb) + s + body + e + plain(b) + x[m.end():]


def para_after(anchor, text, why, style_from=None):
    """Insert a new tracked paragraph after the paragraph whose text contains anchor."""
    global x
    ea = escape(anchor)
    i = x.find(ea)
    if i < 0 or x.find(ea, i + 1) >= 0:
        raise SystemExit(f'anchor not unique: {anchor[:60]}')
    ps = max(x.rfind('<w:p ', 0, i), x.rfind('<w:p>', 0, i))
    pe = x.find('</w:p>', i) + 6
    p = x[ps:pe]
    ppr = re.search(r'<w:pPr>.*?</w:pPr>', p, re.S)
    ppr = ppr.group(0) if ppr else '<w:pPr></w:pPr>'
    ppr = re.sub(r'<w:ins w:id="\d+" w:author="[^"]*" w:date="[^"]*"/>', '', ppr).replace('<w:rPr></w:rPr>', '')
    mark = f'<w:rPr><w:ins w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}"/></w:rPr>'
    if '<w:rPr>' in ppr:
        ppr = re.sub(r'<w:rPr>', '<w:rPr>' + mark[7:-8], ppr, count=1)
    else:
        ppr = ppr.replace('</w:pPr>', mark + '</w:pPr>')
    rpr = ''
    for r1 in re.finditer(r'<w:r>(<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>)', p, re.S):
        if 'CommentReference' in r1.group(1):
            continue
        if 'vertAlign' not in r1.group(1):
            rpr = r1.group(1)
        break
    s, e = comment(why) if why else ('', '')
    body_ = mk_runs(text, rpr) if ('_{' in text or '^{' in text) else ins(text, rpr)
    newp = f'<w:p>{ppr}{s}{body_}{e}</w:p>'
    x = x[:pe] + newp + x[pe:]


def row_after(anchor_cell, cells, why):
    """Insert a tracked table row after the row holding anchor_cell, copying its formatting."""
    global x
    i = x.find(escape(anchor_cell))
    rs = max(x.rfind('<w:tr ', 0, i), x.rfind('<w:tr>', 0, i))
    re_ = x.find('</w:tr>', i) + 7
    row = x[rs:re_]
    row = re.sub(r' w14:paraId="[^"]*"', '', row)
    row = row.replace('<w:trPr><w:cantSplit/></w:trPr>',
                      f'<w:trPr><w:cantSplit/><w:ins w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}"/></w:trPr>')
    texts = re.findall(r'<w:t>([^<]*)</w:t>', row)
    assert len(texts) == 3, texts
    for k, (old, new) in enumerate(zip(texts, cells)):
        rpr = '<w:rPr><w:sz w:val="17"/><w:szCs w:val="17"/></w:rPr>'
        s, e = comment(why) if (why and k == 0) else ('', '')
        row = row.replace(f'<w:r>{rpr}<w:t>{old}</w:t></w:r>', s + ins(new, rpr) + e, 1)
    x = x[:re_] + row + x[re_:]


# ---------------- Title block
rep('specification · November 2026', 'specification · November 2026, revised December 2026',
    'Revision date added so readers can tell this version from the November draft.')

# ---------------- 1. Introduction
rep('for the Department of Finance (DOF). ',
    'for the Department of Finance (DOF), the Department of Budget and Management (DBM), the Bureau of the Treasury '
    '(BTr), the Office of Civil Defense (OCD), the Philippine Atmospheric, Geophysical and Astronomical Services '
    'Administration (PAGASA) and the other institutions that plan and finance disaster risk reduction and response. ',
    'Users widened as agreed: not only the finance institutions (DOF: disaster risk financing strategy and Fiscal '
    'Risks Statement; DBM: allocation of disaster funds; BTr: least-cost financing) but also OCD (national disaster '
    'risk reduction and management planning and fund allocation), PAGASA (which keeps and updates the catastrophe '
    'models) and other relevant agencies.')
rep('risk transfer and, last, new borrowing.',
    'and, last, new borrowing, after the insurance and risk-transfer payouts that the event itself triggers are netted. Its results are meant to feed the Fiscal Risks Statement that the '
    'Development Budget Coordination Committee (DBCC) publishes with the budget, the update of the national '
    'disaster risk financing strategy, and the planning and allocation of disaster funds. PAGASA keeps the '
    'catastrophe models, so updated hazard and exposure data can flow into the model.',
    'States where the results are used. The DBCC publishes a Fiscal Risks Statement with the budget (FY 2026 '
    'edition); disaster risk is one of the risks it covers.')

rep('The shocks come from two models developed alongside it: a catastrophe (CAT) model for typhoon wind and riverine '
    'flood, built on the Oasis platform, and an El Niño framework that turns paths of the Relative Oceanic Niño Index '
    '(RONI) and the Indian Ocean Dipole index (DMI) into shocks to agriculture, labor productivity, electricity prices '
    'and food prices. UNDRR delivers the same shocks to DEFINE-PH, the macro-financial model of the Bangko Sentral ng '
    'Pilipinas (BSP), so both models work from the same inputs. The SFC model adds what the DOF needs: the fiscal cost '
    'of disasters, how it is financed and what it does to public debt.',
    'The shocks come from two sets of models developed alongside it. The catastrophe (CAT) models run on the '
    'open-source Oasis Loss Modelling Framework (Oasis LMF): an inland flood model for river and surface-water flooding, '
    'including flooding from typhoon rain, and the KatRisk typhoon wind model, both on KatRisk stochastic event sets. '
    'Neither covers storm surge. Rice harvest losses come from a separate crop loss model run on the same events. The '
    'El Niño framework turns a monthly path of the Relative Oceanic Niño Index (RONI) into quarterly shocks to crop '
    'production, the world rice price, food prices, labor productivity and electricity prices, with the Indian Ocean '
    'Dipole index (DMI) kept as a variant. It is updated each month from the seasonal forecasts of the Copernicus '
    'Climate Change Service (C3S) and comes with stress paths. The SFC model turns these shocks into what the users '
    'need: the fiscal cost of disasters, how it is financed and what it does to growth, prices and public debt.',
    'Updated to the models actually used. Flood: Oasis Philippines inland flood model (river and pluvial, typhoon rain '
    'included; KatRisk event set). Typhoon: KatRisk wind model run in Oasis (confirmed). Storm surge is out of both. Rice '
    'losses come from the separate crop model on the same events. El Niño: RONI is the main driver (DMI kept as a '
    'variant), shocks are refreshed monthly from C3S and come with stress paths. The reference to DEFINE-PH is removed '
    'as agreed: this model stands on its own.')

rep('The model has eight sectors: households; three producing sectors (agriculture, industry, services); banks; the '
    'central bank; government; and the rest of the world. These match the institutional sectors of the BSP flow of '
    'funds, except that firms are split by activity, which is where El Niño acts differently.',
    'The model has nine sectors: households; three producing sectors (agriculture, industry, services); banks; social '
    'security institutions and insurers; the central bank; government; and the rest of the world. These follow the '
    'institutional sectors of the flow of funds of the Bangko Sentral ng Pilipinas (BSP), except that firms are split by activity, which is where El Niño '
    'acts differently, and that social security institutions and insurers form a sector of their own (Section 2).',
    'Ninth sector agreed (29 December 2026); reasons under Section 2. BSP is written in full here because its first '
    'mention moved.')

# ---------------- 1.1
rep('Average annual disaster losses are estimated at about 2 percent of GDP, or about 4 percent of government spending.',
    'Estimates of average annual losses differ with the method: the Asian Development Bank (ADB) puts them at 0.7 to 1 '
    'percent of gross domestic product (GDP), and the World Bank puts the direct fiscal cost at about 0.5 percent of GDP '
    'a year, with a peak of almost 4.5 percent of GDP in 2013 after Typhoon Haiyan (OECD, 2026). The World Bank '
    'catastrophe model used for the 2022 bank stress test gives an average annual typhoon damage of 0.23 percent of the '
    'capital stock and a 1-in-100-year damage of 2.2 percent (Hallegatte et al., 2022). The model will use its own '
    'average annual loss from the Oasis models.',
    'The figure of 2 percent of GDP and 4 percent of spending could not be found in any source. Replaced with sourced '
    'estimates: ADB, Disaster Resilience in Asia (2021); OECD Economic Survey of the Philippines 2026 (World Bank '
    'fiscal cost and the Haiyan peak); World Bank/AIR damage rates by return period in Hallegatte et al. (2022). '
    'GDP is also written in full at first use.')

rep('The economy is growing but remains sensitive to these shocks. Real GDP grew 5.7 percent in 2024 and 4.4 percent '
    'in 2025.',
    'Growth has slowed, and the economy remains sensitive to these shocks. Real GDP grew 5.7 percent in 2024 and 4.4 '
    'percent in 2025, and only 2.4 and 2.1 percent year on year in the second and third quarters of 2026, as public '
    'construction fell after the investigations into flood-control projects.',
    'Updated with the 2026 quarters (PSA, 9 November 2026). The fall in public construction after the flood-control '
    'investigations is directly relevant here, because it is public disaster-prevention spending.')
rep('National government debt stood at ₱17.7 trillion at the end of 2025, about 63 percent of GDP, and the national '
    'government cash deficit was about 5.6 percent of GDP. The BSP raised its policy rate from 4.25 percent in March to '
    '5.00 percent in August 2026 to contain price risks, so financing conditions are tightening.',
    'National government debt stood at ₱17.7 trillion at the end of 2025, 63.2 percent of GDP, and at ₱19.7 trillion, '
    '66.9 percent of GDP, at the end of September 2026; the national government cash deficit was 5.6 percent of GDP in '
    '2025. The BSP raised its policy rate in five steps from 4.25 percent to 5.75 percent between April and December '
    '2026, and the Governor said in August that the next decision would depend largely on the severity of El Niño and on wage adjustments. '
    'Financing conditions have tightened.',
    'Updated: BTr debt to end-September 2026 (66.9 percent of GDP, highest since 2004); policy rate reached 5.75 '
    'percent on 17 December 2026 after hikes in April, June, August, October (50 basis points) and December. The '
    'Governor tied the August decision partly to El Niño, which shows why El Niño belongs in this model.')

rep('the National Disaster Risk Reduction and Management Fund (NDRRMF) was ₱20.5 billion in the 2024 budget, of which '
    '₱7.9 billion was allotted to agency quick response funds and ₱1 billion to parametric insurance of government '
    'assets through the GSIS.',
    'the National Disaster Risk Reduction and Management Fund (NDRRMF) was ₱20.5 billion in the 2024 budget, '
    'including ₱1 billion for parametric insurance of government assets through the Government Service Insurance '
    'System (GSIS). Agency quick response funds (QRF) of ₱7.9 billion sit in the agencies\u2019 own budgets on top of '
    'it, local governments must set aside at least 5 percent of their regular revenue as local disaster funds, 30 '
    'percent of which is a quick response fund, and the Philippine Crop Insurance Corporation (PCIC) insures farmers '
    'with premiums paid from the budget (₱4.5 billion in 2024).',
    'Correction: the ₱7.9 billion of agency QRFs is not part of the ₱20.5 billion NDRRMF; it is built into agency '
    'budgets (DBM, April 2024). Added the local disaster fund rule of Republic Act 10121 (5 percent of revenue, 30 '
    'percent of it as QRF) and PCIC crop insurance, which matters for El Niño and typhoon rice losses. GSIS written in '
    'full.')
rep("contingent credit such as the World Bank's Catastrophe Deferred Drawdown Option (US$500 million approved in "
    "2015), risk transfer such as the US$225 million catastrophe bond the World Bank issued for the Philippines in 2019, and, last, new borrowing.",
    'contingent credit such as the World Bank\u2019s Catastrophe Deferred Drawdown Options (Cat DDO; the US$500 million '
    'line approved in November 2023 was drawn after Typhoon Kalmaegi in November 2025, and a sixth line of US$600 '
    'million was approved in December 2026) and the contingent disaster financing of the ADB, and, last, new '
    'borrowing. Risk-transfer payouts, such as those of the US$225 million catastrophe bond the World Bank issued for '
    'the Philippines in 2019 and of the National Indemnity Insurance Program (NIIP) through which the GSIS has insured '
    'government buildings since 2024, arrive when the event triggers them and are used before these layers.',
    'Updated: the 2015 line is long closed. Current contingent credit is the 2023 Cat DDO (drawn in full after '
    'Kalmaegi/Tino, World Bank press release 28 November 2025) and Cat DDO 6 approved on 23 December 2026, plus ADB '
    'contingent disaster financing (December 2024). Added the BTr/GSIS National Indemnity Insurance Program (from '
    'January 2024, public schools first).')

rep('insurance payouts arrive as capital transfers from abroad;',
    'insurance payouts come from the GSIS or the PCIC, and only the part they have reinsured abroad comes back from '
    'abroad, as reinsurance recoveries in the current account;',
    'Accounting correction: the government\u2019s insurer is the GSIS, a domestic institution. Only the reinsured '
    'share comes from abroad. The parametric cover and the catastrophe bond paid from abroad directly; the GSIS '
    'indemnity cover does not.')

# ---------------- 1.2 Main features
para_after('Output is the minimum of demand and capacity (O4).',
           'El Niño enters as quarterly paths of shocks: a central path from the latest C3S forecast, a 1997–98-type '
           'stress path and a worst case, each showing the El Niño effect alone, while weather that is not El Niño '
           'stays in the baseline. Flood and typhoon damage can be conditioned on the El Niño phase, so the two '
           'sources combine without double counting.',
           'New: matches the El Niño framework as delivered in December 2026 (central, 1997-98-type and worst-case '
           'paths; El Niño effect only). The El Niño-phase conditioning of CAT damage was agreed in October 2026.')
para_after('Output is the minimum of demand and capacity (O4).',
           'Catastrophe model results enter in three forms (Section 5): the average annual loss (AAL) sets the expected '
           'damage in the baseline; losses at chosen return periods, read from the aggregate and occurrence exceedance '
           'probability curves (AEP and OEP) as probable maximum losses (PML), define stress tests; and the simulated '
           'years of the event set give a distribution of fiscal outcomes by Monte Carlo. In the baseline the annual loss '
           'is placed in quarters by the seasonal pattern of past typhoon and flood losses; stress tests and Monte Carlo '
           'runs place each event in its own quarter.',
           'New: how the Oasis outputs (AAL, AEP, OEP, PML and the year loss table) enter the model. AAL is additive '
           'and gives the baseline; PML is not additive, so a stress test uses whole simulated years near the chosen '
           'return period rather than scaled AAL shares. OEP gives a single-event stress (one large typhoon), AEP an '
           'annual stress (several events in one year). CAT results are annual, the model is quarterly, hence the '
           'seasonal placement. Details go into Section 5.')
rep('capital transfers carry grants and risk-transfer payouts.',
    'capital transfers from abroad carry grants and catastrophe bond and parametric payouts; social security '
    'institutions and insurers pay the insurance claims on government assets and crops, and the share they have '
    'reinsured returns from abroad as reinsurance recoveries in the current account (W7, W8).',
    'Follows the GSIS and PCIC correction in Section 1.1 and the rest-of-world block (W7, W8).')
rep('so it matches the PSA core CPI (P10);',
    'so it matches the core consumer price index (CPI) of the Philippine Statistics Authority (PSA) (P10);',
    'PSA and CPI written in full at first use.')
para_after('the policy rule can weight core inflation to look through supply shocks (CB1).',
           'Fiscal results are reported on the national government basis that the BTr and the DOF use (cash deficit '
           'and outstanding debt), and on a general government basis that nets out government securities held by '
           'social security institutions.',
           'New: DOF and BTr report national government debt; DOF also publishes general government debt, which '
           'consolidates the social security institutions. Both follow directly from the ninth sector.')

# ---------------- 2. Design choices
rep('Trade, transport, BPO, finance-related services, tourism, other services',
    'Trade, transport, business process outsourcing (BPO), finance-related services, tourism, other services',
    'BPO written in full at first use.')
rep('Policy rate, currency, reserves, FX reserves', 'Policy rate, currency, bank reserves, foreign-exchange reserves',
    'Wording: avoids the unexplained FX and the double use of reserves.')
rep('National and local government, consolidated',
    'National government and local government units, consolidated; social security institutions shown separately',
    'Makes the boundary with the new sector explicit.')
rep('El Niño production shocks for rice, corn, vegetables and fruits; flood and typhoon harvest losses',
    'El Niño production shocks for rice, corn, vegetables and fruits; flood and typhoon rice losses from the crop loss '
    'model',
    'The CAT side delivers harvest losses for rice only (other crops need their own vulnerability curves).')
rep('Remittances, rice and fuel imports, FDI, exchange rate',
    'Remittances, rice and fuel imports, foreign direct investment (FDI), reinsurance recoveries, exchange rate',
    'FDI written in full; reinsurance recoveries added because the reinsured share of payouts comes from abroad.')
rep('Client (DOF): relief, El Niño response, public reconstruction, financing waterfall, debt',
    'Main users (DOF, DBM, BTr, OCD): relief, El Niño response, public reconstruction, financing waterfall, debt',
    'Follows the wider list of users in Section 1.')
para_after('Most agricultural surplus is paid to households as mixed income',
           'Households are one sector. Effects on poverty and on farm and non-farm households are shown afterwards '
           'from the Family Income and Expenditure Survey (FIES), using the model\u2019s paths for incomes and prices.',
           'Agreed (29 December 2026): one household sector in the model; distribution and poverty effects computed '
           'outside it from FIES microdata, which keeps the model small.')
row_after('Universal, commercial, thrift and rural banks',
          ['Social security institutions and insurers',
           'GSIS, Social Security System (SSS), PCIC, private non-life insurers',
           'Second-largest holders of peso government bonds; insurance of government assets and crops, partly '
           'reinsured abroad'],
          'Proposed new sector. Reasons: (1) contractual savings and tax-exempt institutions, mostly SSS and GSIS, '
          'held 31.9 percent of peso government bonds at end-2023 against 46.2 percent for banks (ADB '
          'AsianBondsOnline, March 2024), so leaving them out puts a third of the financing of deficits in the wrong '
          'balance sheet; (2) the GSIS (National Indemnity Insurance Program, parametric cover) and the PCIC (crop '
          'insurance) pay claims that are layers of the waterfall; (3) without them the model cannot show general '
          'government debt, which DOF publishes. Cost: one more column in the balance sheet and transactions-flow '
          'matrix and a few simple equations. Agreed on 29 December 2026.')
rep('The financial sector is banks and the BSP. Insurance and pension funds are left out for now; insurance claims '
    'after disasters would be the first addition.',
    'The financial sector is banks, social security institutions and insurers, and the BSP. Social security '
    'institutions and insurers are kept simple: their holdings of government securities follow their reserves, '
    'their claims follow insured losses from the catastrophe model and the El Niño crop shocks, and their reinsured '
    'share is paid from abroad.',
    'Follows the new sector. Behavior is deliberately simple so the sector adds accounting completeness, not '
    'estimation burden.')
rep(', consistent with the seasonality methodology prepared separately.',
    ', consistent with the seasonality methodology prepared separately. Catastrophe model results are annual and are '
    'placed in quarters: in the baseline by the seasonal pattern of past losses in OCD and National Disaster Risk '
    'Reduction and Management Council (NDRRMC) records, and in stress tests and Monte Carlo runs by the dates of the '
    'events.',
    'CAT results are delivered per year (decided November 2026), so the quarterly model needs a rule to place them.')


# ---------------- References for the new sources (pages 1-5)
R = 'Source added for a claim in Sections 1 and 2.'
para_after('Armas, J. C., Lu, Y., MacDonald, M.',
           'Asian Development Bank (2021). Disaster Resilience in Asia. Manila: ADB, July 2021 (estimate of annual '
           'disaster losses as reported by the Philippine Daily Inquirer, 2 July 2021).', R)
para_after('Asian Development Bank (2021). Disaster Resilience in Asia.',
           'Asian Development Bank (2024). Report and Recommendation of the President: Proposed Multiyear Contingent '
           'Disaster Financing Program and Policy-Based Loan, Republic of the Philippines (Project 57309-001). Manila: '
           'ADB, December 2024.', R)
para_after('Asian Development Bank (2024). Report and Recommendation',
           'Asian Development Bank (2024). AsianBondsOnline Philippines Market Summary, March 2024 (investor profile of '
           'peso government bonds, December 2023). Manila: ADB.', R)
para_after('Bangko Sentral ng Pilipinas (2026). Monetary Policy Report, February 2026.',
           'Bangko Sentral ng Pilipinas (2026). Monetary Board policy decisions of April, June, August, October '
           'and December 2026 on the target reverse repurchase rate. Manila: BSP.', R)
para_after('Bündnis Entwicklung Hilft and Institute for International Law',
           'Bureau of the Treasury (2024). BTr implements the National Indemnity Insurance Program for strategically '
           'important government assets. Press release, 1 January 2024. Manila: BTr.', R)
para_after('Bureau of the Treasury (2024). BTr implements',
           'Bureau of the Treasury (2026). Outstanding national government debt, end-December 2025 and end-September '
           '2026. Manila: BTr.', R)
para_after('Department of Budget and Management (2024). General Appropriations Act FY 2024',
           'Development Budget Coordination Committee (2025). FY 2026 Fiscal Risks Statement. Manila: Department of '
           'Budget and Management.', R)
para_after('OECD (2026). OECD Economic Surveys: Philippines 2026.',
           'Philippine Statistics Authority (2026). Gross domestic product, third quarter 2026. Release of 9 November '
           '2026. Quezon City: PSA.', R)
para_after('World Bank (2019). \u201cWorld Bank Catastrophe Bond Transaction',
           'World Bank (2025). "World Bank Releases US$500 Million to Assist Philippines after Typhoon Kalmaegi '
           '(\u201cTino\u201d)." Press release, 28 November 2025.', R)
para_after('World Bank (2025). "World Bank Releases US$500 Million',
           'World Bank (2026). Philippines Sixth Disaster Risk Management Development Policy Loan with a Catastrophe '
           'Deferred Drawdown Option (Cat DDO 6), US$600 million, approved 23 December 2026.', R)
para_after('Republic Act No. 7653 (1993).',
           'Republic Act No. 10121 (2010). Philippine Disaster Risk Reduction and Management Act of 2010. Republic of '
           'the Philippines.', R)


# =====================================================================
# Pages 6-10: Section 3 (accounting) and Section 4.1 (output block)
# =====================================================================
from tbltools import grid as _grid


def mk_runs(markup, rpr):
    """Runs for text with _{sub} and ^{sup} markup, all inside one tracked insertion."""
    out = []
    for m in re.finditer(r'_\{([^}]*)\}|\^\{([^}]*)\}|([^_^]+|[_^])', markup):
        if m.group(1) is not None:
            t, va = m.group(1), 'subscript'
        elif m.group(2) is not None:
            t, va = m.group(2), 'superscript'
        else:
            t, va = m.group(3), None
        r = rpr
        if va:
            r = (rpr.replace('</w:rPr>', f'<w:vertAlign w:val="{va}"/></w:rPr>') if rpr
                 else f'<w:rPr><w:vertAlign w:val="{va}"/></w:rPr>')
        out.append(f'<w:r>{r}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>')
    return f'<w:ins w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}">' + ''.join(out) + '</w:ins>'


def ins_before(anchor, markup, why, rpr=''):
    """Insert tracked runs (with sub/superscripts) just before the run whose text starts with anchor."""
    global x
    hits = [m for m in RUN.finditer(x) if m.group(3).startswith(escape(anchor))]
    if len(hits) != 1:
        raise SystemExit(f'{len(hits)} runs start with: {anchor[:50]}')
    m = hits[0]
    s, e = comment(why) if why else ('', '')
    x = x[:m.start()] + s + mk_runs(markup, rpr or (m.group(1) or '')) + e + x[m.start():]


def tracked_table_replace(table_index_hint, new_grid, widths, why, after_heading):
    """Mark the old table as deleted and insert a rebuilt table right after it."""
    global x
    hs = [m.start() for m in re.finditer(re.escape(escape(after_heading)), x)
          if 'w:pStyle w:val="Heading' in x[max(0, m.start() - 800):m.start()]]
    assert len(hs) == 1, (after_heading, len(hs))
    h = hs[0]
    s = x.find('<w:tbl>', h)
    e = x.find('</w:tbl>', s) + 8
    T = x[s:e]
    rows = re.findall(r'<w:tr[ >].*?</w:tr>', T, re.S)
    tblpr = re.search(r'<w:tblPr>.*?</w:tblPr>', T, re.S).group(0)
    tblpr = re.sub(r'<w:tblW w:w="\d+"', f'<w:tblW w:w="{sum(widths)}"', tblpr)

    # ---- old table: every row and run deleted
    def kill(row):
        row = re.sub(r'<w:t( xml:space="preserve")?>', '<w:delText xml:space="preserve">', row)
        row = row.replace('</w:t>', '</w:delText>')
        row = re.sub(r'(<w:r>.*?</w:r>)', lambda m: f'<w:del w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}">{m.group(1)}</w:del>', row, flags=re.S)
        mark = f'<w:del w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}"/>'
        if '<w:trPr>' in row:
            row = row.replace('</w:trPr>', mark + '</w:trPr>', 1)
        else:
            row = re.sub(r'(<w:tr[^>]*>(?:<w:tblPrEx>.*?</w:tblPrEx>)?)', r'\1<w:trPr>' + mark + '</w:trPr>', row, count=1, flags=re.S)
        return row
    old_new = T.replace(''.join(rows), ''.join(kill(r) for r in rows)) if ''.join(rows) in T else None
    if old_new is None:
        old_new = T
        for r in rows:
            old_new = old_new.replace(r, kill(r), 1)

    # ---- templates from the old table
    def cells(r):
        return re.findall(r'<w:tc>.*?</w:tc>', r, re.S)
    hdr_tc = cells(rows[0])[1]
    lab_tc = cells(rows[1])[0]
    val_tc = cells(rows[1])[1]

    def rpr_of(tc):
        m = re.search(r'<w:r>(<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>)', tc, re.S)
        return m.group(1) if m else '<w:rPr><w:sz w:val="14"/><w:szCs w:val="14"/></w:rPr>'
    hdr_rpr, lab_rpr, val_rpr = rpr_of(hdr_tc), rpr_of(lab_tc), re.sub(r'<w:vertAlign[^>]*/>', '', rpr_of(val_tc))

    def make_tc(tmpl, text, rpr, w):
        tcpr = re.search(r'<w:tcPr>.*?</w:tcPr>', tmpl, re.S).group(0)
        tcpr = re.sub(r'<w:tcW w:w="\d+"', f'<w:tcW w:w="{w}"', tcpr)
        ppr = re.search(r'<w:pPr>.*?</w:pPr>', tmpl, re.S)
        ppr = ppr.group(0) if ppr else '<w:pPr></w:pPr>'
        ppr = re.sub(r'<w:rPr>.*?</w:rPr>', '', ppr, flags=re.S)
        ppr = ppr.replace('</w:pPr>', f'<w:rPr><w:ins w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}"/></w:rPr></w:pPr>')
        body = mk_runs(text, rpr) if text else ''
        return f'<w:tc>{tcpr}<w:p>{ppr}{body}</w:p></w:tc>'

    trpr_hdr = re.search(r'<w:trPr>.*?</w:trPr>', rows[0], re.S)
    trpr_body = re.search(r'<w:trPr>.*?</w:trPr>', rows[1], re.S)

    def trpr(base):
        b = base.group(0) if base else '<w:trPr></w:trPr>'
        return b.replace('</w:trPr>', f'<w:ins w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}"/></w:trPr>')
    new_rows = []
    for k, r in enumerate(new_grid):
        tcs = []
        for j, (txt, w) in enumerate(zip(r, widths)):
            if k == 0:
                tcs.append(make_tc(hdr_tc, txt, hdr_rpr, w))
            elif j == 0:
                tcs.append(make_tc(lab_tc, txt, lab_rpr, w))
            else:
                tcs.append(make_tc(val_tc, txt, val_rpr, w))
        new_rows.append('<w:tr>' + trpr(trpr_hdr if k == 0 else trpr_body) + ''.join(tcs) + '</w:tr>')
    grid_xml = '<w:tblGrid>' + ''.join(f'<w:gridCol w:w="{w}"/>' for w in widths) + '</w:tblGrid>'
    new_tbl = f'<w:tbl>{tblpr}{grid_xml}{"".join(new_rows)}</w:tbl>'
    cs, ce = comment(why)
    note = (f'<w:p><w:pPr><w:spacing w:before="120" w:after="60"/><w:rPr><w:ins w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}"/></w:rPr></w:pPr>'
            f'{cs}{mk_runs("Revised table (December 2026):", "<w:rPr><w:b/><w:sz w:val=\"16\"/><w:szCs w:val=\"16\"/></w:rPr>")}{ce}</w:p>')
    x = x[:s] + old_new + note + new_tbl + x[e:]
    return _grid(T)


def _norm(g):
    out = []
    for r in g:
        rr = []
        for c in r:
            c = c.replace('_{CB}', '_{cb}').replace('_{CB,', '_{cb,').replace('i_{Wg}', 'i_{W,g}').replace('ΔE_{W}', 'ΔE^{W}')
            c = 'E^{W}' if c == 'E_{W}' else c
            c = '− GP' if c == '− G' else c
            rr.append(c)
        out.append(rr)
    return out


def insert_col(g, after, header, values):
    """Insert a column after index `after`; values maps row label -> cell markup."""
    out = []
    for k, r in enumerate(g):
        v = header if k == 0 else values.get(r[0], '')
        out.append(r[:after + 1] + [v] + r[after + 1:])
    return out


def insert_row(g, after_label, row):
    i = [r[0] for r in g].index(after_label)
    return g[:i + 1] + [row] + g[i + 1:]


import zipfile as _zf
_orig = _zf.ZipFile('/home/claude/sfc/PH_SFC_Model_Specification.docx').read('word/document.xml').decode()
_tb = [(m.start(), _orig.find('</w:tbl>', m.start()) + 8) for m in re.finditer(r'<w:tbl>', _orig)]
BS0 = _grid(_orig[_tb[1][0]:_tb[1][1]])
TFM0 = _grid(_orig[_tb[2][0]:_tb[2][1]])
CL0 = _grid(_orig[_tb[3][0]:_tb[3][1]])
SI = 'Social security and insurers'

# ---------------- 3.1 balance sheet
bs = insert_col(BS0, 5, SI, {
    'Peso deposits': 'M_{si}',
    'Government securities': 'B_{si}',
    'Net worth': '− NW_{si}'})
bs = insert_row(bs, 'BSP lending to banks',
                ['BSP securities and term deposits', '', '', '', '', 'Z', '', '− Z', '', '', '0'])
bs = insert_row(bs, 'Firm equity (book value)',
                ['Pension reserves', 'IR', '', '', '', '', '− IR', '', '', '', '0'])
W11 = [1950, 1250, 1250, 1250, 1250, 1400, 1400, 1350, 1450, 1700, 600]
rep('Each column sums to zero once net worth is included; each financial row sums to zero, so the sum of all net '
    'worth equals the value of fixed capital.',
    'Each column sums to zero once net worth is included; each financial row sums to zero, so the sum of all net '
    'worth equals the value of fixed capital. The column for social security institutions and insurers holds their '
    'deposits and government securities against the insurance and pension reserves they owe to households. The BSP '
    'absorbs bank liquidity mainly through its own securities, the term deposit facility and the overnight reverse '
    'repurchase facility, shown together as Z.',
    'Two changes to the balance sheet. (1) New column for the ninth sector (agreed). (2) New row Z: the BSP drains '
    'liquidity mostly with its own instruments, not by selling government securities. As of mid-November 2025 its '
    'operations had absorbed ₱1.5 trillion, 42.4 percent of it through BSP securities (BSP Monetary Policy Report, '
    'December 2025). With Z the BSP balance sheet closes on Z (CB4) and BSP holdings of government securities B_cb '
    'can no longer turn negative, which the old closure allowed.')
bs = _norm(bs)
tracked_table_replace(1, bs, W11,
                      'Rebuilt balance sheet: new column for social security institutions and insurers (deposits '
                      'M_si, government securities B_si, net worth NW_si), new row Z for BSP securities and term '
                      'deposits held by banks, new row IR for insurance and pension reserves owed to households. All '
                      'other cells are unchanged. Every new row and column sums to zero.',
                      '3.1 Balance sheet')

# ---------------- 3.2 transactions-flow matrix
t = insert_col(TFM0, 5, SI, {
    'Interest on deposits': 'i_{M}·M_{si,−1}',
    'Interest on government securities': 'i_{B}·B_{si,−1}',
    'Change in deposits': '− ΔM_{si}',
    'Change in government securities': '− ΔB_{si}'})
for i, r in enumerate(t):
    if r[0] == 'Capital transfers from abroad (grants, risk-transfer payouts)':
        t[i] = ['Capital transfers from abroad (grants, parametric insurance and catastrophe bond payouts)'] + r[1:]
    if r[0] == 'Change in FX reserves':
        t[i] = ['Change in foreign-exchange reserves'] + r[1:]
t = insert_row(t, 'Social transfers and disaster relief',
               ['Insurance premiums', '− PR_{h}', '− PR_{a}', '− PR_{i}', '− PR_{s}', '', 'PR', '', '− PR_{g}', '', '0'])
t = insert_row(t, 'Insurance premiums',
               ['Insurance claims', 'CL_{h}', 'CL_{a}', 'CL_{i}', 'CL_{s}', '', '− CL', '', 'CL_{g}', '', '0'])
t = insert_row(t, 'Insurance claims',
               ['Reinsurance premiums less recoveries', '', '', '', '', '', '− (RP − RR)', '', '', 'RP − RR', '0'])
t = insert_row(t, 'Capital transfers from abroad (grants, parametric insurance and catastrophe bond payouts)',
               ['Budget support to GOCCs for disaster damage', '', 'KG^{GOCC}_{a}', 'KG^{GOCC}_{i}', 'KG^{GOCC}_{s}', '', '', '', '− KG^{GOCC}', '', '0'])
t = insert_row(t, 'Interest on reserves and BSP lending',
               ['Interest on BSP securities and term deposits', '', '', '', '', 'i_{Z}·Z_{−1}', '', '− i_{Z}·Z_{−1}', '', '', '0'])
t = insert_row(t, 'Change in BSP lending to banks',
               ['Change in BSP securities and term deposits', '', '', '', '', '− ΔZ', '', 'ΔZ', '', '', '0'])
t = insert_row(t, 'Change in firm equity',
               ['Change in pension reserves', '− ΔIR', '', '', '', '', 'ΔIR', '', '', '', '0'])
t = _norm(t)
tracked_table_replace(2, t, W11,
                      'Rebuilt transactions-flow matrix. New column for social security institutions and insurers. '
                      'Pension contributions and benefits of the GSIS and SSS are treated as financial flows: they change '
                      'the reserves IR (last new row), not household income, so household saving in pension funds is not '
                      'counted twice (a simpler form of the national accounts adjustment for pension entitlements). New '
                      'rows: insurance premiums PR paid by '
                      'households, firms and government (the government pays the premiums of the National Indemnity '
                      'Insurance Program and the PCIC crop insurance); insurance claims CL, which carry the disaster '
                      'payouts of the GSIS and the PCIC; reinsurance premiums less recoveries with the rest of the '
                      'world; interest on and change in BSP securities and term deposits Z; change in insurance and '
                      'pension reserves IR. Parametric and catastrophe bond payouts stay in capital transfers from '
                      'abroad (KT) because they are paid from abroad directly. Each new row sums to zero; the new '
                      'column is the budget constraint of the ninth sector (closed by B_si). Added on 29 December 2026: budget support to '
                      'government-owned and -controlled corporations for disaster damage (G16), from government to the producing sectors '
                      'that hold the GOCC assets.',
                      '3.2 Transactions-flow matrix')

# ---------------- 3.3 closure
cl = [r[:] for r in CL0]
for i, r in enumerate(cl):
    if r[0] == 'Central bank':
        cl[i] = ['Central bank', 'BSP securities and term deposits Z', 'CB4']
cl = insert_row(cl, 'Banks', ['Social security institutions and insurers', 'Government securities B_{si}', 'SI4'])
tracked_table_replace(3, cl, [2400, 2600, 4300],
                      'Closure updated: the ninth sector closes on its holdings of government securities B_si '
                      '(equation SI4 in a new block that will be added with Section 4); the BSP closes on Z, its '
                      'securities and term deposits, instead of on government securities.',
                      '3.3 Budget constraints and closure')
rep('With eight budget constraints', 'With nine budget constraints', 'Nine sectors now.')
ins_before('. It is left out of the solution', ' + B_{si}', 'The new sector holds government securities, so it '
           'enters the redundant equation.')
rep('net lending of all eight sectors', 'net lending of all nine sectors', 'Nine sectors now.')

# ---------------- 4.1 output block
rep('so nothing is counted twice. ',
    'so nothing is counted twice. S_{c} are the quarterly El Niño shocks of the path being run (central, 1997–98-type '
    'or worst case). The crop loss model covers rice only, so dr^{CAT}_{a} = ω^{V}_{rice} · dr^{CAT}_{rice}; dr^{CAT}_{rice} for a '
    'quarter is the share of that quarter\u2019s rice harvest lost, taken from the dates of the events in the '
    'simulated year. ',
    'Two clarifications. El Niño: the shocks come as quarterly paths (central, 1997-98-type, worst case). CAT: the '
    'crop loss model delivers rice only (other crops need their own vulnerability curves), so the agricultural '
    'harvest loss is the rice loss weighted by rice\u2019s value share; event dates place the loss in the right '
    'harvest quarter (wet-season rice is harvested in the second half of the year).')
rep('. The CAT model does not deliver losses to power plants or the grid, so availability θ',
    '. The CAT models do not cover power plants or the grid, so the outage path θ',
    'Power assets are outside the CAT models, as before; the outage path is now set from data, see the next comment.')

def row_ops(row_label, ops, why):
    global x
    i = x.find(f'>{row_label}</w:t>')
    rs = max(x.rfind('<w:tr ', 0, i), x.rfind('<w:tr>', 0, i))
    re_ = x.find('</w:tr>', i)
    seg = x[rs:re_]
    pos = 0
    first = True
    for run_text, old, new in ops:
        found = None
        for m in RUN.finditer(seg, pos):
            if m.group(3) == escape(run_text):
                found = m
                break
        if not found:
            raise SystemExit(f'run not found in {row_label}: {run_text!r}')
        rpr = found.group(1) or ''
        a_, b_ = run_text.split(old, 1)
        def plain(t):
            return f'<w:r>{rpr}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>' if t else ''
        cs, ce = comment(why) if first else ('', '')
        first = False
        body = dele(old, rpr) + (ins(new, rpr) if new else '')
        rep_xml = plain(a_) + cs + body + ce + plain(b_)
        seg = seg[:found.start()] + rep_xml + seg[found.end():]
        pos = found.start() + len(rep_xml)
    x = x[:rs] + seg + x[re_:]


row_ops('O10', [
    (' · (1 + s', ' · (1 + s', ''),
    ('H', 'H', ''),
    (') ;   θ', ')', ''),
    (' = 1 unless a scenario sets a grid outage', ' = 1 unless a scenario sets a grid outage',
     ' = 1 except after a typhoon or flood that cuts the grid'),
    (' stays at one unless a scenario sets an outage path by hand. s',
     ' stays at one unless a scenario sets an outage path by hand. s',
     ' is set from the observed duration of grid outages after past typhoons and floods, by grid, matched to the '
     'event (empirical downtime approach), and is one otherwise.'),
    ('H', 'H', ''),
    (' = 0 in the base case; it is kept as an option to reduce Mindanao hydropower capacity in drought scenarios.',
     ' = 0 in the base case; it is kept as an option to reduce Mindanao hydropower capacity in drought scenarios.', ''),
], 'Hydropower removed: the Mindanao hydropower option (s^H) was dropped from the El Niño framework at the October '
   '2026 BSP meeting because it showed no effect on prices, so it is taken out of the equation and the text (W4 and '
   'the notation follow in the later pages). The outage path after typhoons and floods now follows the empirical '
   'downtime approach agreed in September 2026: past events matched to observed outage durations by grid.')

rep(' is the new downtime (share of capital put out of action) delivered by the catastrophe model in the impact '
    'quarter, zero otherwise;',
    ' is the new downtime (share of capital put out of action) derived from the catastrophe model results (O14) in '
    'the impact quarter, zero otherwise;',
    'Oasis does not model business interruption, so downtime is derived from its results, not delivered by it.')
rep('Conversion of catastrophe-model downtime: a', 'Downtime from the catastrophe model results: o',
    'Same reason as O12.')
rep(' is the share of asset class k of sector j put out of action (affected exposure over total exposure), weighted '
    'by its capital share ω',
    ' is the share of asset class k of sector j put out of action, taken as the share of its exposure in locations '
    'where the event footprint causes damage above a threshold, weighted by its capital share ω',
    'Defines the affected exposure from the Oasis event footprints and the exposure data, since Oasis has no '
    'downtime module.')
rep(' is the delivered recovery period in quarters,',
    ' is the recovery period in quarters, from UNDRR estimates of downtime after past typhoons and floods,',
    'Recovery periods come from the downtime study of past events (assigned in September 2026), not from the CAT '
    'model.')
rep('The El Niño framework delivers the loss of work capacity by sub-sector, computed from hourly wet-bulb globe '
    'temperature (WBGT) with work-capacity functions for heavy, moderate and light work; the model aggregates it to '
    'its three producing sectors.',
    'The El Niño framework delivers the loss of work capacity for agriculture, electricity and the other sectors, '
    'computed from hourly wet-bulb globe temperature (WBGT) in the sun and in the shade with the Hothaps work-'
    'capacity function, as quarterly paths that show the El Niño effect alone; the model maps them to its three '
    'producing sectors (L1).',
    'Matches what the El Niño framework actually delivers: three groups (agriculture, electricity, other sectors), '
    'Hothaps function, outdoor (sun) and indoor (shade) WBGT. The sector mapping is updated in L1 in the next pages.')


# =====================================================================
# Pages 11-15: blocks L, P, F, H, BK, CB and G
# =====================================================================
from tbltools import cell_markup as _cm


def _row_span(label):
    for m in re.finditer(re.escape(f'>{label}</w:t>'), x):
        rs = max(x.rfind('<w:tr ', 0, m.start()), x.rfind('<w:tr>', 0, m.start()))
        re_ = x.find('</w:tr>', m.start()) + 7
        cells = list(re.finditer(r'<w:tc>.*?</w:tc>', x[rs:re_], re.S))
        if len(cells) == 3 and _cm(cells[0].group(0)).strip() == label and 'w:delText' not in cells[0].group(0) \
                and '<w:ins ' not in cells[0].group(0):
            return rs, re_, cells
    raise SystemExit(f'row not found: {label}')


def _kill_runs(seg):
    seg = re.sub(r'<w:t( xml:space="preserve")?>', '<w:delText xml:space="preserve">', seg)
    seg = seg.replace('</w:t>', '</w:delText>')
    return re.sub(r'(<w:r>.*?</w:r>)', lambda m: f'<w:del w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}">{m.group(1)}</w:del>', seg, flags=re.S)


def cell_replace(label, col, markup, why):
    """Replace the whole content of a cell (1 = equation, 2 = meaning) as a tracked change."""
    global x
    rs, re_, cells = _row_span(label)
    c = cells[col]
    cx = c.group(0)
    rpr_m = re.search(r'<w:r>(<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>)', cx, re.S)
    rpr = re.sub(r'<w:vertAlign[^>]*/>', '', rpr_m.group(1)) if rpr_m else ''
    first_p = cx.find('<w:p ')
    if first_p < 0:
        first_p = cx.find('<w:p>')
    body = _kill_runs(cx)
    s, e = comment(why)
    k = body.rfind('</w:p>')
    body = body[:k] + s + mk_runs(markup, rpr) + e + body[k:]
    a = rs + c.start()
    x = x[:a] + body + x[a + len(cx):]


def cell_append(label, col, markup, why):
    """Add tracked text at the end of a cell."""
    global x
    rs, re_, cells = _row_span(label)
    c = cells[col]
    cx = c.group(0)
    rpr_m = re.search(r'<w:r>(<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>)', cx, re.S)
    rpr = re.sub(r'<w:vertAlign[^>]*/>', '', rpr_m.group(1)) if rpr_m else ''
    s, e = comment(why)
    k = cx.rfind('</w:p>')
    new = cx[:k] + s + mk_runs(markup, rpr) + e + cx[k:]
    a = rs + c.start()
    x = x[:a] + new + x[a + len(cx):]


# ---- L block
cell_replace('L1', 1, 'h_{i} = ν_{elec} · H_{elec} + (1 − ν_{elec}) · H_{oth} ;   h_{s} = H_{oth} ;   h_{a} = 0',
             'The El Niño framework delivers heat losses for three groups only: agriculture, electricity and the other '
             'sectors (not by PSIC group or by construction). The mapping to the model\u2019s sectors is rewritten to '
             'match what is delivered.')
cell_replace('L1', 2, 'Heat loss of work capacity by sector. The El Niño framework delivers H_{k} = 1 − C^{1}_{k} / C^{0}_{k} '
             'for agriculture, electricity and the other sectors, as quarterly paths that show the El Niño effect alone. '
             'Electricity is weighted by its employment share ν_{elec} in industry; the rest of industry and all '
             'services take the other-sector shock. The agriculture shock is delivered but not used here, because the '
             'heat effect on farm output is already in the production shock (O3), so h_{a} = 0.  [EN]',
             'Same reason as the equation. The note on not using the agriculture heat shock keeps the double-counting '
             'rule explicit.')

# ---- P block
cell_replace('P1', 1, 'Δln w = ω_{0} + ω_{1} · π^{e} + ω_{2} · [ln(w/p^{C})^{T} − ln(w_{−1}/p^{C}_{−1})] − ω_{3} · UR_{−1} '
             '+ ω_{4} · Δln w^{min} ;   w_{j} = ϖ_{j} · w',
             'Minimum wages in the Philippines are set by the Regional Tripartite Wages and Productivity Boards and rise '
             'in steps; the BSP named wage adjustments, together with El Niño, as what its August 2026 decision would '
             'depend on. An exogenous minimum wage term lets scenarios include scheduled increases.')
cell_append('P1', 2, ' The employment-weighted regional minimum wage w^{min}, set by the Regional Tripartite Wages and '
            'Productivity Boards, enters as an exogenous path.', 'Explains the new term.')
cell_append('P7', 2, ' The rice tariff is τ_{R} = τ^{MFN} + τ^{SG}. The most-favoured-nation rate τ^{MFN} follows '
            'Executive Order 105 and the implementing guidelines of the Inter-Agency Group on Rice Tariff Adjustment: '
            'each quarter it is set from the monthly average free-on-board price of Vietnam 5 percent broken rice '
            'published by the Food and Agriculture Organization of the United Nations (FAO), P^{VN}. It is 15 percent while P^{VN} is at or above 367 US$/t, and 20, 25, 30 or 35 '
            'percent once P^{VN} falls below 367, 349, 331 or 315 US$/t. A change needs certification by the '
            'Department of Agriculture and is modelled with a one-quarter lag. The El Niño world rice price shock is '
            'applied to P^{VN} as the same percentage change. Because El Niño raises world prices, it can only lower τ^{MFN}, toward '
            'its 15 percent floor; the rule raises the tariff only when world prices fall. The safeguard '
            'duty τ^{SG} is exogenous: zero in the base case and 20 percent for three years in a safeguard scenario. '
            'A switch fixes τ^{MFN} at 15 percent. During an import suspension, as from September to December 2025, '
            'κ_{R} falls toward zero, so the retail price follows the palay price.',
            'Philippine rice trade policy changed three times since the draft. (1) EO 62 (2024) cut the tariff to 15 '
            'percent. (2) Imports were suspended from 1 September to 31 December 2025 (EO 102). (3) EO 105 introduced '
            'a quarterly price-indexed rate of 15 to 35 percent from January 2026. Checked 29 December 2026: the '
            'guidelines use the FAO Vietnam 5 percent broken price, with triggers of 367, 349, 331 and 315 US$/t for '
            '20, 25, 30 and 35 percent. The trigger was not reached and the rate stayed at 15 percent through 2026. '
            'The Department of Agriculture said in February 2026 it would move the benchmark to Vietnam DT8 rice, but '
            'no amended guideline was found. The Tariff Commission (final report made public in December 2026) recommended '
            'a 20 percent safeguard duty for three years on top of the tariff, on imports from Vietnam, Thailand, '
            'Myanmar and Pakistan; the Department of Agriculture had not decided by 29 December 2026. Hence τ^{SG} is '
            'a scenario switch. The 5 percent broken import halt from July 2026 shifts the import mix but not the '
            'tariff rate.')
cell_append('P14', 2, ' Since Executive Order 100 (October 2025), government agencies buy palay at regional floor '
            'prices, so for their purchases p^{palay} cannot fall below the floor price p^{floor}.',
            'EO 100 of 25 October 2025 set a floor price for government palay purchases; it limits how far the farm '
            'price can fall after a large harvest, which matters for the farm-income effect of shocks.')

# ---- F block
cell_replace('F3', 1, 'Π_{j} = GOS_{j} + i_{M} · M_{j,−1} − i_{Lj} · L_{j,−1} − i_{W} · xr · L^{W}_{j,−1} − PR_{j} − δ_{j} · '
             'p^{K} · K_{j,−1}', 'Insurance premiums PR_j are a cost to firms (new row of the transactions-flow matrix).')
cell_replace('F3', 2, 'Net profit after interest, insurance premiums and depreciation.', 'Follows the equation.')
cell_replace('F12', 1, 'FN_{j} = p^{K} · I_{j} − RE_{j} − δ_{j} · p^{K} · K_{j,−1} − CL_{j} − KG^{GOCC}_{j} − ΔE_{j} + ΔM_{j}',
             'Insurance claims CL_j received after a disaster pay for part of the reconstruction, so they reduce the '
             'need for loans.')
cell_append('F12', 2, ' Insurance claims CL_{j} received after a disaster, and budget support KG^{GOCC}_{j} for the assets of government-owned and -controlled corporations (G16), pay for part of the reconstruction.',
            'Follows the equation.')
cell_append('F17', 2, ' In the baseline, DMG_{j} in each quarter is the average annual loss (AAL) of sector j times the '
            'seasonal share of that quarter. In a stress test it is the loss of the simulated year chosen at the return '
            'period (occurrence or aggregate exceedance probability), placed in quarters by the dates of its events. In '
            'a Monte Carlo run each simulated year of the event set is run in turn.',
            'Core of the CAT integration: states how AAL, the PML at a return period and the full year loss table enter '
            'the damage ratio. Section 5 gives the details.')

# ---- H block
cell_replace('H1', 1, 'YH = WB + MI_{a} + DIV_{h} + i_{M} · M_{h,−1} + i_{B} · B_{h,−1} + TR + REM + CL_{h}',
             'Households receive insurance claims CL_h, including PCIC crop insurance indemnities to farm households '
             '(new row of the transactions-flow matrix). Pension benefits are not income here: they draw down reserves '
             '(SI1).')
cell_replace('H1', 2, 'Gross household income, including insurance claims CL_{h} (among them crop insurance indemnities '
             'to farm households).', 'Follows the equation.')
cell_replace('H3', 1, 'YD = YH − T_{h} − i_{Lh} · L_{h,−1} − PR_{h}', 'Households pay insurance premiums PR_h.')
cell_replace('H3', 2, 'Disposable income after tax, interest on household debt and insurance premiums.',
             'Follows the equation.')
cell_replace('H11', 1, 'ΔM_{h} = YD − C − p^{K} · I_{h} + ΔL_{h} − ΔHP − ΔB_{h} − ΔE_{h} − ΔIR',
             'The rise in insurance and pension reserves ΔIR (net pension contributions, SI1) is household saving held '
             'with the new sector, so it leaves deposits.')
cell_replace('H12', 1, 'V_{h} = HP + M_{h} + B_{h} + E_{h} + IR + p^{K} · K_{h} − L_{h}',
             'Insurance and pension reserves are household wealth (new row of the balance sheet).')

# ---- BK block
cell_append('BK6', 2, ' The ratio rr is 5 percent for universal and commercial banks since March 2025.',
            'Calibration fact: the BSP cut the reserve requirement of universal and commercial banks from 7 to 5 '
            'percent effective 28 March 2025.')
cell_replace('BK7', 1, 'F_{b} = Σ_{j} i_{Lj} · L_{j,−1} + i_{Lh} · L_{h,−1} + i_{B} · B_{b,−1} + i_{R} · R_{−1} + i_{Z} · '
             'Z_{−1} − i_{M} · M_{−1} − i_{A} · A_{−1}', 'Banks earn interest on BSP securities and term deposits Z.')
cell_replace('BK10', 1, 'ΔB_{b} = ΔM + ΔA + F_{b} − T_{b} − DIV_{b} − ΔL − ΔL_{h} − ΔR − ΔZ',
             'Banks\u2019 placements in BSP securities and term deposits use funds that would otherwise go to '
             'government securities.')
cell_append('BK10', 2, ' Holdings of BSP securities and term deposits Z are set by BSP operations (CB4).',
            'Explains who sets Z.')

# ---- CB block
cell_append('CB1', 2, ' The inflation target π^{T} is 3 percent, with a band of 2 to 4 percent.',
            'Calibration fact: BSP target of 3 percent within a 2 to 4 percent range.')
cell_replace('CB3', 1, 'Π_{cb} = i_{A} · A_{−1} + i_{B} · B_{cb,−1} + i_{W} · xr · FXR_{−1} − i_{R} · R_{−1} − i_{Z} · Z_{−1} '
             ';   F_{cb} = d_{cb} · Π_{cb}', 'The BSP pays interest on its securities and term deposits; only the '
             'declared dividend goes to the government, the rest is retained.')
cell_replace('CB3', 2, 'BSP profit Π_{cb}; the share d_{cb} declared as dividends under Republic Act 11211 is remitted '
             'to the national government. Under the Maharlika Investment Fund Act (Republic Act 11954, 2023) these '
             'dividends are earmarked for the Maharlika Investment Corporation and the increase in BSP capital.',
             'Philippine law: BSP dividends are declared under RA 11211, and RA 11954 earmarks them for the Maharlika '
             'Investment Corporation and the BSP\u2019s capital increase, so they are left out of the deficit (G8).')
cell_replace('CB4', 1, 'ΔZ = ΔA + ΔB_{cb} + xr · ΔFXR − ΔHP − ΔR − ΔG_{d} − (Π_{cb} − F_{cb}) ;   i_{Z} = i_{RRP} − sp^{Z}',
             'The BSP balance sheet now closes on Z (agreed with the matrices). Derived from the central bank column of '
             'the transactions-flow matrix, including retained profit. The rate on Z follows the policy rate less a small '
             'spread sp^Z, since BSP securities and term deposits are priced close to the policy rate.')
cell_replace('CB4', 2, 'BSP securities and term deposits close the BSP balance sheet: liquidity created by its lending, '
             'its purchases of securities and of foreign exchange, net of currency, bank reserves, government deposits '
             'and retained profit, is absorbed through Z. B_{cb} follows the BSP\u2019s own portfolio decisions '
             '(exogenous path).', 'Follows the equation.')
cell_replace('CB5', 1, 'NW_{cb} = NW_{cb,−1} + (Π_{cb} − F_{cb}) + FXR_{−1} · Δxr',
             'Retained profit now adds to BSP net worth.')
cell_replace('CB5', 2, 'BSP net worth changes through retained profit and the revaluation of its foreign reserves.',
             'Follows the equation.')

# ---- G block
cell_replace('G8', 1, 'DEF = GP + WB_{g} + TR + p^{K} · I_{g} + i_{B} · B_{g,−1} + i_{W,g} · xr · B^{W}_{g,−1} + PR_{g} + KG^{GOCC} − TP '
             '− T_{d} − CL_{g} − KT',
             'The government pays insurance premiums PR_g (National Indemnity Insurance Program with the GSIS, PCIC '
             'crop insurance premiums) and receives indemnity claims CL_g from the GSIS. KG^GOCC is budget support to GOCCs for disaster damage (G16). BSP dividends F_cb are taken '
             'out of the deficit (agreed 29 December 2026): under Republic Act 11954 they are earmarked for the '
             'Maharlika Investment Corporation and the BSP capital increase, so they cannot finance the budget.')
cell_append('G8', 2, ' PR_{g} are the premiums the government pays for the National Indemnity Insurance Program and '
            'for crop insurance; CL_{g} are the indemnity claims it receives from the GSIS; KG^{GOCC} is budget support to GOCCs for disaster damage (G16).', 'Follows the equation.')
cell_replace('G11', 1, 'd = (B_{g} + xr · B^{W}_{g}) / Σ_{0..3} GDP^{n}_{−k} ;   d^{GG} = (B_{g} − B_{si} + xr · B^{W}_{g}) / '
             'Σ_{0..3} GDP^{n}_{−k} ;   ḡ growth falls by ϑ · max(0, d − d^{ceil})',
             'Adds general government debt, which nets out government securities held by social security institutions, '
             'as DOF also publishes it.')
cell_replace('G11', 2, 'National government debt ratio d (BTr basis), general government debt ratio d^{GG} (approximate: '
             'nets out government securities held by social security institutions), and an optional consolidation '
             'rule above a debt ceiling.', 'Follows the equation.')
cell_append('G14', 2, ' Insurance and risk-transfer payouts (GSIS indemnity claims CL_{g}, parametric and catastrophe bond '
            'payouts in KT) are triggered by the event itself, not by the order of the layers, so they are netted from '
            'DIS before the layers are used.',
            'Waterfall correction: insurance payouts do not wait for the funds above them to run out; they arrive '
            'because the event happened. Netting them first avoids drawing on retention funds or borrowing for losses '
            'that insurance already covers.')


# ---- New SI block (4.7) after the bank block, later subsections renumbered
def heading_rep(old, new, why):
    global x
    for m in RUN.finditer(x):
        if m.group(3) == escape(old) and 'w:pStyle w:val="Heading' in x[max(0, m.start() - 700):m.start()]:
            rpr = m.group(1) or ''
            s_, e_ = comment(why)
            x = x[:m.start()] + s_ + dele(old, rpr) + ins(new, rpr) + e_ + x[m.end():]
            return
    raise SystemExit('heading not found: ' + old)


heading_rep('4.9 Rest of the world and the exchange rate (W)', '4.10 Rest of the world and the exchange rate (W)',
            'Renumbered after the new Section 4.7.')
heading_rep('4.8 Government (G)', '4.9 Government (G)', 'Renumbered after the new Section 4.7.')
heading_rep('4.7 Central bank (BSP) (CB)', '4.8 Central bank (BSP) (CB)', 'Renumbered after the new Section 4.7.')


def insert_block_after_table(anchor_heading, heading, intro, grid_rows, why):
    global x
    hs = [m.start() for m in re.finditer(re.escape(escape(anchor_heading)), x)
          if 'w:pStyle w:val="Heading' in x[max(0, m.start() - 800):m.start()]]
    h = hs[0]
    hp_s = max(x.rfind('<w:p ', 0, h), x.rfind('<w:p>', 0, h))
    hp = x[hp_s:x.find('</w:p>', h) + 6]
    h_ppr = re.search(r'<w:pPr>.*?</w:pPr>', hp, re.S).group(0)
    h_rpr = re.search(r'<w:r>(<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>)', hp, re.S)
    h_rpr = h_rpr.group(1) if h_rpr else ''
    ip_s = x.find('</w:p>', h) + 6
    ip = x[ip_s:x.find('</w:p>', ip_s) + 6]
    i_ppr = re.search(r'<w:pPr>.*?</w:pPr>', ip, re.S)
    i_ppr = i_ppr.group(0) if i_ppr else '<w:pPr></w:pPr>'
    ts = x.find('<w:tbl>', h)
    te = x.find('</w:tbl>', ts) + 8
    T = x[ts:te]
    rows = re.findall(r'<w:tr[ >].*?</w:tr>', T, re.S)
    widths = [int(w) for w in re.findall(r'<w:gridCol w:w="(\d+)"', T)]

    def mark(ppr):
        ppr = re.sub(r'<w:rPr>.*?</w:rPr>', '', ppr, flags=re.S)
        return ppr.replace('</w:pPr>', f'<w:rPr><w:ins w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}"/></w:rPr></w:pPr>')
    s_, e_ = comment(why)
    new = (f'<w:p>{mark(h_ppr)}{s_}{mk_runs(heading, h_rpr)}{e_}</w:p>'
           f'<w:p>{mark(i_ppr)}{mk_runs(intro, "")}</w:p>')
    cells = lambda r: re.findall(r'<w:tc>.*?</w:tc>', r, re.S)
    tmpl = [cells(rows[0]), cells(rows[1])]

    def tc(tm, text, k):
        tcpr = re.search(r'<w:tcPr>.*?</w:tcPr>', tm, re.S).group(0)
        ppr = re.search(r'<w:pPr>.*?</w:pPr>', tm, re.S)
        ppr = mark(ppr.group(0) if ppr else '<w:pPr></w:pPr>')
        rpr = re.search(r'<w:r>(<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>)', tm, re.S)
        rpr = re.sub(r'<w:vertAlign[^>]*/>', '', rpr.group(1)) if rpr else ''
        return f'<w:tc>{tcpr}<w:p>{ppr}{mk_runs(text, rpr) if text else ""}</w:p></w:tc>'
    trs = []
    for k, r in enumerate(grid_rows):
        base = rows[0] if k == 0 else rows[1]
        trpr = re.search(r'<w:trPr>.*?</w:trPr>', base, re.S)
        trpr = (trpr.group(0) if trpr else '<w:trPr></w:trPr>').replace(
            '</w:trPr>', f'<w:ins w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}"/></w:trPr>')
        tm = tmpl[0] if k == 0 else tmpl[1]
        trs.append('<w:tr>' + trpr + ''.join(tc(tm[j], txt, k) for j, txt in enumerate(r)) + '</w:tr>')
    tblpr = re.search(r'<w:tblPr>.*?</w:tblPr>', T, re.S).group(0)
    grid = '<w:tblGrid>' + ''.join(f'<w:gridCol w:w="{w}"/>' for w in widths) + '</w:tblGrid>'
    new += f'<w:tbl>{tblpr}{grid}{"".join(trs)}</w:tbl>'
    x = x[:te] + new + x[te:]


insert_block_after_table(
    '4.6 Banks (BK)', '4.7 Social security institutions and insurers (SI)',
    'The GSIS and the SSS collect pension contributions '
    'and invest them mostly in government securities; the GSIS also insures government assets, the PCIC insures crops, '
    'and private non-life insurers cover firms and households. Their behavior is kept simple, and data come from their '
    'published financial statements and the Insurance Commission.',
    [['No.', 'Equation', 'Meaning'],
     ['SI1', 'ΔIR = SC − SB ;   SC = τ^{SC} · WB ;   SB = b^{ret} · p^{C} · N^{ret}',
      'Pension reserves rise with contributions SC and fall with benefits SB (pensions to N^{ret} retirees). These are '
      'financial flows of households, not income.'],
     ['SI2', 'PR_{h} = q_{h} · p^{K} · K_{h} ;   PR_{j} = q_{j} · p^{K} · K_{j} ;   PR_{g} = PR^{NIIP} + PR^{PCIC} ;   PR = '
      'PR_{h} + Σ_{j} PR_{j} + PR_{g}',
      'Premiums: premium rates q times insured capital for households and firms; the government\u2019s premiums for '
      'the National Indemnity Insurance Program and for crop insurance are set in the budget.'],
     ['SI3', 'CL_{h} = s^{ins}_{h} · DMG_{h} + CL^{PCIC} ;   CL_{j} = s^{ins}_{j} · DMG_{j} ;   CL_{g} = s^{ins}_{g} · DMG_{g} ;   CL = CL_{h} '
      '+ Σ_{j} CL_{j} + CL_{g}',
      'Claims: the insured share s^{ins} of the damage from the catastrophe model (low for households and small firms, the '
      'covered share of public buildings for the government); CL^{PCIC} pays enrolled farmers for rice and corn lost '
      'to floods, typhoons and El Niño.  [CAT] [EN]'],
     ['SI4', 'RP = ρ^{re} · PR ;   RR = ρ^{re} · CL ;   ΔB_{si} = ΔIR + PR − CL − (RP − RR) + i_{M} · M_{si,−1} + i_{B} · '
      'B_{si,−1} − ΔM_{si}',
      'A share ρ^{re} of premiums and claims is passed to reinsurers abroad. Government securities close the budget '
      'constraint of the sector.'],
     ['SI5', 'M_{si} = ν_{si} · (PR + SC) ;   NW_{si} = M_{si} + B_{si} − IR',
      'Deposits held for payments, and net worth.']],
    'New block for the ninth sector, so its column of the transactions-flow matrix has its own equations and its '
    'closure (SI4). Kept simple on purpose. Data: GSIS and SSS financial statements, Insurance Commission industry '
    'statistics, PCIC reports, and the BTr table of government securities by holder.')


# =====================================================================
# Pages 16-20: rest of G, W block, Sections 5, 6 and 7
# =====================================================================
from tbltools import cell_markup as _cm2


def _row_any(label):
    """Find a 3-cell table row whose first cell reads `label` (markup), skipping tracked rows."""
    for m in re.finditer(r'<w:tr[ >].*?</w:tr>', x, re.S):
        cells = list(re.finditer(r'<w:tc>.*?</w:tc>', m.group(0), re.S))
        if len(cells) >= 2 and _cm2(cells[0].group(0)).strip() == label \
                and 'w:delText' not in cells[0].group(0) and '<w:ins ' not in cells[0].group(0):
            return m.start(), m.end(), cells
    raise SystemExit(f'row not found: {label}')


_old_row_span = _row_span


def _row_span(label):  # noqa: F811
    try:
        return _old_row_span(label)
    except SystemExit:
        return _row_any(label)


def new_row_after(label, cells_markup, why, template=None):
    """Insert a tracked row after the row whose first cell is label, copying the formatting of that row
    (or of the row whose first cell is template)."""
    global x
    rs, re_, cells = _row_any(label)
    if template:
        ts, te, _ = _row_any(template)
        row = x[ts:te]
    else:
        row = x[rs:re_]
    row = re.sub(r' w14:paraId="[^"]*"', '', row)
    row = re.sub(r' w14:textId="[^"]*"', '', row)
    mark = f'<w:ins w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}"/>'
    if '<w:trPr>' in row:
        row = row.replace('</w:trPr>', mark + '</w:trPr>', 1)
    else:
        row = re.sub(r'(<w:tr[^>]*>)', r'\1<w:trPr>' + mark + '</w:trPr>', row, count=1)
    out, pos = [], 0
    for k, c in enumerate(re.finditer(r'<w:tc>.*?</w:tc>', row, re.S)):
        cx = c.group(0)
        rpr_m = re.search(r'<w:r>(<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>)', cx, re.S)
        rpr = re.sub(r'<w:vertAlign[^>]*/>', '', rpr_m.group(1)) if rpr_m else ''
        rpr = re.sub(r'<w:b/>|<w:bCs/>', '', rpr) if k else rpr
        # keep the first paragraph only, emptied of runs and comment marks
        p_m = re.search(r'<w:p[ >].*?</w:p>', cx, re.S)
        if p_m is None or not cells_markup[k]:
            if p_m is not None:
                pe = re.sub(r'<w:r>.*?</w:r>|<w:commentRange(Start|End)[^>]*/>', '', p_m.group(0), flags=re.S)
                cx = cx[:p_m.start()] + pe + cx[p_m.end():]
            out.append(row[pos:c.start()] + cx)
            pos = c.end()
            continue
        p = p_m.group(0)
        p = re.sub(r'<w:r>.*?</w:r>|<w:ins [^>]*>.*?</w:ins>|<w:del [^>]*>.*?</w:del>|<w:commentRange(Start|End)[^>]*/>', '', p, flags=re.S)
        p = re.sub(r'(<w:pPr>.*?<w:rPr>)', r'\1' + f'<w:ins w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}"/>', p, count=1, flags=re.S) \
            if '<w:rPr>' in (re.search(r'<w:pPr>.*?</w:pPr>', p, re.S) or re.match('', '')).group(0) else \
            p.replace('</w:pPr>', f'<w:rPr><w:ins w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}"/></w:rPr></w:pPr>', 1)
        s, e = comment(why) if k == 0 else ('', '')
        k2 = p.rfind('</w:p>')
        p = p[:k2] + s + mk_runs(cells_markup[k], rpr) + e + p[k2:]
        newc = cx[:p_m.start()] + p + cx[cx.rfind('</w:p>') + 6:]
        out.append(row[pos:c.start()] + newc)
        pos = c.end()
    out.append(row[pos:])
    x = x[:re_] + ''.join(out) + x[re_:]


# ---- G1: rice tariff revenue
cell_append('G1', 2, ' Taxes on products of services (trade) include the rice tariff τ_{R} · xr · p^{R*} · M^{R} (P7, W5).',
            'The rice tariff is now a rule (P7) and a possible safeguard duty, so its revenue is shown explicitly; it '
            'falls when imports fall during a suspension and rises if a safeguard duty is imposed.')

# ---- W block
cell_append('W3', 2, ' p^{R*} is the world rice price on which the El Niño world rice price shock acts.',
            'Links the world rice price to the El Niño shock and to the tariff rule in P7.')
cell_replace('W4', 1, 'im^{fuel} = e^{fuel} · y^{DE}',
             'Hydropower removed: the Mindanao hydropower option was dropped from the El Niño framework at the October '
             '2026 BSP meeting (see O10), so the second term goes.')
cell_replace('W4', 2, 'Imported coal and fuel for power generation follow electricity demand.', 'Same reason.')
cell_replace('W5', 1, 'M^{R} = M̄^{R} · [1 + m_{1} · (1 − (1 − S_{rice}) · (1 − dr^{CAT}_{rice}))] · (1 − ι^{ban}) · '
             '[(1 + τ_{R}) / (1 + τ̄_{R})]^{−m2}',
             'Rice import policy now moves imports directly: the import suspension of September to December 2025, the '
             'tariff rule of EO 105 and a possible safeguard duty. ι^{ban} is the share of the quarter under a '
             'suspension (one for a full quarter), and m_{2} the import response to the tariff relative to its base '
             'value τ̄_{R}.')
cell_append('W5', 2, ' Import policy enters through ι^{ban}, the share of the quarter under an import suspension, and the '
            'tariff τ_{R} relative to its base value τ̄_{R} (P7).', 'Explains the new terms.')
cell_replace('W7', 2, 'Direct investment, grants and risk-transfer payouts U^{RT} paid from abroad when the event '
             'triggers them (catastrophe bonds and parametric cover placed directly with foreign counterparties). '
             'Indemnity claims on insured public assets, including parametric cover bought through the GSIS, are paid by '
             'the GSIS (CL_{g}, SI3); the reinsured part of all claims '
             'arrives as reinsurance recoveries RR in the current account (W8).  [CAT]',
             'With the social security and insurance sector added, insurance of public assets runs through the GSIS '
             '(National Indemnity Insurance Program) and reaches the economy from abroad only through reinsurance. '
             'Keeping it in KT as well would count it twice. KT keeps only payouts paid directly from abroad.')
cell_append('W8', 1, ' − (RP − RR)',
            'Reinsurance premiums paid abroad, less recoveries, are a flow with the rest of the world in the '
            'transactions-flow matrix, so the current account must include them; otherwise the rest-of-world column '
            'does not close. W9 and W10 take CA as it is, so they need no change.')
cell_append('W8', 2, ' It includes reinsurance premiums paid abroad less recoveries (RP − RR, SI4).', 'Explains the term.')

# ---- Section 5
rep('The catastrophe model delivers losses for typhoon wind and riverine flood by event or simulated year, return '
    'period, region, asset class and owner, for current climate, for El Niño years and for climate-change scenarios.',
    'The catastrophe models, the Oasis flood model and the KatRisk typhoon wind model, deliver losses by event and '
    'simulated year, region, asset class and owner, for current climate and for climate-change scenarios, with the '
    'statistics computed from them: average annual loss (AAL), the aggregate (AEP) and occurrence (OEP) exceedance '
    'probability curves, and probable maximum loss (PML) at chosen return periods.',
    'Names the two models and the loss statistics the model uses (AAL, AEP, OEP, PML), as agreed.')
rep('El Niño shocks are estimated net of floods and typhoons, and catastrophe losses are available for El Niño years, '
    'so the two can be combined in one run without double counting.',
    'El Niño shocks are estimated net of floods and typhoons, so the two can be combined in one run without double '
    'counting. Each simulated year in the Oasis and KatRisk event sets records its El Niño–Southern Oscillation (ENSO) state, so catastrophe losses '
    'for El Niño scenarios are drawn from the El Niño years of the event set.',
    'Confirmed by Oasis and KatRisk: the event sets record the ENSO state of each simulated year, so losses can be '
    'drawn from El Niño years. The old sentence said the same in less precise words.')
para_after('drawn from the El Niño years of the event set.',
           'How the catastrophe results enter, quarter by quarter. (1) Baseline: each quarter\u2019s damage is the AAL '
           'times that quarter\u2019s seasonal share of losses, taken from the timing of past events in OCD and NDRRMC '
           'records; most typhoon and flood losses fall in the third and fourth quarters. (2) Stress test: the '
           'simulated year at the chosen return period is run through the model, with each event placed in the '
           'quarter in which it occurs. The OEP curve picks the year with the largest single event, for one-event '
           'stress tests; the AEP curve picks the year with the largest total loss, for annual budget stress tests. '
           'Results are given for several return periods, for example 1 in 50, 1 in 100 and 1 in 250 years. (3) Monte '
           'Carlo, optional: the model is run once for each simulated year in a sample, so results come as '
           'distributions, for example the probability that the debt ratio passes a threshold or that the disaster '
           'funds run out within a year. Stress tests and Monte Carlo results are reported as differences from the '
           'AAL baseline.',
           'Sets out the three uses of the CAT results agreed in December 2026 (AAL baseline, return-period stress '
           'test, Monte Carlo) and how annual results are placed in quarters.')
para_after('How the catastrophe results enter, quarter by quarter.',
           'How the El Niño shocks enter. The El Niño framework delivers three quarterly paths: a central path from '
           'the latest C3S forecast, a 1997\u201398-type path and a worst case. Each shows the El Niño effect alone, so '
           'it enters as a difference from a baseline without El Niño. The paths are updated each month with the new '
           'forecast.',
           'States how the El Niño framework\u2019s paths enter, in the same way as the CAT results.')

cell_replace('World rice price s^{R*}', 2, 'P14, P7 (price and tariff rule), W3, W5, G1',
             'The world rice price also drives the tariff rule (P7), rice imports through the tariff (W5) and tariff '
             'revenue (G1).')
cell_replace('Heat loss of work capacity H_{k}', 1,
             'El Niño framework: WBGT in the sun and in the shade with the Hothaps work-capacity function, for '
             'agriculture, electricity and the other sectors (the agriculture loss is not used)',
             'Matches what the El Niño framework delivers (see L1).')
cell_replace('Damage DMG by asset class (pesos)', 2, 'F17 → F9, F10, H6, H7, G12, BK3, H4, W6, SI3, P12',
             'Damage also drives insurance claims (SI3).')
cell_replace('Downtime a_{jk} and recovery period R_{j}', 1,
             'Derived from the Oasis event footprints and the exposure data; recovery periods from UNDRR estimates of '
             'past events', 'Oasis has no downtime module (see O12 and O14).')
new_row_after('Downtime a_{jk} and recovery period R_{j}',
              ['Grid outage, availability θ^{E}', 'Observed outage durations by grid after past typhoons and floods, matched to '
               'the event (empirical downtime approach)', 'O10'],
              'Power assets are not in the CAT model, so outages after typhoons and floods come from observed '
              'durations (see O10).')
cell_replace('Risk-transfer payouts', 1, 'Triggered by the event (parametric and catastrophe bond terms), paid from abroad and netted before the waterfall layers',
             'Insurance of public assets now runs through the GSIS (see W7).')
new_row_after('Risk-transfer payouts',
              ['Reinsurance recoveries RR', 'Reinsured share of claims, paid from abroad', 'SI4 → W8'],
              'Reinsurance links the insurance sector to the rest of the world.')
new_row_after('Risk-transfer payouts',
              ['Insurance claims CL', 'Damage from the CAT model times insured shares; NIIP payouts through the GSIS; '
               'PCIC payouts for crop losses from floods, typhoons and El Niño', 'SI3 → H1, F12, G8, G14'],
              'New channel from the social security and insurance sector (SI).')
rep('It does not deliver losses to power plants or the electricity grid, so the electricity supply ceiling (O10) is not '
    'moved by the CAT model.',
    'It does not deliver losses to power plants or the electricity grid, so the electricity supply ceiling (O10) moves '
    'only through grid outages set from observed outage durations after past events.',
    'Matches the revised O10.')
rep('Equations that carry an El Niño tag: O3, L1, L2, P2, P5, P7, P14, G3, W5. Equations that carry a catastrophe-model '
    'input: O2, O12, O13, O14, F9, F10, F17, H4, H6, H7, BK3, G5, G6, G12, G13, G14, W6, W7.',
    'Equations that carry an El Niño input: O2, O3, L1, L2, P2, P4, P5, P7, P14, SI3, G1, G2, G3, G5, G14, W3, W5. Equations that carry a '
    'catastrophe-model input, directly or through damage, claims and backlogs: O2, O3, O10, O12, O13, O14, P12, P14, '
    'F9, F10, F12, F17, H1, H4, H6, H7, BK3, SI3, SI4, G5, G6, G8, G9, G12, G13, G14, G16, W5, W6, W7, W8, W9, W10.',
    'Lists updated for the new insurance block (SI3, SI4 and the claim and premium terms in F12, H1, G8 and W8) and '
    'the grid outage in O10.')

# ---- Section 6
rep('The base quarter should avoid the 2023–24 El Niño and the rice-price spike; an average of quarters, or a quarter '
    'with the El Niño component removed, is preferable.',
    'The base should avoid the 2023–24 El Niño and the rice-price spike, the rice import suspension of September to '
    'December 2025 and the fall in public construction after the 2025 flood-control investigations; an average of '
    'quarters, or a quarter with these components removed, is preferable.',
    'Two more distortions since the draft: the four-month rice import suspension (EO 102) and the drop in public '
    'construction in 2025\u201326, which pulled GDP growth down to 2.1 percent in 2026Q3.')
rep('and the El Niño and catastrophe inputs.',
    'the social security and insurance block (premium rates, insured shares of damage, reinsured shares) from GSIS '
    'and SSS financial statements, Insurance Commission statistics and the BSP Other Financial Corporations Survey, '
    'and the El Niño and catastrophe inputs.',
    'Data sources for the new SI block.')
rep('Lawin (2016) and Odette (2021)', 'Lawin (2016), Odette (2021) and Kalmaegi and Fung-wong (2025)',
    'Kalmaegi (November 2025) is the first event after which the Cat DDO was drawn, so it tests the waterfall as well. '
    'Footprints of the 2025 events still need to be obtained.')
rep('; a Haiyan-scale shock should add about 2 percentage points to the debt ratio.',
    '. For Haiyan, the simulated relief and reconstruction outlays are compared with actual outlays and with the '
    'Reconstruction Assistance on Yolanda plan; its effect on the debt ratio is judged against a run without the '
    'typhoon, since the actual ratio kept falling with strong growth.',
    'I found no source for the 2 percentage point figure, so it is removed. The debt ratio fell after 2013, so the '
    'Haiyan effect can only be seen as a difference from a no-typhoon run.')
rep('Two baselines: a no-new-hazards path, and a path with average annual losses. Results are reported as differences '
    'from the baseline, and as distributions when the catastrophe model\'s event set is sampled (Monte Carlo over '
    'simulated years).',
    'Baselines and scenarios: a path without new hazards and a path with average annual losses (AAL). Return-period '
    'stress tests and the El Niño paths (central, 1997\u201398-type, worst case) are reported as differences from the '
    'AAL baseline; Monte Carlo runs over simulated years give distributions. Fiscal results are given for the national '
    'government and for the general government.',
    'Matches Section 5: the three uses of the CAT results and the three El Niño paths.')

cell_append('P Prices', 2, '; FAO price of Vietnam 5 percent broken rice and tariff and safeguard decisions (public)',
            'Needed for the tariff rule in P7.')
cell_append('CB Central bank', 2, '; BSP balance sheet with BSP securities, term deposits and reverse repurchases (public)',
            'Needed for the BSP closure on these instruments (CB4).')
cell_append('G Government', 2, '; customs duties on rice; budgeted NIIP and PCIC premiums',
            'Needed for G1 and SI2.')
cell_append('W Rest of world', 2, '; reinsurance premiums and recoveries in the BOP (B06)', 'Needed for W8.')
new_row_after('BK Banks',
              ['SI Social security and insurers', '—', 'GSIS and SSS financial statements; Insurance Commission industry '
               'statistics; PCIC annual reports; BSP Other Financial Corporations Survey; government securities by '
               'holder B09'],
              'Data for the new SI block; all public except the securities by holder.')
cell_append('Disasters', 2, '; seasonal timing of losses from OCD and NDRRMC records; grid outage durations after past '
            'events', 'Needed to place annual CAT results in quarters and for O10.')

# ---- Section 7
rep('Connect the El Niño framework (shock package from a RONI and DMI path) and the catastrophe model through the '
    'shock table, then run the back-casts in 6.2.',
    'Connect the El Niño framework (the three quarterly paths) and the catastrophe models through the shock table: '
    'first the AAL baseline and return-period stress tests, then Monte Carlo runs over simulated years; then run the '
    'back-casts in 6.2.',
    'Order of work matches Section 5.')
para_after('Fill the base-quarter matrices as soon as',
           'Collect the social security and insurance data (6.3) and fill the column of that sector.',
           'New sector needs its own data step.')


# =====================================================================
# Appendices A, B and C, and references
# =====================================================================
def ins_after_run(context, run_text, markup, why):
    """Insert tracked runs right after the first run equal to run_text that follows the run containing context."""
    global x
    hits = [m for m in RUN.finditer(x) if escape(context) in m.group(3)]
    if len(hits) != 1:
        raise SystemExit(f'{len(hits)} runs contain context: {context[:50]}')
    for m in RUN.finditer(x, hits[0].end()):
        if m.group(3) == escape(run_text):
            s, e = comment(why) if why else ('', '')
            rpr = re.sub(r'<w:vertAlign[^>]*/>', '', m.group(1) or '')
            x = x[:m.end()] + s + mk_runs(markup, rpr) + e + x[m.end():]
            return
    raise SystemExit(f'run {run_text!r} not found after {context[:40]}')


A9 = 'Nine sectors now (social security institutions and insurers added), so the government securities market has a ' \
     'ninth holder, B_si, and nine budget constraints.'
# ---- Appendix A
rep('if all eight budget constraints hold', 'if all nine budget constraints hold', A9)
ins_after_run('Fix B. Leave out exactly one equation implied by the others', 'cb', ' + B_{si}', A9)
rep(', together with the sum of the eight sectors\u2019 net lending.', ', together with the sum of the nine sectors\u2019 net '
    'lending.', A9)
ins_after_run('Check. Recompute the left-out equation', 'cb', ' − B_{si}', 'Same reason.')
rep('and the max(0, ·) in corporate tax (F4).', 'the max(0, ·) in corporate tax (F4), the min() in reconstruction (F9), the '
    'max() terms in non-performing loans, credit rationing, the debt rule and the risk premium (BK3, BK4, G11, G15), '
    'the demand surge (P12), the palay floor price (P14), the steps of the rice tariff rule (P7) and the min() of the '
    'financing waterfall layers (G14).',
    'Two more kinks since the draft: the tariff moves in 5-point steps at price triggers (P7), and each waterfall '
    'layer pays up to its capacity (G14).')
ins_after_run('Fix B \u2014 leave out B', 'cb', ' + B_{si}', 'Same reason as Stage 1.')
rep('A regime switch at a kink: O4, O11, O12, BK9 or F4', 'A regime switch at a kink: O4, O11, O12, BK9, F4, F9, P7, P12, P14 or G14',
    'Same as the kinks list in Stage 3.')
rep("B_g - B_h - B_b - B_cb", "B_g - B_h - B_b - B_cb - B_si", 'Same reason.')
rep('nl  = sum of net lending of the eight sectors', 'nl  = sum of net lending of the nine sectors', 'Same reason.')
rep('or risk-transfer flow (KT) rather than a solver fault.', 'risk-transfer flow (KT), insurance claim (CL) or '
    'reinsurance flow (RP, RR) rather than a solver fault.', 'Insurance flows are new disaster-quarter flows.')

# ---- Appendix B (rows inserted first, so anchors are still untouched)
new_row_after('R, A, HP, FXR', ['Z, i_{Z}', 'BSP securities, term deposits and reverse repurchases; their rates', 'BSP',
                                'Liquidity absorbed by the BSP, from its balance sheet', 'Public'],
              'Data for the BSP closure on these instruments (CB4).')
for r in [['B_{si}, M_{si}', 'Government securities and deposits of the sector', 'BTr; BSP',
           'Securities by holder; Other Financial Corporations Survey', 'B09; public'],
          ['RP, RR, ρ^{re}', 'Reinsurance premiums and recoveries; reinsured share', 'Insurance Commission; BSP',
           'Reinsurance ceded abroad; BOP insurance services', 'Public; B06'],
          ['PR, CL, q, s^{ins}', 'Premiums, claims, premium rates, insured shares of damage',
           'Insurance Commission; GSIS (NIIP); PCIC; DBM',
           'Non-life premiums and claims; NIIP and PCIC budget lines and payouts', 'Public'],
          ['IR, SC, SB, N^{ret}', 'Pension reserves, contributions, benefits, retirees', 'GSIS; SSS',
           'Annual and quarterly financial statements', 'Public']]:
    new_row_after('all stocks', r, 'Data for the new SI block (SI1\u2013SI5).')
new_row_after('all stocks', ['Social security institutions and insurers (SI)', '', '', '', ''],
              'New block heading.', template='Banks and central bank (BK, CB)')
new_row_after('p^{M*}, p^{X*}, p^{R*}, s^{R*}',
              ['τ_{R}, τ^{SG}, ι^{ban}, P^{VN}', 'Rice tariff, safeguard duty, import suspension; FAO Vietnam 5 percent '
               'broken price', 'EO 62, EO 105 and its guidelines; Tariff Commission; DA; FAO',
               'Rule (P7) and scenario switches', 'Public'],
              'Data for the tariff rule and import policy (P7, W5).')
new_row_after('N_{j}, UR, pop', ['w^{min}', 'Regional minimum wages', 'National Wages and Productivity Commission',
                                 'Employment-weighted average of wage orders', 'Public'],
              'Data for the minimum wage term in P1.')
new_row_after('DMG_{jk}', ['AAL, AEP, OEP, PML', 'Loss statistics by asset class and owner; seasonal timing of losses',
                           'Catastrophe models; OCD and NDRRMC records', 'Computed from the simulated years; quarterly '
                           'shares from past event dates', 'Delivered; public'],
              'The loss statistics used in Section 5.')
cell_replace('Ȳ^{E}, θ^{E}', 1, 'Available generation capacity; outage path after typhoons and floods',
             'Matches O10: outages come from observed durations.')
cell_replace('Ȳ^{E}, θ^{E}', 2, 'DOE; NGCP; outage records of distribution utilities', 'Same reason.')
cell_replace('a_{jk}, R_{j}', 2, 'Oasis event footprints and exposure; UNDRR recovery estimates; restoration records; '
             'PDNAs', 'Oasis has no downtime module (O12, O14).')
cell_replace('H_{k}, ν_{k}', 1, 'Heat loss of work capacity for agriculture, electricity and the other sectors; '
             'employment weights', 'Matches L1.')
cell_replace('H_{k}, ν_{k}', 2, 'El Niño framework (WBGT in the sun and shade, Hothaps function); PSA Labor Force Survey',
             'Matches L1.')
cell_append('TP, T_{d}', 1, '; rice tariff', 'Needed for G1.')
cell_replace('DMG_{jk}', 2, 'Catastrophe models: Oasis flood and KatRisk typhoon wind (exposure: BTr registry, DPWH, '
             'DepEd, DOH, utilities, DTI, PSA census)',
             'The hazard now comes from the Oasis flood model and the KatRisk typhoon model, not from the hazard sets '
             'named in the draft.')
cell_append('RONI, DMI', 2, '; C3S seasonal forecasts', 'The monthly El Niño update uses C3S forecasts.')

# ---- Appendix C (rows inserted first)
for r in [['F_{cb}, d_{cb}, d^{GG}', 'BSP dividends and dividend share (earmarked under RA 11954, not in the deficit); '
           'general government debt ratio'],
          ['w^{min}, p^{floor}, ν_{elec}', 'regional minimum wage; floor price for government palay purchases; '
           'employment share of electricity in industry'],
          ['τ_{R}, τ^{MFN}, τ^{SG}, P^{VN}, ι^{ban}', 'rice tariff, its EO 105 rate and the safeguard duty; FAO price '
           'of Vietnam 5 percent broken rice; share of the quarter under an import suspension'],
          ['PR, CL, RP, RR, q, s^{ins}, ρ^{re}', 'insurance premiums and claims; reinsurance premiums and recoveries; premium '
           'rate, insured share of damage, reinsured share'],
          ['IR, SC, SB, N^{ret}, b^{ret}', 'pension reserves, social contributions, benefits, retirees, real benefit per retiree'],
          ['Z, i_{Z}', 'BSP securities, term deposits and reverse repurchases (liquidity absorbed by the BSP); their rate']]:
    new_row_after('V_{h}, NW', r, 'New symbols introduced in this revision.')
cell_replace('s^{E}, s^{R*}, s^{P,R}, s^{P,O}, s^{H}', 1, 'El Niño shocks: marginal generation price, world rice price; '
             'residual rice and other-food price shocks', 'Same reason.')
cell_replace('s^{E}, s^{R*}, s^{P,R}, s^{P,O}, s^{H}', 0, 's^{E}, s^{R*}, s^{P,R}, s^{P,O}',
             'Hydropower removed (see O10 and W4).')
cell_replace('H_{k}, h_{j}', 1, 'heat loss of work capacity for agriculture, electricity and the other sectors; its '
             'aggregate for sector j', 'Matches L1.')
cell_replace('dt_{j}, ρ^{θ}_{j}', 1, 'new downtime derived from the catastrophe model results; quarterly recovery speed '
             'of availability', 'Matches O12 and O14.')
cell_replace('B_{g}, B_{h}, B_{b}, B_{cb}, G_{d}', 1, 'government securities issued and held by households, banks, the '
             'BSP and social security institutions and insurers; government deposits', 'Same reason.')

cell_replace('B_{g}, B_{h}, B_{b}, B_{cb}, G_{d}', 0, 'B_{g}, B_{h}, B_{b}, B_{cb}, B_{si}, G_{d}', A9)
# ---- References
R2 = 'Source for a change in Sections 3 to 6.'
para_after('Godley, W., and Lavoie, M. (2007).',
           'Government Service Insurance System (2026). Annual Report 2025. Pasay City: GSIS.', R2)
para_after('Hersbach, H., et al. (2020).',
           'Insurance Commission (2026). Insurance industry statistics, 2025 and first quarter 2026. Manila: Insurance '
           'Commission.', R2)
para_after('International Organization for Standardization (2017).',
           'Kjellstrom, T., Holmér, I., and Lemke, B. (2009). \u201cWorkplace Heat Stress, Health and Productivity: An '
           'Increasing Challenge for Low and Middle-Income Countries during Climate Change.\u201d Global Health Action, '
           '2(1), 2047.', 'Source of the Hothaps work-capacity function used in L1.')
para_after('Seneviratne, S. I., et al. (2021).',
           'Tariff Commission (2026). Final report on the formal investigation of the general safeguard measure on '
           'rice imports (recommendation of a 20 percent duty for three years). Manila: Tariff Commission.', R2)
para_after('United Nations Economic Commission for Latin America and the Caribbean',
           'United States Department of Agriculture, Foreign Agricultural Service (2026). Philippines Implements '
           'Quarterly Rice Import Tariff Adjustment Based on International Price Triggers in 2026. GAIN Report '
           'RP2026-0004, 3 February 2026.', 'Source for the tariff rule in P7.')
rep('Draft, November 2026.', 'December 2026.',
    'The El Niño methodology has been revised since November (corrected forecast, December 2026).')
para_after('Republic Act No. 7653 (1993).',
           'Republic Act No. 8800 (2000). Safeguard Measures Act. Republic of the Philippines.', R2)
para_after('Republic Act No. 11203 (2019).',
           'Executive Order No. 105 (2025). Rice tariff adjustment mechanism, signed 7 November 2025, with the '
           'implementing guidelines of the Inter-Agency Group on Rice Tariff Adjustment (December 2025).', R2)
para_after('Republic Act No. 11203 (2019).',
           'Executive Order No. 102 (2025). Extension of the suspension of rice imports to 31 December 2025.', R2)
para_after('Republic Act No. 11203 (2019).',
           'Executive Order No. 100 (2025). Floor price for government purchases of palay, 25 October 2025.', R2)
para_after('Republic Act No. 11203 (2019).',
           'Executive Order No. 62 (2024). Modification of the most-favoured-nation tariff on rice to 15 percent, '
           'June 2024.', R2)
para_after('Republic Act No. 11203 (2019).',
           'Republic Act No. 11954 (2023). Maharlika Investment Fund Act of 2023. Republic of the Philippines.', R2)


# =====================================================================
# Demand surge (P12), limits note in 6.2
# =====================================================================
DS = ('Agreed 29 December 2026: construction stays inside industry to keep the model small until it has been tested, '
      'but the main construction channel of a large disaster, the rise in building costs when reconstruction demand '
      'exceeds capacity (demand surge), is added here. The backlog enters with a one-quarter lag so it adds no new '
      'simultaneity for the solver.')
cell_replace('P12', 1, 'p^{K} = p_{i}^{ki} · p_{s}^{ks} · (p^{M})^{kM} · [1 + φ^{DS} · max(0, ρ^{rec} · DB^{tot}_{−1} / REC̄^{tot} '
             '− 1)]', DS)
cell_append('P12', 2, ' The last term is the post-disaster demand surge: when the reconstruction backlog of firms and '
            'government and the housing backlog, DB^{tot} = Σ_{j} DB_{j} + DB_{g} + DB_{h}, would call for more reconstruction in a quarter than the '
            'capacity REC̄^{tot} = Σ_{j} REC̄_{j} + REC̄_{g} + REC̄_{h} (F9, G12, H6), building costs rise. φ^{DS} is calibrated on the PSA construction materials price indices after '
            'Haiyan and Odette. Construction is not a separate sector; if the back-casts explain reconstruction speed '
            'or building costs poorly, it is split out in a second phase.  [CAT]', 'Explains the new term.')
para_after('Reconstruction Assistance on Yolanda plan',
           'Limits to keep in mind in the back-casts: storm surge is not in the catastrophe models, so damage is '
           'understated for events such as Haiyan, where much of the loss came from the surge; the back-cast then '
           'compares the wind and flood part only, or adds surge damage from the post-disaster needs assessment as an '
           'outside input. Construction is part of industry, so its output is not reported separately.',
           'Storm surge cannot be added now (agreed 29 December 2026), so its effect on the Haiyan back-cast is '
           'stated in advance.')
new_row_after('V_{h}, NW', ['DB^{tot}, DB_{h}, REC̄^{tot}, REC̄_{g}, REC̄_{h}, φ^{DS}', 'total reconstruction backlog and the housing backlog; total, government and housing '
                            'reconstruction capacity per quarter; demand-surge coefficient'],
              'New symbols in P12.')
new_row_after('p^{K}, p^{G}', ['φ^{DS}', 'Demand surge in building costs after disasters', 'PSA construction materials '
                               'wholesale and retail price indices', 'Price rise after Haiyan and Odette relative to '
                               'the backlog', 'Public'], 'Data for the demand-surge term in P12.')


# =====================================================================
# Forward-looking expectations (P11, CB1, 6.1, App. A) and GOCC contingent liabilities (G16)
# =====================================================================
EXP = ('Agreed 29 December 2026: inflation expectations must be forward-looking. Price and wage setters, and the BSP, '
       'act on expected future inflation; the BSP sets policy on its inflation forecast. The purely backward-looking '
       'form understated how fast policy and expectations respond to an announced El Niño. The hybrid form keeps the '
       'backward version as a special case (χ^F = 0), which is useful while the model is first tested.')
cell_replace('P11', 1, 'π^{e}_{t} = χ^{T} · π^{T} + χ^{F} · π_{t+4|t} + (1 − χ^{T} − χ^{F}) · π_{t−1}', EXP)
cell_replace('P11', 2, 'Expected inflation: a mix of the inflation target π^{T}, the model\u2019s own forecast of inflation '
             'four quarters ahead π_{t+4|t} (forward-looking and consistent with the model) and past inflation. '
             'χ^{F} = 0 gives the backward-looking version. Expectations use only what is known in quarter t: the El '
             'Niño path as forecast at t, and a disaster only from the quarter it occurs, so a typhoon in a stress year '
             'is a surprise. The weights are estimated on the BSP surveys of inflation expectations of external '
             'forecasters, businesses and consumers.', 'Follows the equation.')
cell_append('CB1', 2, ' With forward-looking expectations the rule can respond to the forecast π_{t+4|t} in place of '
            'current inflation, as the BSP sets policy on its inflation forecast.',
            'Matches BSP practice of forecast-based policy; optional switch.')
para_after('Appendix A gives the procedure when a check fails.',
           'With forward-looking expectations (χ^{F} > 0) each quarter needs the model\u2019s own forecast of inflation '
           'four quarters ahead, so the whole scenario path is solved together by the Fair\u2013Taylor method: start '
           'from an expected path (the backward-looking solution), solve quarter by quarter, replace expected '
           'inflation with the inflation the solution produces, and repeat until the two agree. Because a disaster is '
           'a surprise, the path is solved again from each event quarter, with the event now known.',
           'How the solution changes with forward-looking expectations. Fair and Taylor (1983) is the standard method '
           'for nonlinear models with model-consistent expectations.')
para_after('Fix F \u2014 iteration.',
           'Fix G \u2014 expectations loop. With forward-looking expectations, if the outer loop on expected inflation '
           'does not settle, update the expected path only partly in each round (for example halfway between the old '
           'path and the new solution).', 'New failure mode of the expectations loop (6.1).')

GOCC = ('Agreed 29 December 2026: disaster damage to the assets of government-owned and -controlled corporations '
        '(GOCCs) ends up in the budget through subsidies and equity infusions, and the DBCC Fiscal Risks Statement '
        'covers GOCCs as a fiscal risk. Without this term the model understates the fiscal cost of disasters. GOCCs '
        'stay inside the producing sectors (as public corporations in the national accounts), so no new sector is '
        'needed. NFA rice support during El Niño is already in the fiscal reflex (G3), so it is not added again.')
NTA_ = ('Agreed 29 December 2026: local government revenue in the Philippines depends mostly on the National Tax '
        'Allotment, set by law from national taxes collected three years earlier (Local Government Code, Section 284, '
        'and the Mandanas-Garcia ruling, applied from 2022). The local disaster funds are a share of that revenue '
        '(RA 10121), so a disaster that cuts tax revenue shrinks the first layers of the waterfall three years later, '
        'not at once. The effective share is about 35 percent in 2026 according to the DOF, against the 40 percent in '
        'the ruling, so it is a parameter.')
new_row_after('G15', ['G17', 'NTA_{t} = (s^{NTA} / 4) · T^{nat}_{Y−3} ;   CAP^{LDRRMF}_{t} = 0.05 · (NTA_{t} + OR^{LGU}_{t}) ;   '
                      'CAP_{1} = 0.30 · CAP^{LDRRMF}_{t} ;   CAP_{2} = 0.70 · CAP^{LDRRMF}_{t}',
                      'National Tax Allotment to local governments: a share s^{NTA} of the national taxes T^{nat} '
                      '(TP + T_{d}, the collections of the Bureau of Internal Revenue and the Bureau of Customs) of the third fiscal '
                      'year before the current year Y, paid in equal quarterly parts. The local disaster fund is at '
                      'least 5 percent of local revenue (the allotment plus own revenue OR^{LGU}). Its 30 percent quick '
                      'response part is the first waterfall layer and the remaining 70 percent the second (G14), so the '
                      'fund is not counted twice. On the national government basis the allotment is an expenditure; in the consolidated '
                      'general government it nets out.'], NTA_)
new_row_after('G15', ['G16', 'KG^{GOCC}_{j} = σ^{GOCC} · DMG^{GOCC}_{j} ;   KG^{GOCC} = Σ_{j} KG^{GOCC}_{j} ;   '
                      'DMG^{GOCC} = DMG^{GOCC,exp} + ψ^{GOCC} · DMG_{g}',
                      'Budget support to GOCCs for disaster damage: a share σ^{GOCC} of the damage to their assets '
                      '(irrigation systems of the National Irrigation Administration (NIA), water districts, small power '
                      'utilities of the National Power Corporation (NPC), warehouses of the National Food Authority (NFA), and '
                      'electric cooperatives financed through the National Electrification Administration) is paid '
                      'from the budget as a subsidy or equity infusion to the sector that holds the asset, KG^{GOCC}_{j}, '
                      'by the industry code of each GOCC (NIA in agriculture as support activities such as irrigation, '
                      'NPC and water districts in industry, NFA in services). DMG^{GOCC,exp} is the damage to GOCC '
                      'assets that are in the catastrophe model exposure; for those that are not, damage is a ratio '
                      'ψ^{GOCC} to public '
                      'damage from past post-disaster needs assessments (PDNAs) and damage bulletins; NPC and electric '
                      'cooperative assets enter only this way, since power assets are not in the exposure data. '
                      'DMG^{GOCC}_{j} = ω^{GOCC}_{j} · DMG^{GOCC} is added to the damage DMG_{j} of the holding sector '
                      '(F17), so the support matches a loss of capital; GOCC assets that are in the exposure data are '
                      'taken out of DMG_{g} so they are not counted twice. All support is treated as a capital '
                      'transfer.  [CAT]'], GOCC)
ins_after_run('DIS = REL + p', 'ENSO', ' + KG^{GOCC}', 'GOCC support is a disaster outlay, so it is financed through '
              'the waterfall like the rest.')
cell_append('G14', 2, ' KG^{GOCC} (G16) is part of disaster outlays.', 'Follows the equation.')
new_row_after('Emergency response cost', ['Damage to GOCC assets', 'CAT model where GOCC assets are in the exposure; '
                                          'otherwise a ratio to public damage from PDNAs', 'G16 → G8, G14, F12; F17 → F9, F10, BK3'],
              'New channel for GOCC contingent liabilities.')
cell_append('G Government', 2, '; budget support to GOCCs and damage to their assets', 'Needed for G16.')
new_row_after('CAP_{ℓ}, U_{ℓ}', ['KG^{GOCC}, σ^{GOCC}, ψ^{GOCC}', 'Budget support to GOCCs after disasters; damage to '
                                 'their assets', 'DBM (budgetary support to GOCCs); DOF; Governance Commission for '
                                 'GOCCs; COA audit reports; NIA and DA damage bulletins; GOCC asset lists with locations (NIA, LWUA, NFA, NPC, NEA)',
                                 'Subsidies and equity infusions after past events, against damage', 'New request'],
              'Data for G16.')
new_row_after('p^{C}, π, π^{core}', ['π^{e}, χ^{T}, χ^{F}', 'Inflation expectations', 'BSP surveys of external '
                                     'forecasters, businesses and consumers', 'Estimated weights on the target, the '
                                     'forecast and past inflation', 'Public'], 'Data for the new P11.')
for r in [['KG^{GOCC}, DMG^{GOCC}, σ^{GOCC}, ψ^{GOCC}', 'budget support to GOCCs for disaster damage; damage to GOCC '
           'assets; share paid by the budget; ratio of GOCC to public damage'],
          ['π_{t+4|t}, χ^{T}, χ^{F}', 'model forecast of inflation four quarters ahead; weights on the target and on '
           'the forecast in expected inflation']]:
    new_row_after('V_{h}, NW', r, 'New symbols (P11, G16).')
para_after('Di Napoli, C., Barnard, C.',
           'Fair, R. C., and Taylor, J. B. (1983). \u201cSolution and Maximum Likelihood Estimation of Dynamic Nonlinear '
           'Rational Expectations Models.\u201d Econometrica, 51(4), 1169\u20131185.', 'Source for the solution method in 6.1.')


# =====================================================================
# Detailed explanations: GOCC damage (Section 5) and expected inflation (6.1)
# =====================================================================
GX = 'Explains in plain steps how GOCC damage is estimated when GOCC assets are not in the exposure data (requested 29 December 2026).'
g = [
 'How damage to GOCC assets is estimated. Government-owned and -controlled corporations (GOCCs) own assets that '
 'disasters damage: irrigation systems of the National Irrigation Administration (NIA), water systems of water '
 'districts under the Local Water Utilities Administration (LWUA), warehouses of the National Food Authority (NFA), '
 'small power plants of the National Power Corporation (NPC), and electric cooperative lines financed through the '
 'National Electrification Administration (NEA). If these assets are in the exposure data of the catastrophe models, '
 'their damage DMG^{GOCC} is computed directly, event by event, like any other asset. If they are not, it is '
 'estimated in two steps.',
 'Step 1, the ratio. For each past event with a post-disaster needs assessment (PDNA) or a damage bulletin, the '
 'damage to GOCC assets is divided by the damage to government assets reported for the same event. ψ^{GOCC} is the '
 'average of these ratios over events, weighted by the size of each event. For example, an event that caused ₱50 '
 'billion of damage to government assets and ₱5 billion to GOCC assets has a ratio of 0.10.',
 'Step 2, the application. For each event or simulated year, DMG^{GOCC} = ψ^{GOCC} · DMG_{g}, where DMG_{g} is the '
 'damage to government assets from the catastrophe models. With ψ^{GOCC} = 0.10, a 1-in-100-year year with ₱80 '
 'billion of damage to government assets gives ₱8 billion of GOCC damage. The budget pays the share σ^{GOCC} of it '
 '(G16), estimated from the subsidies and equity infusions GOCCs received after past events relative to their damage. '
 'With σ^{GOCC} = 0.6, budget support is ₱4.8 billion; it enters disaster outlays (G14) and the deficit (G8). These '
 'numbers are illustrations, not estimates.',
 'Limits. The ratio is an average across events. It understates GOCC damage when an event hits areas with many '
 'irrigation or water systems, and overstates it when an event hits mostly urban areas. Separate ratios for floods '
 'and typhoons, and by region where the records allow, reduce this error. The ratio is a stop-gap: once the GOCCs\u2019 '
 'asset lists with their locations are added to the exposure data, the catastrophe models compute their damage '
 'directly and ψ^{GOCC} is no longer used.',
]
anchor = 'only through grid outages set from observed outage durations after past events.'
for k, t in enumerate(g):
    para_after(anchor, t, GX if k == 0 else '')
    anchor = t.split('^{')[0].split('_{')[0][:50]
EX = 'Explains in plain steps how expected inflation is computed (requested 29 December 2026).'
e = [
 'How expected inflation is computed. Expected inflation π^{e}_{t} (P11) is a weighted average of three things: the '
 'BSP inflation target π^{T} (3 percent), with weight χ^{T}; the model\u2019s own forecast of inflation four quarters '
 'ahead, π_{t+4|t}, with weight χ^{F}; and inflation in the previous quarter, π_{t−1}, with the remaining weight. '
 'For example, with χ^{T} = 0.3 and χ^{F} = 0.4, a target of 3 percent, a forecast of 6 percent and past inflation '
 'of 4 percent, expected inflation is 0.3 × 3 + 0.4 × 6 + 0.3 × 4 = 4.5 percent.',
 'The forecast π_{t+4|t} is not taken from outside: it is the inflation the model itself produces four quarters '
 'later, given what is known in quarter t. It is found by iteration over the whole scenario path:',
 '1. Solve the scenario once with backward-looking expectations (χ^{F} = 0). This gives a first inflation path.',
 '2. For each quarter t, set the forecast π_{t+4|t} equal to the inflation of that path in quarter t + 4.',
 '3. Solve the scenario again with these forecasts in P11. This gives a new inflation path.',
 '4. Compare the new path with the previous one. If they differ by more than a small tolerance (for example 0.01 '
 'percentage points in any quarter), return to step 2 with the new path. Otherwise stop: expected and actual '
 'inflation agree.',
 'What is known in quarter t decides what enters the forecast. The El Niño path is known as forecast in quarter t '
 '(C3S forecasts, PAGASA advisories), so an announced El Niño raises expected inflation before prices rise. A typhoon '
 'or flood is not known before it happens: in a stress run the path up to the event quarter is solved without the '
 'event, and the path from the event quarter onward is solved again with the event, its damage and the '
 'reconstruction known. For the last four quarters of a scenario, whose forecast falls beyond its end, the forecast '
 'is set to the target.',
 'The weights χ^{T} and χ^{F} are estimated by regressing the inflation expectations reported in the BSP surveys '
 '(external forecasters, businesses and consumers) on the target, the inflation observed four quarters later and '
 'past inflation. With χ^{F} = 0 the model returns to the backward-looking form, which is solved quarter by quarter '
 'without this iteration.',
]
anchor = 'with the event now known.'
for k, t in enumerate(e):
    para_after(anchor, t, EX if k == 0 else '')
    anchor = t.split('^{')[0].split('_{')[0][:50]


# =====================================================================
# Consistency fixes (1.2, CB4, Figure 1), validation section 6.4, TOC refresh
# =====================================================================
rep('The CAT model does not cover power assets, so the ceiling moves only when a scenario sets a grid outage.',
    'The CAT model does not cover power assets, so the ceiling moves through grid outages set from observed outage '
    'durations after past typhoons and floods.', 'Matches the revised O10.')
rep('Capital is valued at an investment-goods price (P12).',
    'Capital is valued at an investment-goods price, which rises when the reconstruction backlog exceeds capacity '
    '(demand surge, P12).', 'Matches the revised P12.')
F12_ = 'Features added in this revision, so the list matches the equations.'
for t in ['Disaster damage to the assets of government-owned and -controlled corporations (GOCCs) reaches the budget '
          'through subsidies and equity infusions (G16).',
          'Inflation expectations look forward: they mix the BSP target, the model\u2019s own forecast and past '
          'inflation, so an announced El Niño raises expected inflation before prices rise (P11).',
          'Rice import policy follows the rules in force: the price-indexed tariff of Executive Order 105, with a '
          'safeguard duty and import suspensions as scenario switches (P7, W5).']:
    para_after('which rises when the reconstruction backlog exceeds capacity', t, F12_)
cell_append('CB4', 2, ' The rate on Z is the policy rate less a small spread sp^{Z}.', 'Follows the equation.')
rep('Disaster outlays (relief, public reconstruction and the El Niño response) are poured through the layers in their '
    'legal order.',
    'Disaster outlays (relief, public reconstruction, the El Niño response and support to government-owned and -controlled corporations (GOCCs)) are poured through '
    'the layers in their legal order, after the payouts triggered by the event itself (insurance and risk transfer) '
    'are netted.', 'Matches G14 and G16.')
rep('Financing waterfall for disaster outlays (G14).', 'Financing waterfall for disaster outlays (G14), redrawn '
    'December 2026.', 'Figure redrawn: insurance and risk-transfer payouts are netted first (G14), GOCC support '
    'is part of disaster outlays (G16), and ADB contingent financing is shown with the Cat DDO.')
import shutil as _sh
_sh.copy('fig/waterfall_new.png', UN + '/word/media/image_waterfall.png')

V = ('New section, agreed 29 December 2026: the checks were spread over Sections 6.2 and 7 and Appendix A, with no pass '
     'criteria. The criteria are proposals to be agreed with the users.')
insert_block_after_table(
    '6.3 Data for each block', '6.4 Validation',
    'Validation checks that the model is built correctly (accounting), behaves sensibly (no-shock and single-shock '
    'runs), fits the data (out-of-sample tests and back-casts) and is robust and credible (sensitivity, comparison with '
    'other estimates, review by the users). The pass criteria are proposals to be agreed with the users.',
    [['Test', 'What is checked', 'Pass criterion'],
     ['1. Accounting', 'Every row and column of the balance sheet and transactions-flow matrix sums to zero, and the '
      'hidden equation holds (Appendix A), in every quarter of every scenario', 'Residual below 10^{−9} of nominal GDP'],
     ['2. No-shock run', 'With no shocks the model stays on its baseline for 40 quarters, and stock-flow ratios '
      '(debt, wealth and loans to GDP) settle', 'Deviation below 0.1 percent of GDP; no explosive path'],
     ['3. Single shocks', 'Responses to standard shocks: policy rate up 100 basis points, government purchases up 1 '
      'percent of GDP, peso depreciation of 10 percent, world rice price up 20 percent',
      'Signs as expected; sizes within the range of BSP and published estimates for the Philippines'],
     ['4. Out-of-sample fit', 'Estimated equations are estimated again without the last 8 quarters and used to '
      'forecast them', 'Errors not larger than a simple benchmark (last value or an autoregressive model)'],
     ['5. Back-casts', 'Ondoy and Pepeng, Haiyan, Lawin, Odette, Kalmaegi and Fung-wong, and the 2014–16 and 2023–24 El Niño episodes (6.2)',
      'Right direction for GDP, sector output, inflation, rice price, imports, relief spending and the deficit; peak '
      'within ±50 percent of the observed and timing within one quarter'],
     ['6. Sensitivity', 'Key parameters changed one at a time (±50 percent) and together by Monte Carlo: χ^{F}, '
      'φ^{DS}, ψ^{GOCC}, σ^{GOCC}, m_{2}, the mark-up response and the waterfall capacities',
      'The parameters that move fiscal results most are reported, and results are shown as ranges'],
     ['7. Comparison with other estimates', 'Damage and fiscal costs against IMF (Armas et al., 2026), Hallegatte et '
      'al. (2022), ADB and World Bank estimates; El Niño effects against the El Niño framework',
      'Differences explained'],
     ['8. Review and records', 'Equations, data and results reviewed by technical staff of DOF, DBM, BTr, OCD, BSP and '
      'PAGASA; each run saved with its code version, data vintage and shock inputs',
      'Agreement of the users before results are published']],
    V)

# (no updateFields: Word asks to update fields on opening, which some installations do not handle)


# =====================================================================
# RCEF earmark (G1), seasonality (6.2), NTA symbols and data
# =====================================================================
cell_append('G1', 2, ' Under Republic Act 12078 all rice tariff collections go to the Rice Competitiveness Enhancement '
            'Fund (RCEF), ₱30 billion a year until 2031, and a shortfall is made up from the budget, so lower rice '
            'imports widen the deficit.',
            'Agreed 29 December 2026: the rice tariff revenue is earmarked by law (RA 12078, December 2024), so a fall '
            'in imports, for example during a suspension, raises the budget cost of the fund.')
para_after('these components removed, is preferable.',
           'Seasonality: the model runs on quarterly data that are not seasonally adjusted, because its shocks have '
           'their own seasons. The largest rice harvest comes in the fourth quarter, and most typhoon and flood losses '
           'fall in the third and fourth quarters (the crop-calendar weights in O3 and the seasonal shares of '
           'catastrophe losses in Section 5). Seasonally adjusted series from the PSA would remove part of these '
           'effects before the model applies them, so they are not used as inputs. Results are reported as '
           'differences from the baseline, which has the same seasonal pattern, so the pattern itself drops out of '
           'the reported effects.',
           'Agreed 29 December 2026: states which data the model uses, so seasonal effects are not removed twice.')
new_row_after('V_{h}, NW', ['NTA, s^{NTA}, T^{nat}, OR^{LGU}', 'National Tax Allotment to local governments; its share '
                            'of national taxes; national taxes; local own revenue'], 'New symbols in G17.')
new_row_after('CAP_{ℓ}, U_{ℓ}', ['NTA, s^{NTA}, OR^{LGU}', 'National Tax Allotment; local own revenue',
                                 'DBM; Bureau of Local Government Finance (BLGF); DOF', 'Annual allotment and the tax '
                                 'base it was computed on', 'Public; B44'], 'Data for G17.')
para_after('Republic Act No. 11203 (2019).',
           'Republic Act No. 12078 (2024). An Act Amending Republic Act No. 8178 (Agricultural Tariffication Act), as '
           'Amended by Republic Act No. 11203. Republic of the Philippines.', 'Source for the RCEF earmark in G1.')
para_after('Republic Act No. 7653 (1993).',
           'Republic Act No. 7160 (1991). Local Government Code of 1991, Section 284; and Supreme Court of the '
           'Philippines, Mandanas v. Ochoa, G.R. No. 199802, 3 July 2018 (final 10 April 2019).',
           'Source for the National Tax Allotment in G17.')


# =====================================================================
# Final consistency: 1.2 (NTA, RCEF), Section 7 data step, Appendix D text
# =====================================================================
for t in ['Rice tariff collections are earmarked for the Rice Competitiveness Enhancement Fund (RCEF), with any shortfall '
          'paid from the budget (G1).',
          'Local disaster funds are a share of local revenue, which follows national taxes with a three-year lag '
          'through the National Tax Allotment, so a disaster that cuts tax revenue shrinks the first waterfall layers '
          'three years later (G17).']:
    para_after('which rises when the reconstruction backlog exceeds capacity', t,
               'Features added later in this revision (G1, G17), so the list matches the equations.')
para_after('Collect the social security and insurance data (6.3)',
           'Collect the other data added in this revision: damage to GOCC assets, budget support to GOCCs and GOCC '
           'asset lists with locations; the National Tax Allotment and local own revenue; the BSP surveys of inflation '
           'expectations; rice tariff collections and RCEF releases; and grid outage durations after past typhoons and '
           'floods.', 'Data steps for G16, G17, P11, G1 and O10.')
rep('the two typhoon back-casts of Section 6.2.',
    'two of the typhoon back-casts of Section 6.2 (the others are Ondoy and Pepeng, 2009, Lawin, 2016, and '
    'Kalmaegi and Fung-wong, 2025).', 'Matches the back-cast list in 6.2; the charts are not redrawn.')
rep('the 2023--24 El Niño and the rice-price spike that coincided with it are excluded,'.replace('--', '–'),
    'the 2023–24 El Niño and the rice-price spike that coincided with it, the rice import suspension of September to '
    'December 2025 and the fall in public construction after the 2025 flood-control investigations are excluded,',
    'Matches the base-quarter rule in 6.2.')


# =====================================================================
# Fixes from the independent consistency read (29 December 2026)
# =====================================================================
IR_ = 'Found in the independent consistency read (29 December 2026).'
# A1: BSP dividend in the financing identity
cell_append('G10', 1, ' − F_{cb}',
            'Accounting fix: the transactions-flow matrix shows BSP dividends F_cb received by the government, but G8 '
            'leaves them out of the deficit. Without this term the government column does not close. In the base case '
            'd_cb = 0 (CB3), so the term is zero; it matters only in scenarios that set dividends.')
cell_append('CB3', 2, ' In the base case d_{cb} = 0: the earmarked dividends are not modelled as financing the budget, '
            'and the Maharlika Investment Corporation is outside the model.', IR_)
# A2: rice tariff in taxes on products
cell_append('F2', 1, ' ;   TP_{s} also includes the rice tariff τ_{R} · xr · p^{R*} · M^{R}',
            'Accounting fix: G1 and the RCEF earmark rely on rice tariff revenue, so it must be generated in the '
            'taxes on products of services (trade), which import the rice.')
# A3: waterfall netting
cell_append('G14', 1, ' ;   DIS^{net} = max(0, DIS − CL_{g} − U^{RT})',
            'The insurance and risk-transfer payouts are netted before the layers (as the text says), so the layer '
            'formula must use the net amount, and risk transfer is no longer a layer.')
rep('contingent credit, risk-transfer payouts and, last, new borrowing', 'contingent credit and, last, new borrowing',
    'Risk-transfer payouts are netted first (DIS net), so they are not a layer.')
rep('; risk-transfer payouts enter KT;', '; risk-transfer payouts, netted before the layers, enter KT;', 'Same reason.')
cell_append('G9', 1, ' + max(0, CL_{g} + U^{RT} − DIS)', 'DEF already subtracts CL_g and KT, so the base for ordinary '
            'foreign borrowing must use disaster outlays net of them; payouts larger than the outlays of the quarter are added to government deposits, since reconstruction spending comes in later quarters.')
# B8, B9, B10
rep('spending that cannot be financed stays in the backlog (F9).',
    'reconstruction beyond capacity stays in the backlog (F9).', 'F9 limits reconstruction by capacity, not by financing.')
cell_append('O5', 2, ' Rice is excluded from im^{U}_{a}: rice shortfalls are met through rice imports (W5), so they are '
            'not counted twice.', IR_)
cell_append('P14', 2, ' p̄^{R*} is the FAO price of Vietnam 5 percent broken rice, the benchmark of the tariff rule '
            '(P^{VN} = p^{R*} in P7), since most Philippine rice imports come from Viet Nam; the El Niño world rice '
            'price shock s^{R*} is applied to it as a percentage change.',
            'One benchmark for the world rice price throughout (import cost, tariff rule, tariff revenue).')
# B16, B17, B18, B20
rep('and the 2015–16 and 2023–24 El Niño episodes, and compare', 'and the 2014–16 and 2023–24 El Niño episodes, and '
    'compare', 'Same dates as the episode bands in Appendix D (October 2014 to May 2016).')
rep('Strong El Niño episodes, shaded:', 'El Niño episodes, shaded:', 'ONI at or above +0.5 marks an El Niño, not a '
    'strong one; the three episodes are the strong ones of the El Niño paper, as the text says.')
rep('a policy rate near 0.045', 'a policy rate near 0.06', 'The policy rate was 5.75 percent at the end of 2026.')
rep('Greek letters and barred symbols are par', 'Greek letters and barred symbols are, unless an equation defines them, par',
    'Some Greek letters are variables (θ, λ, μ, π).')
rep('Indian Ocean Dipole index; forecast paths', 'Indian Ocean Dipole Mode Index; forecast paths', 'DMI is the Dipole '
    'Mode Index.')
rep('Indian Ocean Dipole index; their monthly paths', 'Indian Ocean Dipole Mode Index; their monthly paths', 'Same.')


# =====================================================================
# Closing pass (29 December 2026): notation clashes, acronyms, demand split, undefined symbols, repository paths
# =====================================================================
def _in_ins(pos):
    a = x.rfind('<w:ins ', 0, pos)
    return a >= 0 and x.find('</w:ins>', a) > pos


def rep_first(old, new, why):
    """Like rep, but acts on the first run (document order) that contains old."""
    global x
    eo = escape(old)
    for m in RUN.finditer(x):
        if eo in m.group(3) and not (m.group(1) and 'vertAlign' in m.group(1)):
            break
    else:
        raise SystemExit(f'not found: {old[:50]}')
    rpr = m.group(1) or ''
    lrpb = m.group(2) or ''
    t = m.group(3)
    a, b = t.split(eo, 1)
    if _in_ins(m.start()):
        x = x[:m.start()] + f'<w:r>{rpr}{lrpb}<w:t xml:space="preserve">{a}{escape(new)}{b}</w:t></w:r>' + x[m.end():]
        return
    def plain(s_, pb=''):
        return f'<w:r>{rpr}{pb}<w:t xml:space="preserve">{s_}</w:t></w:r>' if s_ else ''
    s_, e_ = comment(why) if why else ('', '')
    body_ = mk_runs(new, rpr) if ('_{' in new or '^{' in new) else (ins(new, rpr) if new else '')
    x = x[:m.start()] + plain(a, lrpb) + s_ + dele(old, rpr) + body_ + e_ + plain(b) + x[m.end():]


ACR = 'Acronym written out at first use.'
for old, new in [
        ('by the PSIC code', 'by the Philippine Standard Industrial Classification (PSIC) code'),
        ('EO 62, EO 105', 'Executive Order (EO) 62, EO 105'),
        ('under RA 11954', 'under Republic Act (RA) 11954'),
        ('DA damage records', 'Department of Agriculture (DA) damage records'),
        ('Dec 2025 LFS shares', 'Dec 2025 Labor Force Survey (LFS) shares'),
        ('GFCF and capital by industry', 'Gross fixed capital formation (GFCF) and capital by industry'),
        ('WESM spot prices', 'Wholesale Electricity Spot Market (WESM) spot prices'),
        ('(IMF IFS)', '(International Monetary Fund (IMF) International Financial Statistics (IFS))'),
        ('BSA B02; DCS B03', 'balance-sheet approach (BSA) B02; Depository Corporations Survey (DCS) B03'),
        ('BOP remittances detail', 'Balance of payments (BOP) remittances detail'),
        ('IIP and external debt', 'international investment position (IIP) and external debt'),
        ('DOE; NGCP;', 'Department of Energy (DOE); National Grid Corporation of the Philippines (NGCP);'),
        ('IEMOP; ERC;', 'Independent Electricity Market Operator of the Philippines (IEMOP); Energy Regulatory '
                        'Commission (ERC);'),
        ('registry; DPWH;', 'registry; Department of Public Works and Highways (DPWH);'),
        ('DepEd, DOH, utilities, DTI,', 'Department of Education (DepEd), Department of Health (DOH), utilities, '
                                        'Department of Trade and Industry (DTI),'),
        ('DBM; DA; DSWD', 'DBM; DA; Department of Social Welfare and Development (DSWD)'),
        ('BLGF; DILG', 'BLGF; Department of the Interior and Local Government (DILG)'),
        ('COA audit reports', 'Commission on Audit (COA) audit reports'),
        ('fixed capital; ASPBI', 'fixed capital; Annual Survey of Philippine Business and Industry (ASPBI)'),
        ('EMBI spread', 'Emerging Markets Bond Index (EMBI) spread'),
        ('BPM6', 'Balance of Payments and International Investment Position Manual, sixth edition (BPM6)'),
        ('same ILO estimates', 'same International Labour Organization (ILO) estimates'),
        ('NOAA CPC;', 'NOAA Climate Prediction Center (CPC);'),
        ('NOAA Climate Prediction Center. Oceanic', 'National Oceanic and Atmospheric Administration (NOAA) Climate '
                                                   'Prediction Center. Oceanic'),
        ('Services (IT-BPM) exports', 'Services exports of information technology and business process management '
                                      '(IT-BPM)'),
        ('World Bank WDI', 'World Bank World Development Indicators (WDI)'),
        ('NIIP payouts through', 'National Indemnity Insurance Program (NIIP) payouts through'),
        ('LGU finances', 'Local government unit (LGU) finances'),
        ('ERA5, RONI, DMI', 'ERA5 reanalysis of the European Centre for Medium-Range Weather Forecasts, RONI, DMI')]:
    rep_first(old, new, ACR)

# repository paths removed (decision 29 December 2026: no internal repository references in the document)
RP_ = 'Internal repository references removed: the document is for DOF, DBM, BTr, OCD, PAGASA and other users.'
rep_first(' (already in ph-macro-lab, data/io_2018)', '', RP_)
rep_first('Code the model in ph-macro-lab as a new module next to the financing waterfall', 'Code the model as a new '
          'module next to the financing waterfall', RP_)
rep_first(' The script that generates the matrices (tools/sfc_spec/matrices.py in ph-macro-lab) runs the same row check '
          'symbolically.', ' The code that generates the matrices runs the same row check symbolically.', RP_)
rep_first('already in the ph-macro-lab database', 'already in the UNDRR model database', RP_)
rep_first(' The underlying values are in ph-macro-lab, data/sector_shares and data/macro_history.', '', RP_)
rep_first(' The data are in ph-macro-lab, data/sector_shares (annual and quarterly files) and in the database as the '
          'series share.gdp.*.', '', RP_)
rep_first(' (listed with their sources in data/macro_history/policy_rate_updates.csv)', ' (listed with their sources in '
          'the model database)', RP_)
cell_replace('Block', 1, 'Already held', RP_)

# demand split (O1)
cell_replace('O1', 1, 'y^{D}_{j} = Σ_{k} a_{jk} · y_{k} + (1 − μ^{F}_{j}) · (ψ_{j} · c + γ^{G}_{j} · g + κ^{I}_{j} · i) + x_{j} '
             ';   i = Σ_{j} I_{j} + I_{h} + I_{g} ;   IS_{j} = (1 − μ^{F}_{j}) · κ^{I}_{j} · p^{K} · i for j = a, i ;   '
             'IS_{s} = κ^{I}_{s} · p^{K} · i + Σ_{j=a,i} μ^{F}_{j} · κ^{I}_{j} · p^{K} · i',
             'Found in the independent consistency read: O1 used one share for all final demand, while the '
             'transactions-flow matrix splits consumption (H5, ψ_j), government purchases (G4, γ^G_j) and investment '
             'goods sales (IS_j) by sector. The demand equation now uses the same shares, and investment goods sales '
             'get their equation.')
cell_replace('O1', 2, 'Demand for sector j\u2019s output: intermediate use by all sectors, its shares of consumption '
             '(ψ_{j}, as in H5), government purchases (γ^{G}_{j}, as in G4) and investment (κ^{I}_{j}), net of the '
             'import content μ^{F}_{j}, and exports. Real investment i sums firm, housing and public investment; IS_{j} '
             'are the investment-goods sales of sector j in the transactions-flow matrix.', 'Follows the equation.')

# notation clashes
NC = 'Notation clash found in the independent consistency read; renamed so each symbol has one meaning.'
cell_replace('O14', 1, 'dt_{j} = Σ_{k} ω^{K}_{jk} · o_{jk} ;   ρ^{θ}_{j} = 1 − 0.05^{1 / R_j}',
             NC + ' a_jk stays the input-output coefficient; o_jk is the share of assets out of action.')
rep_first('enters the downtime a', 'enters the downtime o', NC)
cell_replace('BK11', 1, 'NW_{b} = NW_{b,−1} + (F_{b} − T_{b} − DIV_{b}) − Σ_{j} WO_{j} ;   CAR = NW_{b} / (Σ_{j} rw_{j} · '
             'L_{j} + rw_{h} · L_{h})', NC + ' w_j is the sector wage; rw are the risk weights.')
cell_replace('BK11', 2, 'Bank capital and capital adequacy ratio (CAR), with risk weights rw.', 'Follows the equation.')
cell_replace('P5', 1, 'p^{E} = p̄^{E} · [(1 − s^{spot}) + s^{spot} · (1 + s^{E})] · [1 + φ_{E} · (1 − ρ^{E})] · '
             '(xr · p^{fuel*} / p̄^{fuel})^{ηE}', NC + ' θ_E (spot-market share) was easily confused with θ^E (grid '
             'availability) and θ_j (plant availability).')
cell_replace('P5', 2, 'Electricity price. s^{E} is the El Niño shock to the marginal generation price (cooling degree '
             'days raise demand and push the spot price up the supply curve; quarterly, demand-weighted, combined '
             'across the Luzon, Visayas and Mindanao grids with their demand shares). s^{spot} is the share of '
             'electricity priced at the margin (spot-market share). The scarcity term raises the price when available '
             'capacity cannot meet demand (ρ^{E} < 1). Imported coal and fuel prices pass through with elasticity '
             'η^{E}.  [EN]', 'Follows the equation.')
cell_replace('Downtime a_{jk} and recovery period R_{j}', 0, 'Downtime o_{jk} and recovery period R_{j}', NC)
cell_replace('a_{jk}, R_{j}', 0, 'o_{jk}, R_{j}', NC)
cell_replace('p^{E}, s^{E}, θ_{E}', 0, 'p^{E}, s^{E}, s^{spot}', NC)
cell_replace('DMG_{j}, κ^{ng}_{j}, a_{jk}, R_{j}', 0, 'DMG_{j}, κ^{ng}_{j}, o_{jk}, R_{j}', NC)

# undefined symbols
cell_append('G3', 2, ' ΔG^{ENSO} is nominal: p^{G} · Δg^{ENSO} + ΔTR^{ENSO}.', 'Units stated (independent read).')
UD = 'Symbols used in the equations but not defined before (independent consistency read).'
for r in [['Note', 'some letters carry different meanings with different subscripts or superscripts (for example λ, β, '
           'm, M and c); the full symbol identifies the variable'],
          ['s^{OLF}, s^{ODF}, rw_{j}, rw_{h}, s^{spot}, κ^{I}_{j}', 'spreads of the overnight lending and '
           'deposit facilities over the policy rate; risk weights of loans to firms and households; spot-market share '
           'of electricity; investment share of sector j'],
          ['NPL_{j}, DIV_{h}, e_{h}, INTS_{j}, INTP_{j}', 'non-performing loan ratio of loans to sector j (NPL is its '
           'loan-weighted average); dividends received by households, Σ_{j} DIV_{j} − DIV_{W} + DIV_{b}; household electricity use per '
           'unit of real consumption; intermediate sales and purchases of sector j'],
          ['π^{*e}, p^{X}, GDP^{n}, i', 'expected inflation abroad; export price index (weighted average of p^{X}_{j}); '
           'nominal GDP; real investment']]:
    new_row_after('xr', r, UD)


# =====================================================================
# Fixes from the verification read (29 December 2026)
# =====================================================================
VR = 'Found in the verification read (29 December 2026).'
rep_first('(Thai 5% broken)', '(Vietnam 5% broken, FAO)', 'One benchmark throughout (P7, P14, Appendix C).')
rep_first('DIS − Σ', 'DIS^{net} − Σ', 'The layers take disaster outlays net of event-triggered payouts.')
rep_first('(DEF − DIS)', '(DEF − DIS^{net})', 'Same.')
rep_first('retention funds first, then contingent credit and risk transfer, and new borrowing last.',
          'insurance and risk-transfer payouts triggered by the event are netted first, then retention funds, budget '
          'reallocation, contingent credit, and new borrowing last.', 'Matches G14.')
rep_first('Its profit is transferred to the government.',
          'Its dividends, declared under Republic Act 11211, are earmarked under Republic Act 11954, so in the base '
          'case none finance the budget (CB3).', 'Matches CB3 and G8.')
rep_first('The split between national government and local governments decides which waterfall layers pay first.',
          'The split between national government and local governments is reported separately.',
          'The waterfall pours one total through the layers in a fixed order (G14), so this split does not decide '
          'the order.')
rep_first('Disaster outlays (relief, public reconstruction, the El Niño response) are financed through a waterfall of '
          'layers in their legal order (G13–G14).',
          'Disaster outlays (relief, public reconstruction, the El Niño response and GOCC support) are financed '
          'through a waterfall of layers in their legal order, after event-triggered insurance and risk-transfer '
          'payouts are netted (G13, G14, G16).', 'Matches G14 and G16.')
cell_replace('Risk-transfer payouts', 2, 'G8, G9, G14, W7', 'Payouts enter the deficit (G8), the financing (G9) and the '
             'netting before the waterfall (G14).')
cell_append('F17', 1, ' + DMG^{GOCC}_{j}', 'GOCC damage of the holding sector (G16).')
cell_append('H6', 1, ' ;   REC_{h} = min(ρ^{rec} · DB_{h,−1}, REC̄_{h}) ;   DB_{h} = DB_{h,−1} + DMG_{h} / p^{K} − REC_{h}',
            'Backlog rule written out for housing (independent read).')
cell_append('G12', 1, ' ;   REC_{g} = min(ρ^{rec} · DB_{g,−1}, REC̄_{g})', 'Backlog rule written out for public capital.')
# import content
cell_append('H5', 2, ' For agriculture and industry C_{j} = (1 − μ^{F}_{j}) · ψ_{j} · C, net of import content; the '
            'imported part is sold by services (trade): C_{s} = ψ_{s} · C + Σ_{j=a,i} μ^{F}_{j} · ψ_{j} · C, and it is '
            'in IM_{s}. G_{j} (G4) and IS_{j} (O1) follow the same rule. The shares ψ_{j}, γ^{G}_{j} and κ^{I}_{j} '
            'each sum to one.',
            'Import content was netted in two ways (O1 against H5, W3, F1); one rule now: imports of final goods are '
            'sold by services.')
cell_append('W3', 2, ' μ^{F} · fd stands for Σ_{j} μ^{F}_{j} · (ψ_{j} · c + γ^{G}_{j} · g + κ^{I}_{j} · i), with fd = c + g + i.',
            'Same rule as O1 and H5.')
cell_append('F1', 2, ' For services, IM_{s} includes the final goods and rice it imports and resells.', 'Same rule.')
# acronyms and names
for old, new in [
        ('(VAT, excise', '(value-added tax (VAT), excise'),
        ('the policy (RRP) rate', 'the policy rate (the target reverse repurchase (RRP) rate)'),
        ('wages, prices, NPLs,', 'wages, prices, non-performing loans (NPLs),'),
        ('world prices (FRED)', 'world prices (Federal Reserve Economic Data, FRED)'),
        ('(LU with', '(lower-upper (LU) factorization with'),
        ('or QR) inside', 'or orthogonal-triangular (QR) factorization) inside'),
        ('SUT input ratios', 'supply and use table (SUT) input ratios'),
        ('spending and DRRM funds', 'spending and disaster risk reduction and management (DRRM) funds'),
        ('Indian Ocean Dipole index (DMI)', 'Indian Ocean Dipole Mode Index (DMI)'),
        ('PHP 4.19 trillion', '₱4.19 trillion'),
        ('listed in the consolidated data-requirements workbook', 'listed in the data requirements of the project'),
        ('DBM; DOF/BTr; GSIS; PCIC; World Bank; ADB', 'DBM; DOF/BTr; World Bank; ADB')]:
    try:
        rep_first(old, new, VR)
    except SystemExit as e_:
        print('skip', e_)
# NDRRM Fund -> NDRRMF (all later uses)
while True:
    try:
        rep_first('NDRRM Fund', 'NDRRMF', 'One name for the fund throughout.')
    except SystemExit:
        break
for r in [['k (other uses), ς_{q}', 'k also indexes asset classes (o_{jk}, ω^{K}_{jk}, DMG_{jk}), heat groups (H_{k}) and lags '
           '(G11); in ς_{q}, q is the quarter (q alone is the premium rate, SI2)'],
          ['θ^{E}, Ȳ^{E}, y^{*E}, y^{DE}, ρ^{E}, ρ^{E}_{j}', 'grid availability after outages; available generation '
           'capacity; electricity supply ceiling; electricity demand; ratio of available supply to demand, overall and '
           'for sector j'],
          ['ε, η (with sub- or superscripts)', 'elasticities, defined in the equation where they appear'],
          ['ε^{g}_{j}, β^{N}_{j}, v_{j}, u_{j}, U_{j}, im^{U}_{j}, ζ_{j}', 'dependence of sector j on public capital; '
           'labour elasticity of output; capital-output ratio; capacity utilization; unmet demand; imports that fill '
           'unmet demand and their share'],
          ['va_{j}, gdp, gdp^{*}, gap, fd, μ^{F}_{j}, ψ_{j}, γ^{G}_{j}', 'value added of sector j; real GDP; real GDP at '
           'full capacity; output gap, gdp / gdp^{*} − 1; real domestic final demand c + g + i; import content of final '
           'demand for sector j; shares of consumption and government purchases by sector'],
          ['c, g, ḡ, x_{j}, I_{j}, I_{h}, I_{g}', 'real consumption; real government purchases and their planned path; '
           'real exports of sector j; real investment of firms, households (housing) and government'],
          ['GOS_{j}, Π_{j}, RE_{j}, FN_{j}, YH, YD, yd^{e}', 'gross operating surplus, profit, retained earnings and '
           'external financing need of sector j; household income; disposable income; expected real disposable income'],
          ['τ^{P}_{j}, τ^{F}, τ^{H}, τ^{SC}, T_{h}, T_{j}, T_{b}, T_{d}', 'rates of taxes on products, corporate income '
           'tax, personal income tax and social contributions; income taxes of households, firms and banks; total '
           'direct taxes'],
          ['DEF, DIS^{net}, U^{CC}, U^{RET}, U^{RT}, d, d̄, d^{ceil}, γ_{d}, χ^{ext}, i_{W,g}', 'government deficit; '
           'disaster outlays net of event-triggered payouts; use of contingent credit, retention funds and '
           'risk-transfer payouts; debt ratio, its reference level and ceiling; deposit parameter; external share of '
           'non-disaster borrowing; government external borrowing rate'],
          ['ΔG^{ENSO}, Δg^{ENSO}, ΔTR^{ENSO}, REL^{g}, rel^{g}, REL^{TR}, REL^{NG}, REL^{LGU}', 'El Niño fiscal response '
           '(nominal), its real in-kind part and its cash part; relief in kind (nominal and real), in cash, and by '
           'national and local government'],
          ['POP^{aff}, c^{pp}, D^{resp}, ϕ^{em}_{z}', 'affected population; daily cost per affected person; duration of '
           'the response; relief-to-damage ratio of hazard z'],
          ['ρ^{rec}, REC̄_{j}, DB_{g}, DMG^{GOCC}_{j}, ω^{GOCC}_{j}', 'reconstruction speed; reconstruction capacity of '
           'sector j; public reconstruction backlog; GOCC damage held by sector j and its share'],
          ['π^{T}, p^{G}, p^{fuel*}, φ_{E}, κ_{R}, κ_{O}', 'inflation target; government purchases deflator; world fuel '
           'price; scarcity parameter of the electricity price; import shares of rice and of other food'],
          ['M^{R}, M̄^{R}, τ̄_{R}, im^{fuel}, e^{fuel}, aid, CA', 'rice imports and their baseline; base rice tariff; '
           'imported fuel for power and its input coefficient; grants; current account'],
          ['y^{PTN}, D^{BPO}, ULC^{*}, y^{host}', 'partner demand; global demand for outsourcing; foreign unit labour cost; '
           'real GDP of host countries of overseas workers'],
          ['pr, LF, pop, PR_{g}, PR^{NIIP}, PR^{PCIC}, CL^{PCIC}, Π_{cb}', 'participation rate; labour force; population; '
           'government insurance premiums, for the NIIP and the PCIC; PCIC claims paid to farmers; BSP profit']]:
    new_row_after('xr', r, 'Symbols used in the equations but not defined before (verification read).')


# =====================================================================
# Fixes from the final check (29 December 2026)
# =====================================================================
FC = 'Found in the final consistency check (29 December 2026).'
cell_append('G4', 1, ' (for j = a, i: G_{j} = (1 − μ^{F}_{j}) · γ^{G}_{j} · GP; the imported part is added to G_{s})',
            'Same import rule as O1 and H5.')
new_row_after('CAP_{ℓ}, U_{ℓ}', ['CL_{g}, U^{RT}', 'Event-triggered payouts to the government: GSIS indemnity '
                                 '(NIIP) and risk-transfer payouts', 'GSIS; BTr; World Bank', 'Payouts by event',
                                 'Public'], 'Event-triggered payouts are not waterfall layers (G14).')
for old, new in [('Held (IO 2018)', 'Held (input-output (IO) table 2018)'),
                 ('DSWD (DROMIC)', 'DSWD (Disaster Response Operations Monitoring and Information Center, DROMIC)'),
                 ('(CPC); IRI;', '(CPC); International Research Institute for Climate and Society (IRI);')]:
    try:
        rep_first(old, new, 'Acronym written out at first use.')
    except SystemExit as e_:
        print('skip', e_)
cell_replace('a_{jk}, e_{j}, m_{j}, μ^{F}', 0, 'a_{jk}, e_{j}, m_{j}, μ^{F}_{j}', 'Import content is now by sector (O1).')
for lab in ['O2']:
    cell_append(lab, 2, ' [EN]', 'O2 takes the heat loss h_j from the El Niño framework.')
for lab in ['O3', 'P14', 'W5']:
    cell_append(lab, 2, ' [CAT]', 'Uses the flood and typhoon harvest loss dr^CAT.')
for r in [['UR, π, π^{e}, UC_{j}, F_{b}, WO_{j}', 'unemployment rate; headline inflation; expected inflation; unit cost '
           'of sector j; bank profit before tax; loan write-offs'],
          ['FDI, FDI_{j}, E_{h}, E^{W}, ΔE^{h}_{j}', 'direct investment, total and by sector; firm equity held by '
           'households and by non-residents (E^{W} = Σ_{j} E^{W}_{j}); new equity bought by households'],
          ['λ^{*}_{j}, g^{λ}_{j}, C^{0}_{k}, C^{1}_{k}, (w / p^{C})^{T}', 'heat-free labour productivity and its trend '
           'growth; work capacity without and with the El Niño heat (H_{k} = 1 − C^{1}_{k} / C^{0}_{k}); target real wage'],
          ['p^{M*}, p^{FO*}, p^{X*}_{j}, p^{X}_{j}', 'world import price; world price of other food; world and domestic '
           'export prices of sector j'],
          ['CAP^{LDRRMF}, w_{g}, N_{g}, B̃_{b}, ω^{K}_{jk}, DMG^{GOCC,exp}', 'capacity of the local disaster funds (G17); '
           'public wage and employment; banks\u2019 government securities before BSP borrowing (BK9); capital share of '
           'asset class k in sector j; damage to GOCC assets in the exposure data'],
          ['sp_{0}, sp_{1}, sp^{W}_{0}, sp^{W}_{1}, sp^{Z}', 'term and risk premia on domestic and external government '
           'debt; spread of BSP securities below the policy rate'],
          ['tr, rr, s^{r}_{j}, s_{b}, CAR^{T}', 'social transfer per person; reserve requirement ratio; retention share '
           'of firm profits; retention share of bank profits; target capital adequacy ratio'],
          ['n, c_{0}–c_{2}, g_{0}–g_{2}, rem_{0}, x_{0}, x_{s0}, m_{1}, m_{2}, c_{i}, c_{s}, c_{E}, c_{M}, k_{i}, k_{s}, '
           'k_{M}', 'coefficients of the equations where they appear: non-performing loans (BK3, n), credit rationing '
           '(BK4), fiscal reflex (G3), remittances (W6), exports (W1, W2), rice imports (W5), weights of the consumer '
           'price index (P8, P10) and of the investment-goods price (P12)']]:
    new_row_after('xr', r, 'Symbols used in the equations but not defined before (final check).')


# =====================================================================
# Risk reduction investment, its return and fiscal leverage (29 Dec 2026, agreed with Alper):
# G18 to G20, G6, F17, O14, Section 5, Section 6.2, symbols, data, Section 1.2
# =====================================================================
DRR_WHY = ('Agreed 29 December 2026: public risk reduction investment, so the model can give its benefit-cost ratio, '
           'its macroeconomic return and its fiscal leverage. Until now the model covered only what happens after a '
           'disaster.')


def para_after_plain(anchor, text, why):
    """para_after, with bold removed from the new paragraph (the anchor may open with a bold lead)."""
    global x
    para_after(anchor, text, why)
    probe = escape(re.split(r'_\{|\^\{', text)[0][:40])
    i = x.find(probe)
    ps = max(x.rfind('<w:p>', 0, i), x.rfind('<w:p ', 0, i))
    pe = x.find('</w:p>', i) + 6
    seg = x[ps:pe].replace('<w:b/>', '').replace('<w:bCs/>', '')
    x = x[:ps] + seg + x[pe:]


_row_any_strict = _row_any


def _row_any_ins(label):
    """As _row_any, but also finds rows inserted earlier in this revision (G17)."""
    for m in re.finditer(r'<w:tr[ >].*?</w:tr>', x, re.S):
        cells = list(re.finditer(r'<w:tc>.*?</w:tc>', m.group(0), re.S))
        if len(cells) >= 2 and _cm2(cells[0].group(0)).strip() == label and 'w:delText' not in cells[0].group(0):
            return m.start(), m.end(), cells
    raise SystemExit(f'row not found: {label}')


cell_append('G6', 1, ' + I^{DRR}', DRR_WHY)
cell_append('G6', 2, ' Includes public risk reduction investment I^{DRR} (G18).', 'Risk reduction investment (G18).')
_row_any = _row_any_ins
new_row_after('G17', ['G20', 'OM^{DRR} = om · p^{K} · K^{R}_{−1} ;   p^{K} · I^{DRR} = FIN^{bud} + FIN^{bor} + FIN^{ODA} + FIN^{LGU}',
                      'Operation and maintenance of the protective capital, a share om of its value each quarter, paid '
                      'as part of government purchases G. The investment is financed as set in the scenario: from the '
                      'budget, with other purchases cut by the same amount (FIN^{bud}); by new domestic or external '
                      'borrowing (FIN^{bor}, through G9 and G10); by official development loans with their own rate and '
                      'term (FIN^{ODA}); or from the prevention and mitigation part of the local disaster funds '
                      '(FIN^{LGU}), which lowers CAP_{2} of G17 by the same amount, so the fund is not counted twice. '
                      'The choice changes the fiscal leverage results (Section 5).'],
              'Maintenance and financing of risk reduction: without them the return is overstated and the fiscal '
              'leverage cannot be computed.')
new_row_after('G17', ['G19', 'v_{kz} = 1 − φ_{kz} · min(1, K^{R}_{kz,−1} / K^{R*}_{kz}) ;   v^{o}_{kz} = 1 − φ^{o}_{kz} · '
                      'min(1, K^{R}_{kz,−1} / K^{R*}_{kz}) ;   DMG_{jk} = v_{kz} · DMG^{CAT}_{jk} ;   o_{jk} = v^{o}_{kz} · '
                      'o^{CAT}_{jk}',
                      'Damage and downtime with risk reduction, by asset class k and hazard z. φ_{kz} is the share of '
                      'damage that the full programme K^{R*}_{kz} avoids, taken from the catastrophe models run on the '
                      'same event set with and without the programme (higher protection levels for flood control and '
                      'drainage, the vulnerability curves of retrofitted buildings): φ_{kz} = 1 − AAL^{with}_{kz} / '
                      'AAL^{without}_{kz}. φ^{o}_{kz} is the same for the share of assets put out of action (O14), so '
                      'protected assets also reopen sooner. Until the programme is built the reduction grows with the '
                      'stock. Damage and downtime then pass through F17 and O14 to output, prices, non-performing loans, '
                      'consumption, relief, reconstruction and the waterfall, with no other change to the model. [CAT]'],
              'Risk reduction lowers both damage and downtime; with damage alone the return would be understated.')
new_row_after('G17', ['G18', 'I^{DRR} = Σ_{k,z} I^{DRR}_{kz} ;   K^{R}_{kz} = (1 − δ^{R}) · K^{R}_{kz,−1} + I^{DRR}_{kz}',
                      'Public risk reduction investment by asset class k and hazard z: flood control and drainage, '
                      'retrofitting of schools, hospitals and public buildings, roads and bridges built to a higher '
                      'standard, and early warning. It is a scenario input, in real terms at the investment-goods price '
                      'p^{K}; it enters public investment (G6) and builds a protective capital stock K^{R} that wears '
                      'out at the rate δ^{R}. In the main results K^{R} is left out of the public-infrastructure factor '
                      'Φ (O13), so the return rests on avoided losses only; a run that includes it gives the development '
                      'co-benefit separately.'],
              DRR_WHY)
_row_any = _row_any_strict
x = re.sub(r'(<w:trPr>(?:(?!</w:trPr>).)*?)<w:ins [^>]*/>(<w:ins [^>]*/>)', r'\1\2', x, flags=re.S)
cell_append('F17', 2, ' With a risk reduction programme, the damage of asset class k is v_{kz} · DMG^{CAT}_{jk} (G19).',
            'Damage after risk reduction (G19).')
cell_append('O14', 2, ' With a risk reduction programme, o_{jk} is scaled by v^{o}_{kz} (G19).',
            'Downtime after risk reduction (G19).')

para_after_plain('The paths are updated each month with the new forecast.',
                 'Risk reduction investment: return and fiscal leverage. A programme of risk reduction investment '
                 '(G18 to G20) is run as a pair of scenarios on the same hazard draws, with and without the programme, '
                 'and the results are the differences between the two (Δ = without minus with for losses and outlays, '
                 'with minus without for output). Four measures are reported, each discounted with the factor β^{t} '
                 'over the life of the assets: (1) the benefit-cost ratio from the catastrophe models alone, BCR = '
                 'Σ_{t} β^{t} ΔAAL_{t} / Σ_{t} β^{t} p^{K} (I^{DRR}_{t} + OM^{DRR}_{t} / p^{K}); (2) the macroeconomic '
                 'return, ROI^{Y} = Σ_{t} β^{t} ΔGDP^{n}_{t} / Σ_{t} β^{t} p^{K} I^{DRR}_{t}, split into the demand '
                 'effect of building the assets and the effect of the losses avoided afterwards; (3) the fiscal '
                 'leverage, Λ = Σ_{t} β^{t} (ΔDIS_{t} + ΔINT_{t} + ΔT_{t}) / Σ_{t} β^{t} (p^{K} I^{DRR}_{t} + '
                 'OM^{DRR}_{t}), where ΔDIS are the disaster outlays avoided (G14), ΔINT the interest saved, including '
                 'the lower risk premium of G15, and ΔT the tax revenue kept; Λ above one means that the programme '
                 'pays for itself in budget terms, and the year in which the cumulative savings first exceed the '
                 'cumulative cost is its payback year; (4) the debt effect: the difference in the debt ratio d at the '
                 'end of the horizon and in a 1-in-100-year stress test, and the use of each waterfall layer U_{ℓ}, '
                 'in particular new borrowing.',
                 DRR_WHY)
para_after_plain('in particular new borrowing.',
                 'The measures are computed over Monte Carlo runs on the simulated years of the event sets, the same '
                 'years in both scenarios, and reported as means with the 5th and 95th percentiles, since much of the '
                 'return comes from large, rare events that the AAL alone does not show. The discount factor follows '
                 'the government’s real borrowing rate, with the social discount rate of the Department of Economy, '
                 'Planning, and Development (DEPDev) as a sensitivity. The financing of the programme (G20) is set in '
                 'each scenario and stated with the results, since budget, borrowing and development loans give '
                 'different fiscal leverage.',
                 'Uncertainty and discounting of the return measures.')
rep('Fiscal results are given for the national government and for the general government.',
    'Fiscal results are given for the national government and for the general government. Risk reduction programmes '
    'are run as pairs of scenarios with and without the programme on the same draws (Section 5).',
    'Risk reduction scenarios (G18 to G20).')
new_row_after('V_{h}, NW', ['I^{DRR}, K^{R}, K^{R*}, δ^{R}, OM^{DRR}, om', 'risk reduction investment; protective capital '
                            'and the full programme; its wear rate; its maintenance cost and rate (G18, G20)'],
              'New symbols in G18 and G20.')
new_row_after('V_{h}, NW', ['v_{kz}, v^{o}_{kz}, φ_{kz}, φ^{o}_{kz}, FIN^{bud}, FIN^{bor}, FIN^{ODA}, FIN^{LGU}',
                            'damage and downtime multipliers and their largest reductions (G19); financing of the '
                            'programme by budget, borrowing, development loans and local disaster funds (G20)'],
              'New symbols in G19 and G20.')
new_row_after('CAP_{ℓ}, U_{ℓ}', ['I^{DRR}, K^{R*}, om, φ, φ^{o}', 'Risk reduction programme: cost by year, asset class '
                                 'and hazard; full programme; maintenance; damage and downtime reduction',
                                 'Department of Public Works and Highways (DPWH); DBM (NDRRMF, flood-control and school '
                                 'programmes); DILG and local governments (LDRRMF prevention and mitigation spending); '
                                 'project appraisals of development banks; catastrophe model runs with and without the '
                                 'programme', 'Programme costs from appraisals and budgets; φ and φ^{o} from paired '
                                 'catastrophe model runs', 'Partly public; new'],
              'Data for G18 to G20.')
para_after('which rises when the reconstruction backlog exceeds capacity',
           'Public risk reduction investment lowers the damage and the downtime that the catastrophe models give. Run '
           'with and without a programme, the model gives its benefit-cost ratio, its macroeconomic return and its '
           'fiscal leverage (G18 to G20, Section 5).', 'Feature added in this revision (G18 to G20).')


rep('Solver-inconsistency decision workflow.', 'Solver-inconsistency decision workflow (redrawn December 2026).',
    'Figure redrawn: the hidden equation now includes B_si (nine sectors), and the kinks list adds F4, P7 and G14, '
    'so the figure matches the text.')
import shutil
shutil.copy('fig/figA1_padded.png', UN + '/word/media/image1.png')

open(DOC, 'w', encoding='utf8').write(x)
print('edits done; comments', cid[0], 'last revision id', rid[0])

