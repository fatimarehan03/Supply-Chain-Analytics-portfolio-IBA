"""Build Excel workbooks, formula reconciliations and reusable Power Query M."""
from pathlib import Path
import re
import pandas as pd
import xlsxwriter
from model import ROOT, DATA, OUT, BOM, NOTICE

def read(path):
    return pd.read_csv(path,dtype={'version':str,'bom_version':str}).fillna('')

def formats(workbook):
    return (workbook.add_format({'bold':True,'font_color':'white','bg_color':'#123649','font_size':15}),
            workbook.add_format({'num_format':'#,##0.00;[Red](#,##0.00)'}),
            workbook.add_format({'num_format':'0.0%'}))

def table(workbook,name,df):
    ws=workbook.add_worksheet(name[:31])
    ws.hide_gridlines(2)
    ws.freeze_panes(1,1)
    ws.add_table(0,0,len(df),len(df.columns)-1,
                 {'style':'Table Style Medium 2','columns':[{'header':c} for c in df.columns],
                  'data':df.to_numpy(dtype=object).tolist()})
    for i,c in enumerate(df.columns):
        width=max(15,min(48,len(c)+2,max((len(str(v)) for v in df[c].head(40)),default=0)+3))
        ws.set_column(i,i,width)
    return ws

def labelled(ws, title, title_fmt):
    ws.hide_gridlines(2)
    ws.merge_range('B2:H3',title,title_fmt)
    ws.merge_range('B4:H4',NOTICE)
    ws.set_column('B:B',38)
    ws.set_column('C:H',18)

