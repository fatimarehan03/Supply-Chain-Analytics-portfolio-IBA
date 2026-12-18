"""Render the three dashboard exports and the two-page executive recommendation."""
import math
import pandas as pd
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from model import ROOT, DATA, OUT, NOTICE

DOC=ROOT/'04_Documentation'
DASH=ROOT/'03_Dashboards'
NAVY='#112f43'
TEAL='#146b64'
BLUE='#356aa4'
RUST='#a24e36'
MUTED='#4d6574'
PALE='#eaf1f4'
URL='https://github.com/fatimarehan03/Supply-Chain-Analytics-portfolio-IBA/tree/main'
F=pd.read_csv(DATA/'p2p_po_line_fact.csv')
S=pd.read_csv(OUT/'scenario_results.csv').query("category=='Combined'")
SUP=pd.read_csv(OUT/'supplier_scorecard.csv')
M=F.groupby('demand_month')
TOTAL=F.select_dtypes('number').sum()

def money(x): return f'{x/1e6:,.2f}'
def pct(x): return f'{x:.1%}'
def integer(x): return f'{x:,.0f}'
def total(k): return TOTAL[k]
def amt(k): return money(total(k))

class Page:
    def __init__(self,c,size):
        self.c,self.w,self.h=c,*size

    def box(self,x,y,w,h,shade):
        self.c.setFillColor(colors.HexColor(shade))
        self.c.rect(x,self.h-y-h,w,h,stroke=0,fill=1)

    def txt(self,x,y,text,size=10,color=NAVY,bold=False):
        self.c.setFillColor(colors.HexColor(color))
        self.c.setFont('Helvetica-Bold' if bold else 'Helvetica',size)
        self.c.drawString(x,self.h-y,text)

    def para(self,x,y,text,width,size=10,color=NAVY):
        p=Paragraph(text,ParagraphStyle('body',fontName='Helvetica',fontSize=size,
                                        leading=size*1.34,textColor=colors.HexColor(color)))
        _,h=p.wrap(width,400)
        p.drawOn(self.c,x,self.h-y-h)
        return y+h

    def header(self,title,kicker):
        self.box(0,0,self.w,101,NAVY)
        self.txt(28,24,kicker,9,'#d6e8ef',True)
        self.txt(28,55,title,23,'#ffffff',True)
        self.txt(28,75,"Nishat Mills Limited (NML) | Men's 100% cotton indigo denim jeans",10,'#ffffff')
        self.txt(28,91,NOTICE,8,'#d6e8ef')

    def footer(self,index,text):
        self.box(27,self.h-34,self.w-54,.6,'#c9d6df')
        self.txt(28,self.h-19,text,8,MUTED)
        self.txt(self.w-41,self.h-19,str(index),8,MUTED,True)

    def section(self,x,y,title):
        self.txt(x,y,title,13,NAVY,True)

    def table(self,x,y,headers,rows,widths,row_h=19):
        self.box(x,y,sum(widths),row_h,NAVY)
        offset=x
        for val,w in zip(headers,widths):
            self.txt(offset+6,y+row_h-6,val,8,'#ffffff',True)
            offset+=w
        for index,row in enumerate(rows,1):
            top=y+index*row_h
            self.box(x,top,sum(widths),row_h,PALE if index%2 else '#f7f9fa')
            offset=x
            for val,w in zip(row,widths):
                self.txt(offset+6,top+row_h-6,str(val),8)
                offset+=w
        return y+(len(rows)+1)*row_h

    def trend(self,x,y,w,h,series):
        charts=[(name,list(values)) for name,values in series]
        values=[v for _,arr in charts for v in arr if math.isfinite(v)]
        top=max(1,max(values))*1.08
        base=min(0,min(values))*1.08
        cy=lambda v: self.h-(y+h-(v-base)/(top-base)*h)
        for k in range(3):
            val=base+(top-base)*k/2
            self.c.setStrokeColor(colors.HexColor('#d8e3e9'))
            self.c.line(x+30,cy(val),x+w,cy(val))
            self.txt(x,y+h-h*k/2+3,f'{val:.1f}',7,MUTED)
        months=list(M.groups)
        xx=lambda i:x+32+(w-36)*i/(len(months)-1)
        for i,month in enumerate(months):
            if i%5==0 or i==len(months)-1:
                self.txt(xx(i)-10,y+h+13,month,7,MUTED)
        for j,(label,arr) in enumerate(charts):
            color=[TEAL,BLUE,RUST][j]
            self.c.setStrokeColor(colors.HexColor(color))
            self.c.setLineWidth(1.45)
            for i in range(1,len(arr)):
                if math.isfinite(arr[i-1]) and math.isfinite(arr[i]):
                    self.c.line(xx(i-1),cy(arr[i-1]),xx(i),cy(arr[i]))
            self.txt(x+4+j*133,y+h+29,label,8,color,True)

