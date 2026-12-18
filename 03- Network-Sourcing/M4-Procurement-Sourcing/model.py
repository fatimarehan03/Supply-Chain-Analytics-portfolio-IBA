"""Generate the synthetic Nishat Mills procurement portfolio (fixed seed 42)."""
from collections import defaultdict
from pathlib import Path
import math
import numpy as np
import pandas as pd
from scipy.optimize import linprog

ROOT = Path(__file__).resolve().parent
BOM, DATA, OUT = [ROOT / p for p in ('00_BOM', '01_Data', '02_Analysis')]
for folder in (DATA, OUT):
    folder.mkdir(exist_ok=True)
rng = np.random.default_rng(42)
ASOF = pd.Timestamp('2026-10-31')
SKU = 'NML-MJ-IND-ST-W32L32'
VERSION = '1.0'
NOTICE = 'Illustrative model built from public information and synthetic data. Not company internal data.'
TABLES = defaultdict(list)

def record(table, **fields):
    TABLES[table].append(fields)

def days(n):
    return pd.Timedelta(days=int(n))

def money(amount):
    return round(float(amount), 2)

def date(value):
    return value.strftime('%Y-%m-%d') if value is not None else ''

def write(frame, path):
    frame.to_csv(path, index=False, encoding='utf-8-sig', float_format='%.6f')

def build_master():
    master = pd.read_csv(BOM / 'material_master.csv').fillna('')
    # Freight uses the service ID already mapped to dispatch in the approved routing.
    service = dict(material_id='SV-FREIGHT', material_name='Contracted domestic dispatch freight',
                   material_class='Outsourced service', stock_uom='shipment', unit_cost_PKR=42000,
                   unit_cost_low_PKR=34000, unit_cost_high_PKR=52000, MOQ=1, order_multiple=1,
                   lead_time_calendar_days=5, criticality='Medium', supplier_category_id='S-FREIGHT',
                   provenance_tag='ASSUMED')
    master = pd.concat([master, pd.DataFrame([service])], ignore_index=True).fillna('')
    links = pd.read_csv(BOM / 'equipment_material_links.csv').groupby('material_id').equipment_id.agg('|'.join)
    master['equipment_ids'] = master.material_id.map(links).fillna('')
    assert master.loc[master.material_class.str.startswith('MRO'), 'equipment_ids'].ne('').all()
    TABLES['materials_machines'] = master.to_dict('records')
    TABLES['product_bom'] = pd.read_csv(BOM / 'bom_lines.csv', dtype={'version':str}).fillna('').to_dict('records')
    for dept, head in [('CUT','Cutting'),('SEW','Sewing'),('WASH','Wet processing'),
                       ('PACK','Packing and dispatch'),('ENG','Maintenance')]:
        record('company_sites_departments', site_department_id='GAR-'+dept, site_id='NML-GAR-01',
               company='Nishat Mills Limited', ticker='NML', department=head,
               location='Assumed garment site, Sheikhupura area', provenance_tag='ASSUMED')
    suppliers = {}
    for cat in master.supplier_category_id.unique():
        for i, suffix in enumerate(('A','B','C')):
            sid = cat+'-'+suffix
            source = ('Interunit' if cat=='S-DENIM' and i==0 else
                      'Import' if cat in ('S-METAL','S-MRO','S-CHEM') and i==2 else 'Local')
            supplier = dict(supplier_id=sid, supplier_label=f'{cat[2:].title()} source {suffix}',
                            sourcing_category=cat, origin=source, currency='USD' if source=='Import' else 'PKR',
                            payment_term_days=[30,45,60][i] if source!='Interunit' else 0,
                            price_multiplier=[1,1.035,1.085][i],
                            approval_status='Qualified', provenance_tag='SYNTHETIC')
            suppliers[sid] = supplier
            TABLES['supplier_master'].append(supplier)
    return master.set_index('material_id'), suppliers

def purchase_plan(master):
    production = pd.read_csv(BOM/'m2_production_daily.csv')
    production['month'] = production.date.str[:7]
    plan = production.groupby('month').target_good_pairs.sum().loc['2024-11':'2026-09'].to_dict()
    forecast = pd.read_csv(BOM/'monthly_requirements.csv')
    plan['2026-10'] = int(forecast.loc[forecast.month=='2026-10','planned_good_production_pairs'].iloc[0])
    assert len(plan)==24
    coeff = pd.read_csv(BOM/'requirements_1000.csv').set_index('material_id').gross_qty.div(1000)
    orders = []
    carry = defaultdict(float)
    for month, pairs in plan.items():
        for mid,m in master.iterrows():
            if mid in coeff:
                gross = pairs*18*coeff[mid]
                if mid in ('PK-CTN','PK-CASELBL'):
                    gross = math.ceil(gross)
                need = max(0,gross-carry[mid])
                count = 24
            elif m.material_class == 'Outsourced service':
                gross = need = math.ceil(pairs*18/2400)
                count = 6
            else:
                high_wear = mid in ('MR-BLADE','MR-NEEDLE','MR-OIL')
                gross = int(rng.integers(16,32) if high_wear else rng.integers(4,12))
                need = max(0,gross-carry[mid])
                count = 3
            orders.append(dict(month=month,material_id=mid,m2_plan_pairs=pairs,scale=18,
                               modeled_good_pairs=pairs*18,gross_requirement=gross,
                               opening_planned_stock=carry[mid],net_requirement=need,count=count))
            if mid in coeff or m.material_class.startswith('MRO'):
                mult = int(m.order_multiple)
                buy = max(int(m.MOQ), math.ceil(need/mult)*mult) if need else 0
                carry[mid] += buy-gross
            else:
                buy = int(need)
            orders[-1].update(planned_purchase_qty=buy, closing_planned_stock=carry[mid])
    # Treat every call-off as one line. MOQ and order multiples apply to the monthly blanket commitment.
    active = [p for p in orders if p['planned_purchase_qty']]
    for p in active:
        p['count'] = min(p['planned_purchase_qty'],p['count'])
    difference = 10000-sum(p['count'] for p in active)
    candidates = sorted([p for p in active if p['material_id'] in coeff],
                        key=lambda p:p['planned_purchase_qty'], reverse=True)
    for i in range(abs(difference)):
        p = candidates[i % len(candidates)]
        p['count'] += 1 if difference>0 else -1
    assert all(0<p['count']<=p['planned_purchase_qty'] for p in active)
    for p in orders:
        if not p['planned_purchase_qty']:
            p['count']=0
        record('material_requirements', **p, bom_version=VERSION, sku_id=SKU,
               uom=master.loc[p['material_id'],'stock_uom'], provenance_tag='DERIVED')
    return active

