"""Write the table/field dictionary and additional management drilldowns."""
import re
import pandas as pd
from model import DATA, OUT, ROOT, write

GRAIN = {
'company_sites_departments':'Assumed site and requesting department',
'product_bom':'Versioned parent-to-component relationship',
'materials_machines':'Purchasable material, MRO item or service',
'supplier_master':'Synthetic supplier or internal supply source',
'contracts_price_agreements':'Effective agreement/reference by material, supplier and year',
'material_requirements':'Demand month by material, service or spare',
'pr_headers':'Requisition header','pr_lines':'Requisition call-off line',
'pr_approvals':'Requisition approval event','rfq_events':'Sourcing event for a PR line',
'supplier_bids':'Bid for one RFQ and invited supplier','bid_evaluations':'Bid evaluation and selection flag',
'sourcing_awards':'Winning decision on a sourcing event','po_headers':'Order header','po_lines':'Order call-off line',
'po_approval_history':'PO approval event','shipments_asn':'Dispatch or inbound notice for a PO lot',
'grn_headers':'Receipt header','grn_lines':'Receipt line and quantity disposition',
'quality_inspections':'QA inspection for one GRN line','ncr_cases':'Nonconformance case opened against a QA inspection',
'supplier_communications':'NCR notification, acknowledgement, response or corrective action event',
'invoice_headers':'External invoice header','invoice_lines':'Invoice charge against a GRN and PO line',
'three_way_match_exceptions':'Exception recorded for one invoice line',
'credit_debit_notes':'Posted correction against an invoice line',
'payment_headers':'External payment event','payment_allocations':'Payment allocated against an invoice',
'p2p_po_line_fact':'One PO line aggregated at snapshot',
}
ENTITY = {
'pr_id':'pr_headers','pr_line_id':'pr_lines','po_id':'po_headers','po_line_id':'po_lines',
'rfq_id':'rfq_events','supplier_id':'supplier_master','award_id':'sourcing_awards',
'bid_id':'supplier_bids','grn_id':'grn_headers','grn_line_id':'grn_lines','asn_id':'shipments_asn',
'invoice_id':'invoice_headers','invoice_line_id':'invoice_lines','ncr_id':'ncr_cases',
'inspection_id':'quality_inspections','payment_id':'payment_headers','material_id':'materials_machines',
'site_department_id':'company_sites_departments','contract_id':'contracts_price_agreements',
'contract_reference_id':'contracts_price_agreements',
}
DESCRIPTIONS = {
'provenance_tag':'Records the real, assumed, synthetic or derived source class of this input',
'blanket_id':'Synthetic monthly item framework identifier shared across that month’s call-offs',
'demand_month':'Production requirement cohort in YYYY-MM',
'issue_month':'PO issue-date month in YYYY-MM',
'accepted_qty':'Received units released by inspection at the snapshot, in row UOM',
'rejected_qty':'Received units failed by inspection at the snapshot, in row UOM',
'pending_qty':'Physically received units still pending inspection at the snapshot',
'open_qty':'Ordered quantity remaining physically unreceived',
'ready_by_need_qty':'QA-cleared quantity by production required-by date',
'lead_stress_ready':'1 if all ordered units remain ready after the +25% lead-time stress',
'promise_due':'1 if the PO line supplier promise has elapsed by the snapshot',
'otif_pass':'1 if eligible and the whole order was received by promise and accepted by snapshot',
'required_due':'1 if the production need date has elapsed by the snapshot',
'ready_by_need':'1 if all order quantity is available and cleared by the production need date',
'critical_at_risk':'1 if a due high-criticality item has incomplete readiness',
'delay_driver':'First assigned reason for unready call-off based on promise, arrival and QA',
'open_line':'1 if any quantity is still physically unreceived',
'competitive_flag':'1 if the sourcing event received multiple competitive bids',
'contract_applied':'1 if the order used an effective contract',
'agreement_unit_price':'Benchmark item price in agreement currency per unit of measure',
'billed_unit_price_PKR':'Invoice net unit price before billed discount in PKR per unit',
'PO_unit_price_PKR':'Awarded order price before discount in PKR per unit',
'volume_threshold_qty':'Order line quantity needed to qualify for agreement discount',
'lead_variance_days':'Final receipt date less promised date, blank for incomplete physical receipt',
'expected_invoice_net_PKR':'Summed value of accepted billed receipts at PO price after agreed discount',
'leakage_PKR':'Actual posted net invoice after credits less those receipts at agreed PO terms',
'price_variance_PKR':'External ordered quantity times actual minus benchmark pre-discount price',
'ordered_transfer_value_PKR':'Shadow valuation for internally supplied PO lines',
'external_commitment_PKR':'External order quantity valued at actual PO price after agreed discount',
'external_actual_net_PKR':'External net invoice after credits, excluding modeled tax',
'ap_gross_PKR':'Gross accrued AP after credits and before payments',
'ap_balance_PKR':'Gross external invoice after credits and allocated payments',
'overdue_PKR':'Open gross invoice balance with due date before snapshot',
'paid_PKR':'Allocated cash posted by snapshot including modeled tax',
'negotiated_savings_PKR':'External benchmark order value less external net commitment',
'realized_savings_PKR':'Benchmark value of billed accepted quantities less external net invoices after credits',
'count':'Number of call-off lines allocated to this monthly item bucket',
'scale':'Modeled production scale relative to the imported M2 demand',
'closing_planned_stock':'Residual modeled inventory after satisfying the current month’s gross need',
}
CODE_FIELDS={'uom','stock_uom','component_uom','parent_output_uom','version','bom_version','sku_id'}