def comparison():
    result=[]
    for case,g in S.groupby('scenario',sort=False):
        g=g.set_index('decision')
        a,b=g.loc['Current mix'],g.loc['Qualified backup']
        result.append((case,a,b))
    return result

def dashboards():
    size=landscape(A4)
    c=canvas.Canvas(str(DASH/'Dashboard_Exports.pdf'),pagesize=size)
    c.setTitle('Milestone 4 | Procurement dashboard exports')
    matches=F[F.open_mismatch_count.gt(0)].nlargest(4,'leakage_PKR')
    drivers=F[F.ready_by_need.eq(0)].groupby('delay_driver')
    spares=F[F.category.eq('MRO spare')&F.critical_at_risk.eq(1)].sort_values('required_by',ascending=False).head(4)
    top=SUP.nlargest(3,'external_commitment_PKR')
    configs=[
        ('Procurement Manager',[
         ('PR to PO',f"{F.pr_to_po_days.mean():.1f} d"),('Competitive RFQs',pct(F.competitive_flag.mean())),
         ('Contract compliance',pct(F.contract_applied.mean())),('Supplier OTIF',pct(total('otif_pass')/total('promise_due'))),
         ('Leakage · PKR m',amt('leakage_PKR'))],
         'Negotiated versus realised savings · PKR m',[(k,M[v].sum()/1e6) for k,v in
          [('Negotiated','negotiated_savings_PKR'),('Realised','realized_savings_PKR'),('Leakage','leakage_PKR')]],
         'Largest external suppliers',['Supplier','Commit PKR m','OTIF','Open NCR'],
         [(r.supplier_id,money(r.external_commitment_PKR),pct(r.otif),r.open_ncr) for r in top.itertuples()],[78,76,57,69],
         'Highest-leakage unresolved match exceptions',['PO line','Supplier','Item','Leakage PKR','Open match','Open NCR'],
         [(r.po_line_id,r.supplier_id,r.material_id,integer(r.leakage_PKR),int(r.open_mismatch_count),int(r.open_ncr_count))
          for r in matches.itertuples()],[95,130,140,130,115,120],
         f"Escalate {integer(total('open_mismatch_count'))} open invoice matches. Check discount eligibility at release and preserve the AP blocking control."),
        ('Chief Operating Officer',[
         ('Ready to need',pct(total('ready_by_need')/total('required_due'))),('Critical late lines',integer(total('critical_at_risk'))),
         ('Open order lines',integer(total('open_line'))),('Open NCR',integer(total('open_ncr_count'))),
         ('Mean closed NCR cycle',f"{total('closed_ncr_days')/(total('ncr_count')-total('open_ncr_count')):.1f} d")],
         'Production readiness and supplier delivery · %',[
          ('Ready to need',100*M.ready_by_need.sum()/M.required_due.sum()),('OTIF',100*M.otif_pass.sum()/M.promise_due.sum())],
         'Cross-functional bottlenecks',['Delay driver','Lines','Critical'],
         [(k,len(g),int(g.critical_at_risk.sum())) for k,g in sorted(drivers,key=lambda v:-len(v[1]))],[144,65,71],
         'Critical machine-spare call-offs that missed need',['PO line','Item','Supplier','Need date','Delay driver'],
         [(r.po_line_id,r.material_id,r.supplier_id,r.required_by,r.delay_driver) for r in spares.itertuples()],
         [100,140,115,125,250],
         'Align firm promises to the cut and sewing schedule, then triage washer and dryer spares with Maintenance and Quality.'),
        ('Chief Executive Officer',[
         ('Commitment · PKR m',amt('external_commitment_PKR')),('Net invoiced · PKR m',amt('external_actual_net_PKR')),
         ('Paid · PKR m',amt('paid_PKR')),('Closing AP · PKR m',amt('ap_balance_PKR')),('Overdue AP · PKR m',amt('overdue_PKR'))],
         'External commitments and net invoices · PKR m',[
          ('Committed',M.external_commitment_PKR.sum()/1e6),('Net invoiced',M.external_actual_net_PKR.sum()/1e6)],
         'Top overdue balances',['Supplier','Closing AP m','Overdue AP m'],
         [(r.supplier_id,money(r.ap_balance_PKR),money(r.overdue_PKR)) for r in SUP.nlargest(4,'overdue_PKR').itertuples()],
         [86,94,100],
         'Continuity stress tests · full modeled denim, metal trim and MRO scope',
         ['Scenario','Current ready','Backup ready','Economic cost change PKR m'],
         [(name,pct(a.service_ready_share),pct(b.service_ready_share),money(b.economic_cost_PKR-a.economic_cost_PKR))
          for name,a,b in comparison()],[243,137,137,213],
         f"Pilot qualified backup capacity. The top three external suppliers account for {pct(top.spend_share.sum())} of external commitments.")
    ]
    for i,(title,cards,chart_name,series,rank_name,rh,rows,rw,ex_name,eh,ex,ew,action) in enumerate(configs,1):
        p=Page(c,size)
        p.header(title,'MGT-353 | PROCUREMENT AND SOURCING | 31 OCTOBER 2026')
        cw=(p.w-56-4*9)/5
        for j,(label,value) in enumerate(cards):
            x=28+j*(cw+9)
            p.box(x,116,cw,49,PALE)
            p.txt(x+8,132,label,8,MUTED)
            p.txt(x+8,153,value,17,TEAL,True)
        p.section(28,188,chart_name)
        p.trend(28,201,470,117,series)
        p.section(529,188,rank_name)
        p.table(529,201,rh,rows,rw)
        p.section(28,375,ex_name)
        p.table(28,388,eh,ex,ew,17)
        p.para(28,514,'<b>Decision.</b> '+action,p.w-56,10)
        p.footer(i,'All demand cohorts | HTML companions provide month, supplier, category and origin slicers.')
        c.showPage()
    c.save()