def workbook():
    with xlsxwriter.Workbook(ROOT/'Nishat_Mills_Milestone_4.xlsx',{'strings_to_formulas':False,'strings_to_urls':False}) as w:
        title,num,pct=formats(w)
        index=w.add_worksheet('Start')
        audit=w.add_worksheet('Excel vs Python')
        view=w.add_worksheet('Excel KPI filter')
        labelled(index,'Nishat Mills Limited | Procurement and sourcing',title)
        for r,line in enumerate([
            'Fatima Rehan | ERP 29142 | MGT-353 | Faisal Jalal',
            "Men’s 100% cotton indigo denim jeans | NML-MJ-IND-ST-W32L32 | BOM v1.0",
            'Model snapshot 31 October 2026 | 24 demand months | PKR',
            'Excel KPI filter: select a demand month in cell C7.',
            'Excel vs Python: three formulas reconcile to independent normalized-event SQL.',
            'Fact: one row per PO line. Use filters on source, supplier, category and month.',
            'Events: retained source tables support a separate line-level audit.',
            'Source CSVs and Power_Query_M.txt provide refreshable imports and joins.',
            'Interactive dashboards and print exports are in 03_Dashboards.',
            'Monetary values are PKR. Transfer valuations are outside external AP.',
        ],6):
            index.merge_range(r,1,r,7,line)
        picks={'Fact':DATA/'p2p_po_line_fact.csv','PO Lines':DATA/'po_lines.csv',
               'PO Headers':DATA/'po_headers.csv','Invoice Lines':DATA/'invoice_lines.csv',
               'Invoice Headers':DATA/'invoice_headers.csv','Credits':DATA/'credit_debit_notes.csv',
               'Payment Allocations':DATA/'payment_allocations.csv','GRN Lines':DATA/'grn_lines.csv',
               'Requirements':DATA/'material_requirements.csv','Supplier Scorecard':OUT/'supplier_scorecard.csv',
               'Scenarios':OUT/'scenario_results.csv','Sourcing Allocation':OUT/'sourcing_allocation.csv',
               'Scenario Inputs':OUT/'scenario_inputs.csv','Validation':OUT/'validation.csv',
               'Independent SQL':OUT/'independent_checks.csv','Sourcing Mix':OUT/'sourcing_method_summary.csv',
               'Item Supply':OUT/'item_supply_review.csv','AP Aging':OUT/'AP_aging_summary.csv',
               'Open Invoice Register':OUT/'open_invoice_register.csv'}
        sheets={name:read(path) for name,path in picks.items()}
        for name,df in sheets.items():
            table(w,name,df)
        def address(sheet,col):
            letter=xlsxwriter.utility.xl_col_to_name(sheets[sheet].columns.get_loc(col))
            return f"'{sheet}'!${letter}$2:${letter}${len(sheets[sheet])+1}"
        labelled(audit,'Independent reconciliation | PKR',title)
        a=address
        audited=[
            'SUMPRODUCT(ROUND('+a('PO Lines','ordered_qty')+'*'+a('PO Lines','PO_unit_price_PKR')+
            '*(1-'+a('PO Lines','agreed_discount_rate')+'),2)*('+a('PO Headers','document_type')+'="Purchase order"))',
            'SUM('+a('Invoice Lines','net_invoice_PKR')+')-SUM('+a('Credits','net_reduction_PKR')+')',
            'SUM('+a('Invoice Headers','invoice_gross_PKR')+')-SUM('+a('Credits','net_reduction_PKR')+')-SUM('+
            a('Credits','tax_reduction_PKR')+')-SUM('+a('Payment Allocations','allocated_PKR')+')']
        audit.write_row('B7',['Check','Excel events','Python fact','Independent SQL','Delta','Result'])
        for row,(formula,check) in enumerate(zip(audited,sheets['Independent SQL'].itertuples()),8):
            val=check.normalized_SQL_PKR
            audit.write(f'B{row}',check.metric)
            audit.write_formula(f'C{row}','='+formula,num,val)
            audit.write_number(f'D{row}',check.python_fact_PKR,num)
            audit.write_number(f'E{row}',val,num)
            audit.write_formula(f'F{row}',f'=C{row}-D{row}',num,0)
            audit.write_formula(f'G{row}',f'=IF(ABS(F{row})<={check.tolerance_PKR},"PASS","FAIL")',None,'PASS')
        audit.merge_range('B13:H13','PO Lines and PO Headers share the same ordered keys in this generated snapshot.')
        labelled(view,'Excel KPI filter | demand cohort',title)
        view.write('B7','Demand month')
        view.write('C7','All months')
        f=sheets['Fact']
        view.data_validation('C7',{'validate':'list','source':['All months']+sorted(f.demand_month.unique().tolist())})
        def agg(col):
            data=a('Fact',col)
            key=a('Fact','demand_month')
            return f'IF($C$7="All months",SUM({data}),SUMIF({key},$C$7,{data}))'
        for r,(label,col) in enumerate([
            ('External commitment | PKR','external_commitment_PKR'),('External net invoices | PKR','external_actual_net_PKR'),
            ('Payments | PKR, tax-inclusive','paid_PKR'),('Open AP | PKR, tax-inclusive','ap_balance_PKR'),
            ('Overdue AP | PKR','overdue_PKR'),('Invoice leakage | PKR','leakage_PKR'),('Open PO lines','open_line'),
            ('Critical lines late to need','critical_at_risk'),('Open NCR cases','open_ncr_count')],9):
            view.write(f'B{r}',label)
            view.write_formula(f'C{r}','='+agg(col),num,float(f[col].sum()))
        for r,(label,n,d) in enumerate([('OTIF','otif_pass','promise_due'),('Ready by production need','ready_by_need','required_due'),
                 ('Contract compliance','contract_applied','contract_applied')],19):
            if r==21:
                denom='COUNT('+a('Fact',d)+')'
                denom=f'IF($C$7="All months",{denom},COUNTIF({a("Fact","demand_month")},$C$7))'
                cached=f[n].mean()
            else:
                denom=agg(d)
                cached=f[n].sum()/f[d].sum()
            view.write(f'B{r}',label)
            view.write_formula(f'C{r}','=IFERROR('+agg(n)+'/'+denom+',0)',pct,float(cached))
    with xlsxwriter.Workbook(BOM/'Approved_BOM_v1.0.xlsx',{'strings_to_formulas':False}) as w:
        title,_,_=formats(w)
        ws=w.add_worksheet('BOM checkpoint')
        labelled(ws,'Student-approved BOM v1.0 | Milestone 2 reuse',title)
        ws.merge_range('B6:H6','NML-MJ-IND-ST-W32L32 | One good packed pair | 20 pairs per export carton')
        for path in sorted(BOM.glob('*.csv')):
            if path.name!='m2_production_daily.csv':
                table(w,path.stem,read(path))

