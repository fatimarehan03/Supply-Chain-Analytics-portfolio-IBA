import fs from "node:fs/promises";
import path from "node:path";
import { Workbook, SpreadsheetFile } from "@oai/artifact-tool";

const root = path.resolve(process.argv[2] || ".");
const data = JSON.parse(await fs.readFile(path.join(root,"outputs/workbook_data.json"),"utf8"));
const wb = Workbook.create();
const navy="#193952",teal="#187D86",gray="#4E687A", pale="#ECF4F8";
const num="#,##0.00;(#,##0.00);–";
const notice="Illustrative model built from public information and synthetic data. Not company internal data.";
const header=(s,title)=>{
  s.showGridLines=false;
  s.getRange("A:A").format.columnWidth=2;
  s.getRange("B2").values=[[title]];
  s.getRange("B2").format.font={name:"Aptos",size:16,bold:true,color:navy};
  s.getRange("B3").values=[[notice]];
  s.getRange("B3").format.font={name:"Aptos",size:10,color:gray};
};
const shade=(r)=>{ r.format.fill=navy;r.format.font={name:"Aptos",bold:true,color:"#FFFFFF",size:10};r.format.rowHeight=23; };
const overview=wb.worksheets.add("Decision");
const audit=wb.worksheets.add("Cost Audit");
const lanePivot=wb.worksheets.add("Lane Pivot");
const scenarioPivot=wb.worksheets.add("Scenario Pivot");
const utilizationPivot=wb.worksheets.add("Capacity Pivot");
const worksheets={};
const col=(n)=>n<26?String.fromCharCode(65+n):col(Math.floor(n/26)-1)+col(n%26);
for(const [name,rows] of Object.entries(data)){
  const s=wb.worksheets.add(name);
  worksheets[name]=s;
  header(s,name==="Flows"?"Base plan paths | pairs and variable costs":name);
  const keys=Object.keys(rows[0]);
  const vals=[keys,...rows.map(r=>keys.map(k=>r[k] ?? null))];
  const range=s.getRangeByIndexes(5,1,vals.length,keys.length);
  range.values=vals;
  range.format.font={name:"Aptos",size:10,color:navy};
  const t=s.tables.add(range,true,"Data"+name);
  t.style="TableStyleMedium2";
  for(let i=0;i<keys.length;i++){
    const key=keys[i], width=Math.max(key.length+5,...rows.slice(0,50).map(r=>typeof r[key]==="string"?Math.min(42,r[key].length+3):16));
    const c=col(i+1);
    s.getRange(c+":"+c).format.columnWidth=Math.min(width,42);
    const values=s.getRange(c+"7:"+c+(rows.length+6));
    if(/fill_rate|baseline_fill|utilization|holding_rate|service_level|discount_rate/.test(key))values.setNumberFormat("0.0%");
    else if(/pkr|rate|tonne_km|stock_pairs/.test(key))values.setNumberFormat(num);
    else if(/pairs|quantity|capacity/.test(key)&&rows.some(r=>typeof r[key]==="number"))values.setNumberFormat("#,##0.##");
  }
  s.freezePanes.freezeRows(6);
}

header(overview,"Distribution network decision | Nishat Mills Limited");
overview.getRange("B4").values=[["MGT-353 · Men's 100% cotton indigo jeans · NML-MJ-IND-ST-W32L32 · January 2027–December 2028"]];
overview.getRange("B5").values=[["Scenario filter"]];
overview.getRange("C5").values=[["Base"]];
const cases=[...new Set(data.Scenarios.map(r=>r.scenario))];
overview.getRange("C5").dataValidation={rule:{type:"list",values:cases}};
overview.getRange("C5").format.fill="#D9F0F2";
overview.getRange("B7:H7").values=[["Plan","Annual cost PKR","Demand (24 mo)","Delivered (24 mo)","Fill rate","PKR / pair","Setup cash PKR"]];
shade(overview.getRange("B7:H7"));
overview.getRange("B8:B11").values=[["As-is"],["Transport LP"],["Network MILP"],["Base footprint"]];
const scenarioEnd=data.Scenarios.length+6;
const scenarioColumns=Object.keys(data.Scenarios[0]);
const sr=(key)=>{const c=col(scenarioColumns.indexOf(key)+1);return `Scenarios!$${c}$7:$${c}$${scenarioEnd}`;};
for(let row=8;row<=11;row++){
  const seen=`COUNTIFS(${sr("scenario")},$C$5,${sr("plan")},B${row})`;
  const value=(key)=>`SUMIFS(${sr(key)},${sr("scenario")},$C$5,${sr("plan")},B${row})`;
  overview.getRange(`C${row}:H${row}`).formulas=[[
    ...["annualized_pkr","demand","fulfilled","fill_rate"].map(k=>`=IF(${seen}=0,"",${value(k)})`),
    `=IF(E${row}>0,${value("pkr_per_pair")},"")`,`=IF(${seen}=0,"",${value("setup_cash_pkr")})`]];
}
overview.getRange("C8:E11").setNumberFormat("#,##0");
overview.getRange("F8:F11").setNumberFormat("0.0%");
overview.getRange("G8:H11").setNumberFormat(num);
overview.getRange("B10:H10").format.fill=pale;
overview.getRange("B13:B15").values=[["Comparable annual savings"],["Year 1 after setup"],["Service comparison"]];
overview.getRange("C13:C15").formulas=[
  ['=IF(AND(F8>=0.999999,F10>=0.999999),C8-C10,"")'],
  ['=IF(ISNUMBER(C13),C13-H10,"")'],
  ['=IF(ISNUMBER(C13),"Both plans fulfil demand","Compare shortages before costs")']];
