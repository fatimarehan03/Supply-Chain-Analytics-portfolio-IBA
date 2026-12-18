"""Produce standalone filterable dashboard pages from the validated fact."""
import json
import pandas as pd
from model import ROOT, DATA, OUT

TARGET = ROOT/'03_Dashboards'
PAGES = [('Procurement_Manager','Procurement Manager','procurement'),('COO','Chief Operating Officer','coo'),
         ('CEO','Chief Executive Officer','ceo')]

def build():
    cols="""demand_month supplier_id category origin pr_to_po_days pr_approval_days competitive_flag
    contract_applied otif_pass promise_due price_variance_PKR realized_savings_PKR leakage_PKR
    open_mismatch_count negotiated_savings_PKR external_commitment_PKR open_ncr_count po_line_id
    material_id required_due ready_by_need critical_at_risk open_line closed_ncr_days ncr_count
    delay_driver required_by external_actual_net_PKR paid_PKR ap_balance_PKR overdue_PKR
    ordered_transfer_value_PKR bid_count""".split()
    f=pd.read_csv(DATA/'p2p_po_line_fact.csv')[cols]
    f=f.merge(pd.read_csv(DATA/'materials_machines.csv')[['material_id','equipment_ids']],on='material_id',how='left')
    f=f.fillna('')
    s=pd.read_csv(OUT/'scenario_results.csv').query("category=='Combined'")
    slices=[]
    for name,g in s.groupby('scenario',sort=False):
        g=g.set_index('decision')
        a,b=g.loc['Current mix'],g.loc['Qualified backup']
        slices.append(dict(scenario=name,current_ready=a.service_ready_share,backup_ready=b.service_ready_share,
                           delta_cost=b.economic_cost_PKR-a.economic_cost_PKR))
    template=(ROOT/'dashboard_template.html').read_text()
    for filename,title,role in PAGES:
        page=template.replace('@@TITLE@@',title).replace('@@ROLE@@',json.dumps(role)).replace('@@COLS@@',json.dumps(list(f.columns)))
        page=page.replace('@@DATA@@',json.dumps(f.values.tolist(),separators=(',',':'))).replace('@@SCENARIOS@@',json.dumps(slices))
        (TARGET/(filename+'.html')).write_text(page,encoding='utf-8')

if __name__=='__main__':
    build()