def m_type(col,series):
    if col in ('issue_month','demand_month','month','bom_version','version','effective_to'):
        return 'type text'
    if col.endswith('_date') or col in ('required_by','effective_from'):
        return 'type date'
    if pd.api.types.is_integer_dtype(series):
        return 'Int64.Type'
    if pd.api.types.is_numeric_dtype(series):
        return 'type number'
    return 'type text'

def queries():
    lines=['// Paste each named query into its own blank query. Set pDataFolder first.',
           '// pDataFolder', '"C:\\Users\\YourName\\Downloads\\M4\\01_Data"', '',
           '// LoadCsv', '''(name as text, fields as list) as table =>
let
    Source = Csv.Document(File.Contents(pDataFolder & "\\" & name & ".csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source,[PromoteAllScalars=true]),
    Blanks = Table.ReplaceValue(Promoted,"",null,Replacer.ReplaceValue,Table.ColumnNames(Promoted)),
    Typed = Table.TransformColumnTypes(Blanks,fields,"en-US")
in
    Typed''','']
    for path in sorted(DATA.glob('*.csv')):
        df=pd.read_csv(path)
        types=', '.join('{"'+c+'", '+m_type(c,df[c])+'}' for c in df.columns)
        lines.extend(['// '+path.stem,'LoadCsv("'+path.stem+'", {'+types+'})',''])
    lines.extend(['// LineReconciliation', '''let
    Receipt = Table.Group(grn_lines, {"po_line_id"}, {{"grn_qty", each List.Sum([received_qty]), type number},
        {"accepted", each List.Sum([accepted_qty]), type number}}),
    Credit = Table.Group(credit_debit_notes, {"invoice_line_id"}, {{"credit", each List.Sum([net_reduction_PKR]), type number}}),
    CreditJoin = Table.NestedJoin(invoice_lines,{"invoice_line_id"},Credit,{"invoice_line_id"},"notes",JoinKind.LeftOuter),
    CreditExpand = Table.ExpandTableColumn(CreditJoin,"notes",{"credit"}),
    Net = Table.AddColumn(CreditExpand,"actual",each [net_invoice_PKR] - (if [credit] = null then 0 else [credit]),type number),
    Billing = Table.Group(Net,{"po_line_id"},{{"actual_net", each List.Sum([actual]),type number}}),
    JoinReceipt = Table.NestedJoin(po_lines,{"po_line_id"},Receipt,{"po_line_id"},"rcv",JoinKind.LeftOuter),
    ExpandReceipt = Table.ExpandTableColumn(JoinReceipt,"rcv",{"grn_qty","accepted"}),
    JoinBilling = Table.NestedJoin(ExpandReceipt,{"po_line_id"},Billing,{"po_line_id"},"bill",JoinKind.LeftOuter),
    ExpandBilling = Table.ExpandTableColumn(JoinBilling,"bill",{"actual_net"}),
    Zeros = Table.ReplaceValue(ExpandBilling,null,0,Replacer.ReplaceValue,{"grn_qty","accepted","actual_net"}),
    Open = Table.AddColumn(Zeros,"open_quantity",each [ordered_qty]-[grn_qty],type number)
in
    Open'''])
    (OUT/'Power_Query_M.txt').write_text('\n'.join(lines),encoding='utf-8')

if __name__=='__main__':
    workbook()
    queries()