overview.getRange("C13:C14").setNumberFormat(num);
overview.getRange("B17").values=[["Base case: pilot Lahore east, keep Sheikhupura callable, and validate overflow capacity."]];
overview.getRange("B18").values=[["Open the three HTML views for interactive management filters and exception analysis."]];
overview.getRange("B19").values=[["Cost Audit rebuilds the 24-month base case from route volumes, rates, fixed and holding inputs."]];
for(const [c,w] of Object.entries({B:32,C:25,D:20,E:20,F:16,G:19,H:22}))overview.getRange(c+":"+c).format.columnWidth=w;
overview.getRange("B20:D20").values=[["Month","As-is PKR/pair","MILP PKR/pair"]];
shade(overview.getRange("B20:D20"));
const trend=data.Monthly.filter(x=>x.scenario==="Base"&&x.plan==="As-is").map(x=>[x.month,
  x.total_pkr/x.fulfilled,data.Monthly.find(r=>r.scenario==="Base"&&r.plan==="Network MILP"&&r.month===x.month).total_pkr/x.fulfilled]);
overview.getRange("B21:D44").values=trend;
overview.getRange("C21:D44").setNumberFormat(num);
const chart=overview.charts.add("line",overview.getRange("B20:D44"));
chart.title="Base cost per delivered pair | PKR";
chart.xAxis={axisType:"textAxis",tickLabelInterval:6};
chart.yAxis={numberFormatCode:"0",numberFormatSourceLinked:false};
chart.setPosition("F20","L40");

header(audit,"Base path cost calculation | Excel versus Python");
audit.getRange("B5").values=[["Monthly fixed and buffer holding are billed once per active DC. Path quantities are continuous planning pairs."]];
audit.getRange("B6:Q6").values=[["Plan","Month","Path pairs","Production rate","Freight rate","Handling rate","Cycle rate",
  "Production PKR","Freight PKR","Handling PKR","Cycle stock PKR","Variable PKR",
  "Monthly fixed + buffer PKR","Python 24-month total PKR","Excel 24-month total PKR","Delta PKR"]];
shade(audit.getRange("B6:Q6"));
const flowCols=Object.keys(data.Flows[0]);
const pathFormula=(row,key)=>`=Flows!${col(flowCols.indexOf(key)+1)}${row}`;
const auditVals=data.Flows.map((r,i)=>{
  const row=i+7;
  return ["plan","month","pairs","production_rate","freight_rate","handling_rate","cycle_rate"].map(k=>pathFormula(row,k))
    .concat([`=D${row}*E${row}`,`=D${row}*F${row}`,`=D${row}*G${row}`,`=D${row}*H${row}`,`=SUM(I${row}:L${row})`]);
});
audit.getRangeByIndexes(6,1,auditVals.length,12).formulas=auditVals;
audit.getRange(`D7:M${auditVals.length+6}`).setNumberFormat(num);
audit.getRange("S6:W6").values=[["Plan","Excel path PKR","Fixed + buffer PKR","Excel landed PKR","Delta to Python"]];
shade(audit.getRange("S6:W6"));
const monthlyCols=Object.keys(data.Monthly[0]), monthlyEnd=data.Monthly.length+6;
const mr=key=>{const c=col(monthlyCols.indexOf(key)+1);return `Monthly!$${c}$7:$${c}$${monthlyEnd}`;};
for(const [i,p] of ["As-is","Transport LP","Network MILP"].entries()){
  const r=i+7;
  audit.getRange(`S${r}`).values=[[p]];
  const msum=k=>`SUMIFS(${mr(k)},${mr("scenario")},"Base",${mr("plan")},S${r})`;
  audit.getRange(`T${r}:W${r}`).formulas=[[
    `=SUMIF(B7:B${auditVals.length+6},S${r},M7:M${auditVals.length+6})`,`=${msum("fixed_pkr")}+${msum("safety_hold_pkr")}`,
    `=T${r}+U${r}`,`=V${r}-${msum("total_pkr")}`]];
}
audit.getRange("T7:W9").setNumberFormat(num);
audit.getRange("B:M").format.columnWidth=17;
audit.getRange("N:Q").format.columnWidth=24;
audit.getRange("S:W").format.columnWidth=24;
audit.getRange("N6:Q6").clear();
audit.freezePanes.freezeRows(6);

