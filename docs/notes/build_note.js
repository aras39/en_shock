// Notes on the revised El Niño shocks (workbook of 29 December 2026), Word file for Adam (SOAS) and BSP.
const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, LevelFormat } = require("docx");

const P = (text, opts = {}) => new Paragraph({ spacing: { after: 120 }, ...opts,
  children: (Array.isArray(text) ? text : [text]).map(t => typeof t === "string" ? new TextRun(t) : t) });
const B = (t) => new TextRun({ text: t, bold: true });
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const BL = (text) => new Paragraph({ numbering: { reference: "bul", level: 0 }, spacing: { after: 80 },
  children: (Array.isArray(text) ? text : [text]).map(t => typeof t === "string" ? new TextRun(t) : t) });

const body = [
  new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun("Notes on the revised El Niño shocks")] }),
  P("Workbook ElNino_shocks_DEFINE-PH_C3S_2026-12 of 29 December 2026, which replaces the workbook of 24 December 2026"),
  P("Alper Aras, United Nations Office for Disaster Risk Reduction (UNDRR), 29 December 2026"),
  P("This note explains what changed since 24 December, why, and the effect on the results, which sheets to use in DEFINE-PH, and how the shocks can be checked against observed data. The formulas are in the methodology note (v8) and the supplementary reports; every number below is in the workbook."),

  H1("1. What changed, why, and the effect on the results"),
  H2("1.1 Correction of the forecast strength"),
  P("Past forecasts of the Copernicus Climate Change Service (C3S) for 1993 to 2016 show that when C3S forecasts a strong El Niño, it tends to overstate the strength of the event. The El Niño months of the forecast are therefore scaled by 0.78 (90% interval 0.70 to 0.85). The factor is the ratio of the observed to the forecast El Niño strength in the 20 past C3S forecasts of 1993 to 2016 that, like the current one, were made at this time of year and forecast a strong El Niño: across them, C3S forecast about 100 units of El Niño and 78 occurred. The method and the data are in the sheet 'Forecast correction' and in Section 3.5 of the methodology note."),
  P("This changes only the forecast of El Niño strength that goes into the shock models; the shock models themselves are unchanged by it. Since the factor rests on a small number of strong events, it should be read as an approximate correction. Effect: the peak quarterly Relative Oceanic Niño Index (RONI) falls from 2.6 to 2.3. Total food losses, as a share of a year's production: rice 6.7% to 6.1%, corn (net) unchanged at 10.1%, vegetables 0.6% to 0.5%, fruits 2.0% to 1.8%."),

  H2("1.2 Labour productivity: the neutral baseline includes the warming trend"),
  P("Until 24 December, heat stress was measured against a neutral year with the average climate of past decades, without the warming trend. A neutral year today is warmer than that average, and since heat stress rises faster than temperature, the same El Niño warming on a warmer base causes more lost working hours. The neutral year is therefore now set at today's climate."),

  H2("1.3 Labour productivity: the heat of an El Niño builds up with its length"),
  P("The heat model of 24 December captured the average El Niño but underpredicted the strong ones. Over the five strong El Niños since 1970, the outdoor wet-bulb globe temperature (WBGT), the heat measure behind the labour shocks, rose 0.22°C above a neutral year, against 0.12°C predicted by the model estimated without the episode. The data show that an El Niño heats the Philippines more the longer it lasts, and that the heat stays for some months after the peak. The model, which used the RONI of the month and of six months earlier, could not follow this. It now uses the RONI of the El Niño months added up over the past 12 months."),
  P("With this change, the predicted heat of the same five episodes is close to the observed one (0.27°C against 0.30°C, both measured against the new model's neutral year), and the agricultural labour losses of the three strong El Niños since 1986 average 3.7% of a year, against 3.9% under the observed weather (2.4% before). Single episodes still differ: 1997-98 remains somewhat underpredicted, and a moderate El Niño such as 2023-24 is overpredicted. The same change was tested in the food models; it did not improve them, since they already add up the El Niño over four quarters, so they are unchanged."),
  P("Effect of 1.2, 1.3 and the forecast correction together, as a share of a year's productivity: agriculture 3.3% to 5.5% (90% range 3.2% to 9.3%), electricity 0.3% to 0.46%, other sectors 0.8% to 1.3%. The rise comes from the length of the forecast El Niño, which lasts until August 2027: the losses now continue into 2027Q3 to 2028Q1, as the heat did in 1998. The details are in Section 8 of the labour supplementary report."),

  H2("1.4 Stress scenarios"),
  P("The shock models capture an average El Niño well: tested on all past episodes, their errors average about zero. Very strong El Niños, however, are few in the record, and single strong episodes can differ from the central estimate. Since the forecast is for a strong El Niño, stress paths matter for this episode. The analogue scenarios of 24 December applied the heat observed in past episodes to the forecast path, which combined the weather of a past episode with the timing of today's forecast. They are replaced by two paths, built in the same way for food and labour (sheets 'Worst case'):"),
  BL([B("1998-type path"), ", which assumes that the current El Niño hits as hard as 1997-98 did: rice 18.7%, corn 12.3%, vegetables 3.9%, fruits 7.9%; labour: agriculture 5.7%, electricity 0.6%, other sectors 1.5%."]),
  BL([B("Worst case"), ", the strongest forecast members with the 1998 factor: rice 23.0%, corn 13.1%, vegetables 5.3%, fruits 10.6%; labour: agriculture 8.5%, electricity 0.9%, other sectors 2.2%."]),
  P("Both paths assume that the current El Niño will be as damaging as 1997-98. Since 1997-98 caused much larger losses than the other El Niños before 2000, these paths show a severe case, not the most likely outcome. For labour, the 1998-type path is now close to the central path, since the heat model reproduces most of the heat of 1997-98; the worst case remains the stronger stress case."),

  H2("1.5 Two-stage timing paths"),
  P("Recomputed on the corrected forecast: rice 7.4%, corn 10.3% (previously 7.8% and 11.2%). The shocks come from the direct model, which goes from El Niño strength straight to production. The two-stage model goes from El Niño to the weather (rainfall and temperature) and then from the weather to production. The two give similar total losses (rice 6.1% and 7.4%), but spread them differently across quarters. As a share of a quarter-average of a year's production, the direct model puts the rice loss mostly in 2027Q1 and 2027Q2 (9.5% and 9.4%) and little in 2027Q3 (1.8%), while the two-stage model spreads it over the three quarters (6.9%, 8.7% and 8.5%). For corn, the direct model gives a large loss in 2027Q1 (32.2%) followed by a gain in 2027Q3 (21.4%), as the delayed harvest comes in, while the two-stage model gives smaller losses over three quarters (11.5%, 15.1% and 12.5%)."),
  P("Since DEFINE-PH takes the shocks quarter by quarter, the quarter in which a loss falls can change the economic results. A second run with the two-stage paths is therefore suggested. If the results are similar to the main run, the timing does not matter much. If they differ, the main run should stay the central result, since the direct model gives the best fit to the total losses of past episodes, and the two-stage run can be reported alongside it, so that the economic effects are shown as a range that reflects the uncertainty about timing."),

  H2("1.6 Past episodes for calibration"),
  P("The sheets 'Past episodes' give, for all 12 El Niño episodes since 1986, the shocks under the conditions of their own time, which is what should enter DEFINE-PH for calibration, together with the observed changes in production from all causes. For rice, the shocks are close to the observed losses in the strong episodes of 1997-98 (22.4% against 23.3%) and 2015-16 (5.4% against 4.4%), where El Niño dominates the other causes. In the other episodes, the observed changes also reflect other causes, such as typhoons, rainfall, prices and policy, and production data alone cannot split them into an El Niño part and the rest; in some years these causes add to the loss, and in others they offset it (for example, in 1986-87 and 1991-92 the observed losses are smaller than the shocks). For calibration, 1997-98 and 2015-16 are therefore suggested, with the other episodes as checks rather than targets."),
  P("The central shocks for the forecast use the El Niño effect on rice since 2000, which is smaller than before 2000 and was tested on all eight El Niño episodes in the production data, with errors averaging about zero (sheet 'Food model check'). The world rice price shocks are unchanged (ban case: 2027Q1 and 2027Q2, 11.0% in total)."),

  H1("2. What to use in DEFINE-PH"),
  BL([B("Main run: "), "'Food quarterly shocks' (central), the central labour shocks, and the rice price without a ban (zero)."]),
  BL([B("Labour: "), "run both bounds, the central shock (upper bound) and 'Labour lower bounds'."]),
  BL([B("Stress runs: "), "'Food stress paths' and 'Labour stress paths'; the 1998-type and worst-case paths in the 'Worst case' sheets as stronger cases; the rice export ban case as a separate scenario."]),
  BL([B("Second run for timing: "), "the two-stage paths in 'Food sensitivity paths' (Section 1.5)."]),
  BL([B("Calibration: "), "the 'Past episodes' sheets (conditions of the time), mainly 1997-98 and 2015-16, not the past episodes under today's conditions."]),
  BL([B("Benchmark only: "), "the food price response sheets are for comparison, not shocks."]),
  P("The shocks are expected El Niño effects. Single quarters are less certain than totals over two or three quarters, so the economic results are best read as totals over these periods, with the stress paths as the risk bounds."),

  H1("3. First observed data, and validation"),
  P("The Philippine Statistics Authority (PSA) reported palay production in 2026Q3 13.5% below 2025Q3. Changes in production reported by PSA include all causes: El Niño, other weather such as typhoons and rainfall, and non-weather factors such as planted area, irrigation water and input costs. The shocks separate out the El Niño effect alone, measured against a neutral path."),
  P("For 2026Q3, Section 11 of the agricultural supplementary report separates the fall into its sources. Of the 13.5% fall in rice, the observed weather accounts for 6.8 points, of which almost none comes from El Niño and about 8 points from other weather; the remaining 6.8 points are not explained by the weather. For corn, the fall is 20.3%, of which other weather accounts for 14.1 points and El Niño for about 1 point. This is in line with the small shocks in the first quarters of the episode."),
  P("The observed changes should therefore not be compared directly with the El Niño shocks. Three steps are suggested for validating the model:"),
  BL([B("Calibration on the strong episodes: "), "run the shocks of 1997-98 and 2015-16, where El Niño dominates the other causes, and compare the economic results of DEFINE-PH (agricultural output, food prices, rice imports) with what happened in those years. For example, with the 1997-98 rice shock of 22.4%, the rice imports and prices that DEFINE-PH produces for 1998 can be compared with the record of that year."]),
  BL([B("Checks on the other episodes: "), "the sheet 'Past episodes evidence' shows whether each observed loss lies within the 90% range of the shock. A note at the bottom of the sheet explains how to read it: the observed losses include all causes, so a loss outside the range does not by itself point to a model error."]),
  BL([B("The current episode: "), "Section 11 of the agricultural supplementary report separates the first observed quarter into El Niño, other weather and non-weather causes, and the same split will be shared as each new quarter is published. The other causes belong in the baseline, and only the El Niño effect enters as a shock, so the results of DEFINE-PH can be compared with the observed data as they come in. For example, for rice in 2026Q3, the El Niño shock that enters DEFINE-PH is 0.3%, and the rest of the observed 13.5% fall belongs in the baseline."]),

  H1("4. Electricity"),
  P("The electricity shocks are still pending the data. They will be added to the workbook once the data are received."),
];

const doc = new Document({
  styles: {
    default: { document: { run: { font: "Calibri", size: 22 } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", run: { font: "Calibri", size: 34, bold: true },
        paragraph: { spacing: { before: 0, after: 160 }, keepNext: true } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: "Calibri", size: 28, bold: true }, paragraph: { spacing: { before: 280, after: 120 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: "Calibri", size: 24, bold: true }, paragraph: { spacing: { before: 200, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•",
    alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }] },
  sections: [{ properties: { page: { size: { width: 11906, height: 16838 },
    margin: { top: 1300, bottom: 1300, left: 1300, right: 1300 } } }, children: body }],
});
Packer.toBuffer(doc).then(b => { fs.writeFileSync(process.argv[2], b); console.log("written"); });