def describe():
    rows=[]
    for path in sorted(DATA.glob('*.csv')):
        df=pd.read_csv(path,dtype={'version':str,'bom_version':str})
        table=path.stem
        for idx,(col,s) in enumerate(df.items()):
            link=ENTITY.get(col,'')
            key=('PK' if idx==0 and col.endswith('_id') and s.is_unique and
                 table not in {'product_bom','material_requirements'} else '')
            if link and link!=table:
                key=key+'/FK' if key else 'FK'
            dtype=('date' if col.endswith('_date') or col in {'required_by','effective_from','effective_to'}
                  else 'text' if col in CODE_FIELDS or col.endswith(('_id','_month')) else str(s.dtype))
            unit=('PKR' if col.endswith('_PKR') else 'calendar days' if col.endswith('_days') else
                  'row UOM' if '_qty' in col or '_requirement' in col else
                  'fraction' if col.endswith('_rate') else 'source currency per row UOM' if col.endswith('_unit_price') else '')
            definition=DESCRIPTIONS.get(col)
            if definition is None:
                definition=('Stable link to '+link if link else
                            re.sub(r'_', ' ', col).capitalize()+' recorded at '+GRAIN[table].lower()+' grain')
            rows.append(dict(table=table,grain=GRAIN[table],field=col,type=dtype,key=key,
                             related_table=link if link!=table else '',unit=unit,definition=definition,
                             nullable_in_snapshot='Yes' if s.isna().any() else 'No',
                             null_treatment=('Event not available or field not applicable; see source grain' if s.isna().any() else ''),
                             example=next(iter(s.dropna()),'')))
    write(pd.DataFrame(rows),ROOT/'04_Documentation'/'data_dictionary.csv')

def drilldowns():
    f=pd.read_csv(DATA/'p2p_po_line_fact.csv')
    k=f.groupby('sourcing_method')
    sourcing=k.agg(po_lines=('po_line_id','size'),mean_bids=('bid_count','mean'),
                   mean_PR_to_PO_days=('pr_to_po_days','mean'),mean_RFQ_to_award_days=('rfq_to_award_days','mean'),
                   contract_rate=('contract_applied','mean'),committed_PKR=('external_commitment_PKR','sum'),
                   price_variance_PKR=('price_variance_PKR','sum')).reset_index()
    write(sourcing,OUT/'sourcing_method_summary.csv')
    item=f.groupby(['material_id','uom','criticality']).agg(
        orders=('po_line_id','size'),ordered_qty=('ordered_qty','sum'),received_qty=('received_qty','sum'),
        accepted_qty=('accepted_qty','sum'),pending_qty=('pending_qty','sum'),open_qty=('open_qty','sum'),
        due=('required_due','sum'),ready=('ready_by_need','sum'),critical_late=('critical_at_risk','sum')).reset_index()
    item['inspected_acceptance']=item.accepted_qty/(item.received_qty-item.pending_qty)
    item['ready_share']=item.ready/item.due
    write(item,OUT/'item_supply_review.csv')
    ih=pd.read_csv(DATA/'invoice_headers.csv')
    il=pd.read_csv(DATA/'invoice_lines.csv')
    cr=pd.read_csv(DATA/'credit_debit_notes.csv').groupby('invoice_line_id')[['net_reduction_PKR','tax_reduction_PKR']].sum()
    pay=pd.read_csv(DATA/'payment_allocations.csv').groupby('invoice_id').allocated_PKR.sum()
    holds=pd.read_csv(DATA/'three_way_match_exceptions.csv').set_index('invoice_line_id').status
    aging=ih.merge(il[['invoice_id','invoice_line_id','po_line_id']],on='invoice_id').join(cr,on='invoice_line_id')
    aging=aging.join(pay,on='invoice_id')
    event_columns=['net_reduction_PKR','tax_reduction_PKR','allocated_PKR']
    aging[event_columns]=aging[event_columns].fillna(0)
    aging['open_PKR']=(aging.invoice_gross_PKR-aging[event_columns].sum(axis=1)).round(2)
    aging=aging[aging.open_PKR.gt(0)].copy()
    aging['days_past_due']=(pd.Timestamp('2026-10-31')-pd.to_datetime(aging.due_date)).dt.days
    aging['bucket']=pd.cut(aging.days_past_due,[-10**6,0,30,60,10**6],labels=['Current','1–30','31–60','61+'])
    aging['match_status']=aging.invoice_line_id.map(holds).fillna('Matched')
    write(aging,OUT/'open_invoice_register.csv')
    write(aging.groupby(['bucket','match_status'],observed=True).agg(
        invoices=('invoice_id','size'),balance_PKR=('open_PKR','sum')).reset_index(),OUT/'AP_aging_summary.csv')
    assert abs(aging.open_PKR.sum()-f.ap_balance_PKR.sum())<.01
    assert abs(aging.loc[aging.days_past_due.gt(0),'open_PKR'].sum()-f.overdue_PKR.sum())<.01

if __name__=='__main__':
    describe()
    drilldowns()