const pdefs=[
  [lanePivot,"Operations","Lane performance",["zone"],["orders","pairs","otif","freight"]],
  [scenarioPivot,"Scenarios","Scenario cost and delivered pairs",["scenario","plan"],["annualized_pkr","fulfilled"]],
  [utilizationPivot,"Utilization","Base throughput and available capacity",["plan","node"],["pairs","capacity"]]
];
for(const [s,src,title,rowKeys,vals] of pdefs){
  header(s,title);
  s.getRange("B:K").format.columnWidth=25;
  const tbl=worksheets[src].tables.items[0];
  const pivot=s.pivotTables.add(src+"View",worksheets[src].getRange(tbl.address.split("!").pop()),s.getRange("B7"));
  for(const key of rowKeys)pivot.rowHierarchies.add(pivot.hierarchies.getItem(key));
  for(const key of vals){
    const metric=pivot.dataHierarchies.add(pivot.hierarchies.getItem(key));
    metric.summarizeBy="Sum";
    metric.numberFormat="#,##0";
  }
  pivot.layout.layoutType="Tabular";
  pivot.layout.showRowGrandTotals=false;
}
const guide=wb.worksheets.add("START.HERE");
header(guide,"Start here | For your agent (and you)");
guide.getRange("B6:B13").values=[
  ["Decision has a scenario selector. The base monthly chart is a fixed benchmark."],
  ["Cost Audit uses Excel formulas based on the base-case path inputs."],
  ["Use the Pivot tabs to inspect operations, scenarios and capacity. Avoid summing same-demand alternative plans."],
  ["See docs/Power_Query.m for editable M queries. Import or refresh the CSVs using the Windows Excel steps."],
  ["The workbook ships with analysis values loaded. Rerun Python when assumptions or CSV inputs change."],
  ["Use the role-specific HTML dashboards for interactive zone, month and scenario filters."],
  ["Shipment history is the last delivery leg. Plan results cover production and all modelled legs."],
  ["All operating inputs are illustrative and all shipment transactions are synthetic."]
];
guide.getRange("B:B").format.columnWidth=110;
wb.recalculate();
const delta=audit.getRange("W7:W9").values.flat();
const total=overview.getRange("C13").values[0][0];
const baseRows=data.Scenarios.filter(r=>r.scenario==="Base");
const expected=baseRows.find(r=>r.plan==="As-is").annualized_pkr-baseRows.find(r=>r.plan==="Network MILP").annualized_pkr;
if(delta.some(v=>typeof v!=="number"||Math.abs(v)>1) || Math.abs(total-expected)>1){
  throw Error(JSON.stringify({delta,total}));
}
for (const selected of cases) {
  overview.getRange("C5").values=[[selected]];
  wb.recalculate();
  const expectedFill=data.Scenarios.find(r=>r.scenario===selected&&r.plan==="Network MILP").fill_rate;
  const [actualFill]=overview.getRange("F10").values[0];
  if (Math.abs(actualFill-expectedFill)>1e-8) throw Error("Scenario selection mismatch: "+selected);
}
overview.getRange("C5").values=[["Base"]];
wb.recalculate();
console.log({delta,total,scenarioChecks:cases.length});
const blob=await SpreadsheetFile.exportXlsx(wb);
await blob.save(path.join(root,"Nishat_Mills_Milestone_3.xlsx"));