def run_transactions(master,suppliers,plan):
    contracts = {}
    for mid,m in master.iterrows():
        cat = m.supplier_category_id
        for sid,s in suppliers.items():
            if s['sourcing_category'] != cat:
                continue
            for year, start, end, index in [(24,'2024-10-07','2024-12-31',1),
                       (25,'2025-01-01','2025-12-31',1.045),(26,'2026-01-01','2026-12-31',1.10)]:
                currency = s['currency']
                price = float(m.unit_cost_PKR)*s['price_multiplier']*index/(278 if currency=='USD' else 1)
                cid = f'CT-{mid}-{sid[-1]}-{year}'
                agreement = dict(contract_id=cid, material_id=mid,supplier_id=sid,
                    effective_from=start,effective_to=end,currency=currency,
                    agreement_unit_price=round(price,6), payment_term_days=s['payment_term_days'],
                    volume_threshold_qty=max(2,int(m.MOQ)//4),volume_discount_rate=.03,
                    minimum_blanket_qty=int(m.MOQ),contract_lead_days=int(m.lead_time_calendar_days)+(7 if currency=='USD' else 0),
                    provenance_tag='SYNTHETIC')
                contracts[mid,sid,year] = agreement
                TABLES['contracts_price_agreements'].append(agreement)
    for p in plan:
        mid,month = p['material_id'],p['month']
        m = master.loc[mid]
        cat = m.supplier_category_id
        count = p['count']
        raw = rng.multinomial(int(p['planned_purchase_qty'])-count,rng.dirichlet(np.full(count,5)))
        for j,qty in enumerate(raw+1):
            n = len(TABLES['po_lines'])+1
            k = f'{n:05}'
            pr,prl,rfq,po,pol = ('PR'+k,'RL'+k,'RQ'+k,'PO'+k,'PL'+k)
            dept = ('ENG' if m.material_class.startswith('MRO') else 'WASH' if mid.startswith('IC') else
                    'PACK' if mid.startswith(('PK','SV')) else 'SEW' if mid.startswith('TR') else 'CUT')
            required = pd.Timestamp(month+'-01') + days(12+int(j*16/count))
            method = rng.choice(['Competitive RFQ','Contract call-off','Emergency direct'],p=[.34,.57,.09])
            candidate_count = 3 if method=='Competitive RFQ' else 1
            ids = [cat+'-'+x for x in 'ABC'] if candidate_count==3 else [
                    cat+'-'+rng.choice(list('ABC'),p=[.78,.17,.05] if cat=='S-DENIM' else [.55,.29,.16])]
            pr_date = max(pd.Timestamp('2024-10-07'),required-days(int(m.lead_time_calendar_days)+int(rng.integers(7,22))))
            approval = pr_date+days(rng.integers(1,7))
            issue_rfq = approval+days(1)
            close = issue_rfq+days(rng.integers(3,9) if candidate_count==3 else 1)
            award = close+days(1)
            po_approval = award+days(rng.integers(1,4))
            issue = po_approval+days(1)
            fx_usd = round(278 + (issue.year-2024)*3 + rng.normal(0,2),2)
            bid_records = []
            for sid in ids:
                ct = contracts[mid,sid,issue.year-2000]
                multiplier = rng.uniform(1.04,1.16) if method=='Emergency direct' else rng.uniform(.965,1.025)
                quoted = round(ct['agreement_unit_price']*multiplier,6)
                fx = fx_usd if ct['currency']=='USD' else 1
                tech = float(rng.integers(70,100))
                bid_records.append((sid,ct,quoted,fx,tech))
            min_quote = min(b[2]*b[3] for b in bid_records)
            ranked = []
            for sid,ct,quoted,fx,tech in bid_records:
                bid = rfq+'-'+sid[-1]
                commercial = 100*min_quote/(quoted*fx)
                score = .45*tech+.55*commercial
                record('supplier_bids', bid_id=bid,rfq_id=rfq,supplier_id=sid,bid_date=date(close),
                       quoted_unit_price=quoted,currency=ct['currency'],fx_PKR_per_currency=fx,
                       quoted_lead_days=ct['contract_lead_days'], technical_document='Specification offered')
                ranked.append((score,bid,sid,ct,quoted,fx,tech,commercial))
            score,bid,sid,ct,quoted,fx,_,_ = max(ranked)
            for sc,b,*unused,tech,commercial in ranked:
                record('bid_evaluations',bid_id=b,technical_score=tech,commercial_score=commercial,
                       technical_weight=.45,commercial_weight=.55,weighted_score=sc,selected=int(b==bid))
            s = suppliers[sid]
            unit = round(quoted*fx,6)
            ref = round(ct['agreement_unit_price']*fx,6)
            contracted = method!='Emergency direct'
            disc = ct['volume_discount_rate'] if contracted and qty>=ct['volume_threshold_qty'] else 0
            promised = issue+days(ct['contract_lead_days']+rng.integers(-1,4))
            record('pr_headers',pr_id=pr,created_date=date(pr_date),site_department_id='GAR-'+dept,
                   requester_role=dept+' planner',request_type='Planned call-off' if contracted else 'Urgent call-off')
            record('pr_lines',pr_line_id=prl,pr_id=pr,sku_id=SKU,bom_version=VERSION,material_id=mid,
                   required_by=date(required),requested_qty=int(qty),uom=m.stock_uom,demand_month=month,
                   blanket_id=month+'-'+mid)
            record('pr_approvals',pr_approval_id='PA'+k,pr_id=pr,approval_date=date(approval),
                   approver_role='Budget owner',decision='Approved',budget_code='GAR-'+dept)
            record('rfq_events',rfq_id=rfq,pr_line_id=prl,sourcing_method=method,open_date=date(issue_rfq),
                   close_date=date(close),invited_suppliers=candidate_count,scope='SKU-specific call-off')
            record('sourcing_awards',award_id='AW'+k,bid_id=bid,rfq_id=rfq,award_date=date(award),
                   reason='Highest weighted score' if candidate_count>1 else 'Single-source release')
            record('po_headers',po_id=po,supplier_id=sid,award_id='AW'+k,issue_date=date(issue),
                   currency=ct['currency'],fx_PKR_per_currency=fx,payment_term_days=ct['payment_term_days'],
                   document_type='Interunit transfer' if s['origin']=='Interunit' else 'Purchase order')
            record('po_approval_history',po_approval_id='OA'+k,po_id=po,approval_date=date(po_approval),
                   approval_role='Procurement authority',decision='Approved')
            record('po_lines',po_line_id=pol,po_id=po,pr_line_id=prl,material_id=mid,sku_id=SKU,bom_version=VERSION,
                   ordered_qty=int(qty),uom=m.stock_uom,unit_price_currency=quoted,PO_unit_price_PKR=unit,
                   contract_reference_id=ct['contract_id'],contract_applied=int(contracted),
                   reference_unit_price_PKR=ref,agreed_discount_rate=disc,promised_date=date(promised),
                   criticality=m.criticality,equipment_ids=m.equipment_ids)
            fulfill(k,pol,s,m,qty,unit,ref,disc,ct['payment_term_days'],issue,promised,required,approval,
                    pr_date,issue_rfq,award,po_approval,po,method,candidate_count,contracted,month)

def fulfill(k,pol,s,m,qty,unit,ref,disc,terms,issue,promise,required,approval,pr_date,
            open_rfq,award,po_approval,po,method,bids,contracted,month):
    totals = defaultdict(float)
    source = s['origin']
    parts = [qty]
    if qty>=4 and rng.random()<.23:
        first = max(1,int(qty*rng.uniform(.40,.75)))
        parts = [first,qty-first]
    good_for_service = 0
    stress_ready_qty = 0
    added_lead = math.ceil((promise-issue).days*.25)
    last_receipt = None
    for i, lot in enumerate(parts,1):
        key = f'{k}-{i}'
        noise = int(round(rng.normal(-.8 if s['supplier_id'].endswith('A') else -1.4,3.3)))
        arrival = max(issue+days(2),promise+days(noise+(3 if i==2 else 0)))
        if arrival>ASOF:
            continue
        last_receipt = max(last_receipt or arrival,arrival)
        insp = arrival+days(rng.integers(0,4))
        inspected = insp<=ASOF
        rejected = min(lot,max(1,round(lot*rng.uniform(.012,.08)))) if inspected and rng.random()<.10 else 0
        pending = 0 if inspected else int(lot)
        accepted = int(lot)-rejected-pending
        asn,grn,grl = ('ASN'+key,'GRN'+key,'GRL'+key)
        record('shipments_asn',asn_id=asn,po_line_id=pol,dispatch_date=date(max(issue,arrival-days(2))),
               dispatched_qty=int(lot),mode='Service certificate' if source!='Interunit' and m.stock_uom=='shipment' else 'Road to plant',
               scheduled_arrival=date(promise))
        record('grn_headers',grn_id=grn,asn_id=asn,received_date=date(arrival),receiving_site='NML-GAR-01',
               posting_type='Service entry' if m.stock_uom=='shipment' else 'Goods receipt')
        record('grn_lines',grn_line_id=grl,grn_id=grn,po_line_id=pol,received_qty=int(lot),
               uom=m.stock_uom,accepted_qty=accepted,rejected_qty=rejected,pending_qty=pending)
        record('quality_inspections',inspection_id='QI'+key,grn_line_id=grl,inspection_date=date(insp) if inspected else '',
               accepted_qty=accepted,rejected_qty=rejected,pending_qty=pending,
               disposition='Pending' if pending else 'Partial reject' if rejected and accepted else 'Rejected' if rejected else 'Accepted')
        totals['received_qty'] += lot
        totals['accepted_qty'] += accepted
        totals['rejected_qty'] += rejected
        totals['pending_qty'] += pending
        if arrival<=promise and inspected:
            totals['on_promise_accepted_qty'] += accepted
        if inspected and insp<=required:
            good_for_service += accepted
        if inspected and insp+days(added_lead)<=required:
            stress_ready_qty+=accepted
        if rejected:
            ncr='NC'+key
            informed=insp+days(1)
            ack=informed+days(2)
            response=ack+days(rng.integers(1,6))
            closed=response+days(rng.integers(3,15))
            defect = ('Shade band or shrinkage outside tolerance' if m.name=='DM-DENIM' else
                      'Failed fit or dimensional consumption check' if m.material_class.startswith('MRO') else
                      'Inspection found nonconforming finish, packaging or specification')
            totals['ncr_count'] +=1
            totals['open_ncr_count'] += int(closed>ASOF)
            totals['closed_ncr_days'] += (closed-insp).days if closed<=ASOF else 0
            record('ncr_cases',ncr_id=ncr,inspection_id='QI'+key,opened_date=date(insp),defect_narrative=defect,
                   defect_qty=rejected,status='Closed' if closed<=ASOF else 'Open',
                   resolution_date=date(closed) if closed<=ASOF else '',
                   resolution='Rejected lot segregated and next release retest required' if closed<=ASOF else '')
            for step,when,note in [('Notification',informed,'Quarantine evidence and lot reference sent'),
                    ('Acknowledgement',ack,'Supplier accepted NCR for investigation'),
                    ('Response',response,'Supplier traced lot and proposed additional incoming controls'),
                    ('Corrective action',closed,'Replacement or process verification reviewed before next release')]:
                if when<=ASOF:
                    record('supplier_communications',communication_id=ncr+'-'+step,ncr_id=ncr,
                           event_type=step,event_date=date(when),message=note)
        if not accepted or source=='Interunit':
            continue
        billed_day=insp+days(rng.integers(1,10))
        if billed_day>ASOF:
            continue
        error=rng.choice(['None','Quantity','Discount','Price'],p=[.87,.04,.05,.04])
        if error=='Discount' and not disc:
            error='None'
        billed_qty=accepted+max(1,int(.03*accepted)) if error=='Quantity' else accepted
        invoice_disc=0 if error=='Discount' else disc
        invoice_price=unit*1.035 if error=='Price' else unit
        net=money(billed_qty*invoice_price*(1-invoice_disc))
        expected=money(accepted*unit*(1-disc))
        tax_rate=0.18  # Teaching rate, no claim about legal or supplier-specific treatment.
        tax=money(net*tax_rate)
        iv,il='IV'+key,'IL'+key
        settlement=billed_day+days(rng.integers(6,24))
        resolved=error!='None' and settlement<=ASOF and rng.random()<.79
        correction=money(net-expected) if resolved else 0
        correction_tax=money(correction*tax_rate)
        due=billed_day+days(terms)
        record('invoice_headers',invoice_id=iv,supplier_id=s['supplier_id'],invoice_date=date(billed_day),
               payment_terms_days=terms,due_date=date(due),invoice_currency='PKR',tax_amount_PKR=tax,
               invoice_gross_PKR=money(net+tax))
        record('invoice_lines',invoice_line_id=il,invoice_id=iv,po_line_id=pol,grn_line_id=grl,
               billed_qty=billed_qty,uom=m.stock_uom,billed_unit_price_PKR=round(invoice_price,6),
               invoice_discount_rate=invoice_disc,billed_discount_PKR=money(billed_qty*invoice_price*invoice_disc),
               net_invoice_PKR=net,expected_match_net_PKR=expected,tax_rate=tax_rate)
        if error!='None':
            record('three_way_match_exceptions',exception_id='EX'+key,invoice_line_id=il,exception_type=error,
                   detected_date=date(billed_day),expected_net_PKR=expected,variance_PKR=money(net-expected),
                   status='Resolved' if resolved else 'On hold',resolved_date=date(settlement) if resolved else '')
            totals['invoice_mismatch_count'] += 1
            totals['open_mismatch_count'] += int(not resolved)
        if resolved:
            record('credit_debit_notes',note_id='CN'+key,invoice_line_id=il,note_type='Credit',
                   posting_date=date(settlement),net_reduction_PKR=correction,tax_reduction_PKR=correction_tax,
                   reason=error+' overcharge correction')
        payable=money(net+tax-correction-correction_tax)
        paid=0
        if error=='None' or resolved:
            pay_on=max(billed_day,due+days(rng.integers(-9,17)),settlement if resolved else billed_day)
            partial=rng.random()<.19
            schedules=[(pay_on,money(payable*.65)),(pay_on+days(13),money(payable-money(payable*.65)))] if partial else [(pay_on,payable)]
            for idx,(when,value) in enumerate(schedules,1):
                if when<=ASOF:
                    pay=f'PY{key}-{idx}'
                    record('payment_headers',payment_id=pay,supplier_id=s['supplier_id'],payment_date=date(when),
                           payment_method='Electronic transfer',currency='PKR',payment_PKR=value)
                    record('payment_allocations',allocation_id='AL'+pay,payment_id=pay,invoice_id=iv,
                           allocated_PKR=value)
                    paid+=value
        totals['invoiced_net_PKR']+=net
        totals['credit_net_PKR']+=correction
        totals['ap_gross_PKR']+=payable
        totals['paid_PKR']+=paid
        totals['overdue_PKR']+=money(payable-paid) if due<ASOF else 0
        totals['invoiced_reference_PKR']+=money(accepted*ref)
        totals['expected_invoice_net_PKR']+=expected
        totals['agreed_invoice_discount_PKR']+=money(accepted*unit*disc)
        totals['realized_invoice_discount_PKR']+=money(accepted*unit*disc if error=='Discount' and resolved else min(accepted,billed_qty)*unit*invoice_disc)
    open_qty=int(qty-totals['received_qty'])
    eligible=int(promise<=ASOF)
    required_due=int(required<=ASOF)
    committed=money(qty*unit*(1-disc))
    record('p2p_po_line_fact',po_line_id=pol,po_id=po,sku_id=SKU,bom_version=VERSION,material_id=m.name,
           category=m.material_class,sourcing_category=m.supplier_category_id,supplier_id=s['supplier_id'],
           origin=source,demand_month=month,issue_month=date(issue)[:7],issue_date=date(issue),
           required_by=date(required),promised_date=date(promise),last_receipt_date=date(last_receipt),
           criticality=m.criticality,uom=m.stock_uom,ordered_qty=int(qty),open_qty=open_qty,
           pr_approval_days=(approval-pr_date).days,pr_to_po_days=(issue-pr_date).days,
           rfq_to_award_days=(award-open_rfq).days,po_approval_days=(issue-po_approval).days,
           sourcing_method=method,bid_count=bids,competitive_flag=int(bids>1),contract_applied=int(contracted),
           promise_due=eligible,otif_pass=int(eligible and totals['on_promise_accepted_qty']==qty),
           required_due=required_due,ready_by_need=int(required_due and good_for_service==qty),
           ready_by_need_qty=good_for_service,lead_stress_ready=int(required_due and stress_ready_qty==qty),critical_at_risk=int(required_due and m.criticality=='High' and good_for_service<qty),
           lead_variance_days=(last_receipt-promise).days if open_qty==0 else None,
           delay_driver=('Not yet due' if not required_due else 'Ready to need' if good_for_service==qty else
                         'Promised after need' if promise>required else 'Open inbound' if open_qty else
                         'Receipt after need' if last_receipt and last_receipt>required else 'QA hold or rejection'),
           open_line=int(open_qty>0),ordered_transfer_value_PKR=committed if source=='Interunit' else 0,
           external_commitment_PKR=committed if source!='Interunit' else 0,
           price_variance_PKR=money(qty*(unit-ref)) if source!='Interunit' else 0,
           negotiated_savings_PKR=money(qty*ref-committed) if source!='Interunit' else 0,
           realized_savings_PKR=money(totals['invoiced_reference_PKR']-totals['invoiced_net_PKR']+totals['credit_net_PKR']),
           leakage_PKR=money(totals['invoiced_net_PKR']-totals['credit_net_PKR']-totals['expected_invoice_net_PKR']),
           external_actual_net_PKR=money(totals['invoiced_net_PKR']-totals['credit_net_PKR']),
           ap_balance_PKR=money(totals['ap_gross_PKR']-totals['paid_PKR']),
           provenance_tag='DERIVED from SYNTHETIC transaction events',**{key:money(val) for key,val in totals.items()})

def scenario_analysis(f):
    """Stress a fixed sourcing split for denim, metal trims and maintenance inputs."""
    exposures=[]
    for category in ('S-DENIM','S-METAL','S-MRO'):
        g=f[f.sourcing_category==category].copy()
        g['committed']=g.external_commitment_PKR+g.ordered_transfer_value_PKR
        # Compare sums of value, since physical units differ within metal and maintenance.
        shares=g.groupby(g.supplier_id.str[-1]).committed.sum()/g.committed.sum()
        for variant in 'ABC':
            sub=g[g.supplier_id.str.endswith(variant)]
            ratio=sub.ready_by_need.sum()/sub.required_due.sum()
            exposures.append(dict(category=category,source=variant,current_share=shares[variant],
                                  base_ready_rate=ratio,spend_basis_PKR=g.committed.sum(),
                                  doubled_defect_ready_rate=ratio*(1-sub.rejected_qty.gt(0).mean()),
                                  lead_stress_ready_rate=sub.lead_stress_ready.sum()/sub.required_due.sum(),
                                  avg_price_index={'A':1,'B':1.035,'C':1.085}[variant],
                                  import_flag=int(category!='S-DENIM' and variant=='C')))
    assumptions=pd.DataFrame(exposures)
    rows=[]
    policy=[]
    stresses=['Baseline','Supplier failure','FX +15%','Material cost +12%',
              'Defect rate doubles','Promised lead time +25%']
    for cat, g in assumptions.groupby('category',sort=False):
        current=g.current_share.to_numpy()
        index=g.avg_price_index.to_numpy()
        # Expected economics includes readiness penalty and a 15% planning weight on outage.
        ready=g.base_ready_rate.to_numpy()
        service_penalty=1.50
        outage_weight=.15
        objective=index+service_penalty*(1-ready)
        outage_a=.35*1.28+service_penalty*(1-.35*.8*ready[1])
        objective[0]=(1-outage_weight)*objective[0]+outage_weight*outage_a
        lp=linprog(objective,A_eq=[[1,1,1]],b_eq=[1],
                   bounds=[(.45,.55),(.22,.45),(0,.20)],method='highs')
        assert lp.success
        improved=lp.x
        budget=g.spend_basis_PKR.iloc[0]/(current@index)
        for suffix,old,new,rd in zip('ABC',current,improved,ready):
            policy.append(dict(category=cat,source=suffix,current_share=old,improved_share=new,ready_rate=rd))
        for case in stresses:
            for plan,share in [('Current mix',current),('Qualified backup',improved)]:
                unit=index.copy()
                availability=ready.copy()
                replacement_share=0
                if case=='Supplier failure':
                    replacement_share=.35*share[0]
                    unit[0]=.35*1.28
                    availability[0]=.35*ready[1]*.8
                elif case=='FX +15%':
                    unit*=1+.15*g.import_flag.to_numpy()
                elif case=='Material cost +12%':
                    unit*=1.12
                elif case=='Defect rate doubles':
                    availability=g.doubled_defect_ready_rate.to_numpy()
                elif case=='Promised lead time +25%':
                    availability=g.lead_stress_ready_rate.to_numpy()
                service=float(share@availability)
                cash=float(budget*(share@unit))
                risk_adjusted=cash+budget*service_penalty*(1-service)
                rows.append(dict(category=cat,scenario=case,decision=plan,procurement_PKR=cash,
                                 service_ready_share=service,economic_cost_PKR=risk_adjusted,
                                 emergency_replacement_share=replacement_share,exposure_basis_PKR=budget))
    results=pd.DataFrame(rows)
    combined=[]
    for (case,plan),g in results.groupby(['scenario','decision'],sort=False):
        combined.append(dict(category='Combined',scenario=case,decision=plan,procurement_PKR=g.procurement_PKR.sum(),
                             service_ready_share=np.average(g.service_ready_share,weights=g.exposure_basis_PKR),
                             economic_cost_PKR=g.economic_cost_PKR.sum(),emergency_replacement_share=np.average(
                                 g.emergency_replacement_share,weights=g.exposure_basis_PKR),
                             exposure_basis_PKR=g.exposure_basis_PKR.sum()))
    results=pd.concat([results,pd.DataFrame(combined)],ignore_index=True)
    write(assumptions,OUT/'scenario_inputs.csv')
    write(pd.DataFrame(policy),OUT/'sourcing_allocation.csv')
    write(results,OUT/'scenario_results.csv')
    combined=results[results.category=='Combined'].pivot(index='scenario',columns='decision',values='economic_cost_PKR')
    normal=combined.loc['Baseline','Qualified backup']-combined.loc['Baseline','Current mix']
    outage=combined.loc['Supplier failure','Qualified backup']-combined.loc['Supplier failure','Current mix']
    b_extra=0
    for cat,g in assumptions.groupby('category'):
        old=g.current_share.to_numpy()
        b_new=next(p['improved_share'] for p in policy if p['category']==cat and p['source']=='B')
        basis=g.spend_basis_PKR.iloc[0]/(old@g.avg_price_index.to_numpy())
        b_extra+=basis*(b_new-old[1])
    assumed_weight=.15
    expected_delta=(1-assumed_weight)*normal+assumed_weight*outage
    write(pd.DataFrame([dict(normal_increment_PKR=normal,outage_increment_PKR=outage,
                             expected_increment_PKR=expected_delta,
                             extra_B_price_index_break_even=-expected_delta/b_extra,
                             assumed_outage_probability=assumed_weight)]),OUT/'recommendation_threshold.csv')

def validate(frames):
    import sqlite3
    tests=[]
    def check(name,condition):
        tests.append(dict(test=name,result='PASS' if condition else 'FAIL'))
    f=frames['p2p_po_line_fact']
    d=frames
    check('Exactly 10,000 unique PO-line fact keys',len(f)==10000 and f.po_line_id.is_unique)
    check('At least 130 schema fields',sum(len(frame.columns) for frame in frames.values())>=130)
    for table,frame in frames.items():
        if table not in ('material_requirements','product_bom','bid_evaluations') and frame.columns[0].endswith('_id'):
            check(table+' primary key',frame.iloc[:,0].is_unique and frame.iloc[:,0].notna().all())
    fks = '''
    contracts_price_agreements material_id materials_machines material_id
    contracts_price_agreements supplier_id supplier_master supplier_id
    pr_headers site_department_id company_sites_departments site_department_id
    pr_lines pr_id pr_headers pr_id
    pr_lines material_id materials_machines material_id
    pr_approvals pr_id pr_headers pr_id
    rfq_events pr_line_id pr_lines pr_line_id
    supplier_bids rfq_id rfq_events rfq_id
    supplier_bids supplier_id supplier_master supplier_id
    bid_evaluations bid_id supplier_bids bid_id
    sourcing_awards bid_id supplier_bids bid_id
    sourcing_awards rfq_id rfq_events rfq_id
    po_headers supplier_id supplier_master supplier_id
    po_headers award_id sourcing_awards award_id
    po_lines po_id po_headers po_id
    po_lines pr_line_id pr_lines pr_line_id
    po_lines contract_reference_id contracts_price_agreements contract_id
    po_approval_history po_id po_headers po_id
    shipments_asn po_line_id po_lines po_line_id
    grn_headers asn_id shipments_asn asn_id
    grn_lines grn_id grn_headers grn_id
    grn_lines po_line_id po_lines po_line_id
    quality_inspections grn_line_id grn_lines grn_line_id
    ncr_cases inspection_id quality_inspections inspection_id
    supplier_communications ncr_id ncr_cases ncr_id
    invoice_headers supplier_id supplier_master supplier_id
    invoice_lines invoice_id invoice_headers invoice_id
    invoice_lines po_line_id po_lines po_line_id
    invoice_lines grn_line_id grn_lines grn_line_id
    three_way_match_exceptions invoice_line_id invoice_lines invoice_line_id
    credit_debit_notes invoice_line_id invoice_lines invoice_line_id
    payment_headers supplier_id supplier_master supplier_id
    payment_allocations payment_id payment_headers payment_id
    payment_allocations invoice_id invoice_headers invoice_id
    p2p_po_line_fact po_line_id po_lines po_line_id
    '''
    for line in fks.strip().splitlines():
        a,b,c,e=line.split()
        check(f'{a}.{b} → {c}.{e}',d[a][b].isin(d[c][e]).all())
    check('SKU/BOM lineage and material units',f.sku_id.eq(SKU).all() and f.bom_version.eq(VERSION).all() and
          f.uom.eq(f.material_id.map(d['materials_machines'].set_index('material_id').stock_uom)).all())
    check('POs never precede PR and issue by snapshot',f.pr_to_po_days.gt(0).all() and
          f.issue_date.le(date(ASOF)).all())
    lifecycle=(d['pr_lines'].merge(d['pr_headers'],on='pr_id').merge(d['pr_approvals'],on='pr_id')
               .merge(d['rfq_events'],on='pr_line_id').merge(d['sourcing_awards'],on='rfq_id')
               .merge(d['po_headers'],on='award_id').merge(d['po_approval_history'],on='po_id'))
    sequence=['created_date','approval_date_x','open_date','close_date','award_date','approval_date_y','issue_date']
    check('PR → approval → RFQ → award → PO chronology',
          all(lifecycle[a].le(lifecycle[b]).all() for a,b in zip(sequence,sequence[1:])))
    receiving=(d['grn_lines'].merge(d['grn_headers'],on='grn_id')
               .merge(d['shipments_asn'],on=['asn_id','po_line_id']).merge(f[['po_line_id','issue_date']],on='po_line_id'))
    check('Issue ≤ dispatch ≤ receipt ≤ snapshot',
          (receiving.issue_date.le(receiving.dispatch_date)&receiving.dispatch_date.le(receiving.received_date)&
           receiving.received_date.le(date(ASOF))).all())
    billing=(d['invoice_lines'].merge(d['invoice_headers'],on='invoice_id')
             .merge(d['quality_inspections'][['grn_line_id','inspection_date']],on='grn_line_id'))
    cash=(d['payment_allocations'].merge(d['payment_headers'],on='payment_id')
          .merge(d['invoice_headers'][['invoice_id','invoice_date']],on='invoice_id'))
    check('Inspection ≤ invoicing ≤ payment where applicable',
          billing.inspection_date.ne('').all() and billing.inspection_date.le(billing.invoice_date).all() and
          cash.invoice_date.le(cash.payment_date).all() and cash.payment_date.le(date(ASOF)).all())
    valid=f[['ordered_qty','received_qty','accepted_qty','rejected_qty','pending_qty','open_qty']].ge(0).all().all()
    check('Nonnegative quantity and receipt partition',valid and
          (f.received_qty==f.accepted_qty+f.rejected_qty+f.pending_qty).all() and
          (f.ordered_qty==f.received_qty+f.open_qty).all())
    plan=d['material_requirements'].set_index(['month','material_id']).planned_purchase_qty
    actual=f.groupby(['demand_month','material_id']).ordered_qty.sum().reindex(plan.index,fill_value=0)
    check('Call-off volume exactly matches the BOM/MRO plan',np.allclose(plan,actual))
    check('Nonnegative AP and overdue subset',f.ap_balance_PKR.ge(0).all() and
          f.overdue_PKR.le(f.ap_balance_PKR+.005).all())
    check('Deliberately retained open, pending and unpaid events',
          f.open_line.sum()>0 and f.pending_qty.sum()>0 and f.overdue_PKR.sum()>0)
    check('Interunit transfer excluded from external AP and commitment',
          f.loc[f.origin=='Interunit',['ap_gross_PKR','external_commitment_PKR']].eq(0).all().all())
    check('Line item matches originating PR and PO header supplier owns selected bid',
          d['po_lines'].merge(d['pr_lines'],on='pr_line_id').eval(
              "material_id_x == material_id_y and uom_x == uom_y").all() and
          lifecycle.merge(d['supplier_bids'],on='bid_id').eval("supplier_id_x == supplier_id_y").all())
    ce=d['po_lines'].merge(d['po_headers'],on='po_id').merge(
        d['contracts_price_agreements'],left_on='contract_reference_id',right_on='contract_id')
    check('Contract item, supplier, validity and discount eligibility',
          (ce.material_id_x.eq(ce.material_id_y)&ce.supplier_id_x.eq(ce.supplier_id_y)&
           ce.issue_date.ge(ce.effective_from)&ce.issue_date.le(ce.effective_to)&
           (ce.agreed_discount_rate.eq(0)|((ce.ordered_qty.ge(ce.volume_threshold_qty))&
             ce.contract_applied.eq(1)))).all())
    grants=d['payment_allocations'].groupby('payment_id').allocated_PKR.sum()
    check('Each payment header reconciles to its allocation total',
          np.allclose(d['payment_headers'].set_index('payment_id').payment_PKR.sort_index(),
                      grants.sort_index(),atol=.005,rtol=0))
    check('No invoice exceeds paying limits after posted credits',
          cash.groupby('invoice_id').allocated_PKR.sum().sub(
              d['invoice_headers'].set_index('invoice_id').invoice_gross_PKR).dropna().le(.005).all())
    with sqlite3.connect(':memory:') as con:
        names=['po_lines','po_headers','invoice_headers','invoice_lines','credit_debit_notes','payment_allocations','grn_lines']
        for name in names:
            d[name].to_sql(name,con,index=False)
        sql_checks=[
            ('External commitment PKR','external_commitment_PKR',
             "SELECT SUM(ROUND(ordered_qty*PO_unit_price_PKR*(1-agreed_discount_rate),2)) FROM po_lines JOIN po_headers USING(po_id) WHERE document_type='Purchase order'"),
            ('Net invoiced PKR','external_actual_net_PKR',
             'SELECT (SELECT SUM(net_invoice_PKR) FROM invoice_lines)-(SELECT SUM(net_reduction_PKR) FROM credit_debit_notes)'),
            ('Closing AP PKR','ap_balance_PKR',
             'SELECT (SELECT SUM(invoice_gross_PKR) FROM invoice_headers)-(SELECT SUM(net_reduction_PKR+tax_reduction_PKR) FROM credit_debit_notes)-(SELECT SUM(allocated_PKR) FROM payment_allocations)')]
        checked=[]
        for name,col,query in sql_checks:
            independently=con.execute(query).fetchone()[0]
            fact=f[col].sum()
            delta=independently-fact
            # SQLite and Python may round half-cents differently for PO commitment.
            tolerance=.10 if col=='external_commitment_PKR' else .01
            check('Independent SQL: '+name,abs(delta)<=tolerance)
            checked.append(dict(metric=name,normalized_SQL_PKR=independently,python_fact_PKR=fact,
                                delta_PKR=delta,tolerance_PKR=tolerance,SQL=query))
    write(pd.DataFrame(checked),OUT/'independent_checks.csv')
    write(pd.DataFrame(tests),OUT/'validation.csv')
    assert all(t['result']=='PASS' for t in tests), [t for t in tests if t['result']=='FAIL']

def main():
    master,suppliers=build_master()
    run_transactions(master,suppliers,purchase_plan(master))
    frames={name:pd.DataFrame(rows) for name,rows in TABLES.items()}
    f=frames['p2p_po_line_fact']
    numeric = f.select_dtypes('number').columns.drop('lead_variance_days')
    f[numeric] = f[numeric].fillna(0)
    validate(frames)
    for name,frame in frames.items():
        write(frame,DATA/(name+'.csv'))
    amounts=['external_commitment_PKR','external_actual_net_PKR','ap_balance_PKR','overdue_PKR']
    scores=[]
    total=f.external_commitment_PKR.sum()
    for (supplier,origin),g in f.groupby(['supplier_id','origin']):
        otif=g.otif_pass.sum()/g.promise_due.sum()
        inspected = g.received_qty-g.pending_qty
        quality=(g.loc[inspected.gt(0),'accepted_qty']/inspected[inspected.gt(0)]).mean()
        spend=g.external_commitment_PKR.sum()
        risk='Strategic continuity' if supplier.startswith('S-DENIM') else 'Critical supply' if g.critical_at_risk.sum()/len(g)>.13 else 'Routine'
        scores.append(dict(supplier_id=supplier,origin=origin,lines=len(g),otif=otif,quality_acceptance=quality,
                           assessed_same_item_uom=int(g.material_id.nunique()==1),otif_risk_score=(1-otif)*100,
                           mean_lead_variance_days=g.lead_variance_days.mean(),spend_share=spend/total,
                           segment=risk,open_ncr=g.open_ncr_count.sum(),**{a:g[a].sum() for a in amounts}))
    write(pd.DataFrame(scores),OUT/'supplier_scorecard.csv')
    scenario_analysis(f)
    write(pd.DataFrame([(name,len(frame),len(frame.columns)) for name,frame in frames.items()],
                       columns=['table','rows','fields']),OUT/'table_counts.csv')
    print('Validated and exported',len(f),'PO lines across',len(frames),'linked and analytical tables.')

if __name__=='__main__':
    main()