def recommendation():
    c=canvas.Canvas(str(DOC/'Management_Recommendation.pdf'),pagesize=A4)
    c.setTitle('Management Recommendation | Nishat Mills Limited | Milestone 4')
    p=Page(c,A4)
    p.header('Management recommendation','IBA KARACHI | MGT-353 | FATIMA REHAN | ERP 29142')
    width=p.w-56
    threshold=pd.read_csv(OUT/'recommendation_threshold.csv').iloc[0]
    base, fail=comparison()[:2]
    p.section(28,128,'Pilot a qualified secondary source')
    y=p.para(28,140,'Approve a gated pilot for denim, metal trims and critical MRO. Ring-fence a '
             '55% primary and 45% qualified local backup target in each modeled category, subject to SKU '
             'compatibility and capacity. Keep source C available for approved items where it has unique capability. '
             'Release a trial lot only after QA passes shade, width and shrinkage for denim, fit and finish for '
             'metal trims, and OEM compatibility for spares.',width)
    p.section(28,y+23,'Source-to-pay evidence')
    y=p.table(28,y+36,['Metric at 31 October 2026','Result','Interpretation'],[
        ('External commitment','PKR '+amt('external_commitment_PKR')+'m','Net of agreed PO discounts'),
        ('Net invoices and external cash paid','PKR '+amt('external_actual_net_PKR')+'m / '+amt('paid_PKR')+'m','Paid includes modeled tax'),
        ('Closing and overdue AP','PKR '+amt('ap_balance_PKR')+'m / '+amt('overdue_PKR')+'m','Resolve holds before payment'),
        ('Negotiated and realised savings','PKR '+amt('negotiated_savings_PKR')+'m / '+amt('realized_savings_PKR')+'m','Ordered and invoiced bases differ'),
        ('Residual invoice leakage','PKR '+amt('leakage_PKR')+'m','After credits versus matched value'),
        ('OTIF and ready to production need',pct(total('otif_pass')/total('promise_due'))+' / '+pct(total('ready_by_need')/total('required_due')),'Supplier promise versus plant need'),
        ('Interunit denim transfer value','PKR '+amt('ordered_transfer_value_PKR')+'m','Separate shadow valuation'),
    ],[201,162,175],20)
    p.section(28,y+24,'What changes under stress')
    y=p.table(28,y+36,['Standalone scenario','Current ready','Backup ready','Cash ∆ PKR m','Economic ∆ PKR m'],
        [(name,pct(a.service_ready_share),pct(b.service_ready_share),money(b.procurement_PKR-a.procurement_PKR),
          money(b.economic_cost_PKR-a.economic_cost_PKR)) for name,a,b in comparison()],
        [155,82,82,98,121],18)
    p.para(28,y+10,'Deltas are qualified backup less current mix. Outage cash can be lower under current sourcing because more volume goes unfilled. '
           'Economic cost adds the modeled production-readiness penalty. Scenario amounts are exposure-weighted and include transfer value.',width,9)
    p.footer(1,'Milestone 4 | Synthetic transaction snapshot and separate sourcing stress model')
    c.showPage()
    p=Page(c,A4)
    p.header('Pilot controls and decision limits','IBA KARACHI | MGT-353 | FATIMA REHAN | ERP 29142')
    y=126
    blocks=[
        ('Procurement Manager | First 30 days',
         f"Confirm local source B qualification and quote capacity against the three affected categories. Review the "
         f"{integer(total('open_mismatch_count'))} open three-way match exceptions and run an exception check on every "
         "eligible call-off discount. Document off-contract approvals and review supplier OTIF and lead-time variance weekly."),
        ('COO and Quality | Next production cycle',
         "Use the production need date to review PO promises with buyers. Most misses originated with a promise after need. Reserve "
         "time for receipt inspection and protect washer seals, dryer belts and cutting spares with category-specific escalation. "
         "Track corrective-action acknowledgement and closure before increasing the alternate award."),
        ('CEO and Finance | Monthly gate',
         f"Approve the pilot against a commercial limit and weekly service results. Review the PKR {amt('overdue_PKR')}m "
         "overdue register by supplier, retain controls for match holds, and segregate internal transfer values from AP. "
         "Use cleared obligations and open orders to manage the cash forecast."),
        ('What could reverse the decision',
         f"The two-state comparison weights primary-source failure at 15%. The specified mix saves PKR "
         f"{money(-threshold.expected_increment_PKR)}m on risk-adjusted cost at that weight. An added B price index of "
         f"{threshold.extra_B_price_index_break_even*100:.1f} percentage points relative to the A reference reverses the fixed mix "
         f"on expected economic cost, all else equal. This is a total B premium of about "
         f"{(0.035+threshold.extra_B_price_index_break_even)*100:.1f}% above A. Lower qualification success, less B capacity or a "
         "smaller financial cost of production delays warrants re-solving the allocation."),
        ('Real data needed to approve a full rollout',
         "Request buyer-approved tech packs and item alternates, actual yields, lot-level QA and delivery histories, vendor quotations "
         "and signed capacity, sourcing awards and discounts, historical FX and landed cost, planned production dates, work-order "
         "downtime and contribution loss, supplier AP aging and actual payment/credit postings. Re-estimate outage likelihood and "
         "restart time by source. The model does not estimate real lost output or legal tax exposure."),
    ]
    for title,body in blocks:
        p.section(28,y,title)
        y=p.para(28,y+11,body,width,10)+24
    p.section(28,y,'Submission repository')
    y=p.para(28,y+11,f'<link href="{URL}" color="{TEAL}">{URL}</link>',width,9)
    assert y<p.h-52,y
    p.footer(2,'Milestone 4 | Management recommendation | 10 December 2026')
    c.save()

if __name__=='__main__':
    dashboards()
    recommendation()
