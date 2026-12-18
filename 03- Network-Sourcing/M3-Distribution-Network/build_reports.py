"""Export printable dashboard and recommendation PDFs from the model results."""
from pathlib import Path
import math
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent
NOTICE = "Illustrative model built from public information and synthetic data. Not company internal data."
REPO = "https://github.com/fatimarehan03/Supply-Chain-Analytics-portfolio-IBA/tree/main"
navy = "#193952"
muted = "#526D82"
teal = "#1B7C86"
pale = "#EAF2F7"
gold = "#A56B32"
A4W,A4H=A4

def read(path):
    return pd.read_csv(ROOT/(path+".csv"),keep_default_na=False)

def pkr(v):
    return f"PKR {v:,.0f}"

def mpkr(v):
    return f"{v/1e6:,.3f}m"

def pct(v):
    return f"{v:.1%}"

results=read("outputs/scenario_results")
results["pkr_per_pair"]=pd.to_numeric(results.pkr_per_pair,errors="coerce")
monthly=read("outputs/monthly_results")
util=read("outputs/utilization")
fact=read("outputs/shipment_fact")
batches=read("data/shipment_batches")
base_util=util.query("scenario=='Base' and plan=='Network MILP' and capacity>0")
dc=read("data/dc_costs").set_index("dc")
names=read("data/nodes").set_index("node").name.to_dict()
base=results.query("scenario=='Base'").set_index("plan")
old=base.loc["As-is"]
opt=base.loc["Network MILP"]
lp=base.loc["Transport LP"]
annual=old.annualized_pkr-opt.annualized_pkr
cash=opt.setup_cash_pkr
run_break_even=dc.loc["D1","fixed_month_pkr"]+annual/12
cash_break_even=dc.loc["D1","fixed_month_pkr"]+(annual-cash)/12

def text(c,x,y,s,size=10,bold=False,color=navy):
    c.setFont("Helvetica-Bold" if bold else "Helvetica",size)
    c.setFillColor(colors.HexColor(color))
    c.drawString(x,y,str(s))

def paragraph(c,x,y,s,width,size=11,leading=16):
    current=""
    for word in s.split():
        add=(current+" "+word).strip()
        if c.stringWidth(add,"Helvetica",size)>width and current:
            text(c,x,y,current,size)
            y-=leading
            current=word
        else:
            current=add
    if current:
        text(c,x,y,current,size)
        y-=leading
    return y

def rect(c,x,y,w,h,color):
    c.setFillColor(colors.HexColor(color))
    c.rect(x,y,w,h,fill=1,stroke=0)

def title(c,w,h,t,sub,page):
    rect(c,0,h-109,w,109,navy)
    text(c,38,h-28,"NISHAT MILLS LIMITED  /  MGT-353",10,True,"#C6E2EA")
    text(c,38,h-60,t,24,True,"#FFFFFF")
    text(c,38,h-83,sub,10,False,"#D4E6EE")
    text(c,38,27,NOTICE,8,False,muted)
    text(c,w-53,27,f"{page:02}",9,True,muted)

def table(c,x,y,widths,headers,rows,step=25,size=9):
    rect(c,x,y-step+6,sum(widths),step,navy)
    for i,s in enumerate(headers):
        text(c,x+sum(widths[:i])+8,y-step+14,s,size,True,"#FFFFFF")
    y-=step
    for j,row in enumerate(rows):
        if j%2==0:
            rect(c,x,y-step+6,sum(widths),step,pale)
        for i,s in enumerate(row):
            text(c,x+sum(widths[:i])+8,y-step+14,s,size,i==0)
        y-=step
    return y

def cards(c,x,y,w,items):
    span=w/len(items)
    for i,(label,value) in enumerate(items):
        pos=x+i*span
        rect(c,pos,y-53,span-7,53,pale)
        text(c,pos+10,y-16,label,9,False,muted)
        text(c,pos+10,y-38,value,16,True,teal)

def section(c,x,y,label,body,w):
    text(c,x,y,label,13,True,teal)
    return paragraph(c,x,y-19,body,w)-10

def repo(c,y):
    text(c,38,y,"GitHub repository",9,True)
    text(c,38,y-14,REPO,8,False,teal)
    c.linkURL(REPO,(38,y-17,520,y-5),relative=0)

def recommendation():
    c=canvas.Canvas(str(ROOT/"docs/Management_Recommendation.pdf"),pagesize=A4)
    c.setTitle("Nishat Mills | Distribution network recommendation")
    title(c,A4W,A4H,"Pilot Lahore east with a fallback","Fatima Rehan  /  ERP 29142  /  Portfolio Milestone 3",1)
    cards(c,38,713,519,[("Annual run-rate savings",pkr(annual)),("Year 1 after setup",pkr(annual-cash)),
                        ("Base scenario fill",pct(opt.fill_rate))])
    y=632
    y=section(c,38,y,"Decision",
        "Trial one outsourced Lahore east DC for the W32 x L32 100% cotton indigo jeans SKU. Agree a callable Sheikhupura fallback before cutting over. Use a short pilot to verify carrier rates, actual carton weights, dispatch commitments and forwarder service windows.",519)
    text(c,38,y,"Base case | annualised economics",13,True,teal)
    y=table(c,38,y-14,[176,119,94,65,65],["Design","Annual PKR","PKR/pair","Fill","DC"],
            [("As-is dispatch rule",mpkr(old.annualized_pkr),f"{old.pkr_per_pair:,.2f}",pct(old.fill_rate),"D0"),
             ("Direct transport LP",mpkr(lp.annualized_pkr),f"{lp.pkr_per_pair:,.2f}",pct(lp.fill_rate),"Direct"),
             ("Location-allocation MILP",mpkr(opt.annualized_pkr),f"{opt.pkr_per_pair:,.2f}",pct(opt.fill_rate),"D1")],
             step=24)-18
    y=section(c,38,y,"Where the reduction comes from",
        f"Annual handling falls by {pkr((old.handling_pkr-opt.handling_pkr)/2)}, depot fixed cost by "
        f"{pkr((old.fixed_pkr-opt.fixed_pkr)/2)}, and freight by {pkr((old.freight_pkr-opt.freight_pkr)/2)}. "
        f"Production and modeled stock holding are equal. The {pkr(cash)} setup pays back in roughly {cash/annual*12:.1f} months "
        "before standby fees or temporary dual running. The direct LP is about PKR 409,000 a year more expensive than the as-is plan.",519)
    y=section(c,38,y,"Commercial threshold",
        f"Lahore east's base recurring fixed charge is {pkr(dc.loc['D1','fixed_month_pkr'])}/month. "
        f"The recurring cost advantage is exhausted at about {pkr(run_break_even)}/month with other inputs held constant. "
        f"For positive year-one savings after setup, keep the equivalent monthly charge below {pkr(cash_break_even)} "
        "before any additional fallback fees.",519)
    repo(c,max(y-2,68))
    c.showPage()
    title(c,A4W,A4H,"Protect service before switching","Decision conditions, scenarios and validation",2)
    crows=[]
    for case in results.scenario.unique():
        if case=="Base":
            continue
        r=results.query("scenario==@case").set_index("plan")
        a,b=r.loc["As-is"],r.loc["Network MILP"]
        locked=r.loc["Base footprint"]
        benefit=mpkr(a.annualized_pkr-b.annualized_pkr) if a.fill_rate>.99999 and b.fill_rate>.99999 else "Service loss"
        crows.append((case,pct(a.fill_rate),pct(b.fill_rate),pct(locked.fill_rate),benefit))
    text(c,38,707,"Two-year scenario service and annual cost comparison",13,True,teal)
    y=table(c,38,686,[172,74,82,92,99],["Scenario","As-is fill","Replan fill","Locked fill","Saving PKR"],
            crows,step=26)-16
    y=section(c,38,y,"Contingency and sensitivity",
        "An all-period Lahore plant outage leaves 79.8% of pairs covered. Restore production or negotiate additional same-spec "
        "overflow. If Lahore east is unavailable, Sheikhupura can cover all demand in the replan. A locked Lahore east footprint "
        "has zero service in that stress case. A one-day tighter delivery promise makes full coverage infeasible and moves the recovery footprint to Multan plus Rawalpindi. "
        "The 12% trunk deal only applies where monthly commitments can be met.",519)
    y=section(c,38,y,"What operations should verify",
        "Confirm actual buyer-release frequency, packed gross weights, route timings, carrier slot utilisation and rate cards. "
        "Check forwarder commitments and the surcharge, minimum, service-credit and cancellation terms for both DCs. "
        "Verify BOM textile allocation, production cost, toll quality approval and replenishment lead-time distributions.",519)
    y=section(c,38,y,"Pilot approval gates",
        "Distribution manager: audit the worst OTIF lanes and test weekly consolidation. COO: confirm a signed reserve option "
        "and viable toll capacity for a plant interruption. CEO: approve a short commitment only after comparable cost, one-off "
        "charges and service targets have been confirmed with quotes and dispatch records.",519)
    repo(c,max(y-1,65))
    c.save()

def dashboard_export():
    w,h=landscape(A4)
    c=canvas.Canvas(str(ROOT/"dashboards/Dashboard_Exports.pdf"),pagesize=(w,h))
    c.setTitle("Nishat Mills | Management dashboard exports")
    plt.rcParams.update({"font.size":9,"axes.spines.top":False,"axes.spines.right":False})
    month_keys=list(monthly.month.unique())
    for i,view in enumerate(["Distribution manager","COO","CEO"],1):
        figpath=ROOT/"outputs"/f"_trend_view_{i}.png"
        title(c,w,h,view,"Men's 100% cotton indigo jeans | Jan 2027-Dec 2028 | Default dashboard view",i)
        fig,ax=plt.subplots(figsize=(5.2,2.65),dpi=160)
        if i==1:
            hist=fact.groupby("month").agg(on_time=("on_time","mean"),otif=("otif","mean")).reindex(month_keys)
            ax.plot(range(24),100*hist.on_time,color=teal,label="On time")
            ax.plot(range(24),100*hist.otif,color=navy,label="OTIF")
            ax.set_ylabel("% of order releases")
            ax.set_ylim(65,100)
            cards(c,38,h-125,w-76,[("Order releases",f"{len(fact):,}"),("On time",pct(fact.on_time.mean())),
                ("OTIF",pct(fact.otif.mean())),("Freight/tonne-km",f"PKR {fact.freight_pkr.sum()/fact.tonne_km.sum():.1f}")])
            by_lane=fact.groupby("lane").agg(lines=("shipment_id","size"),otif=("otif","sum"),
                    pairs=("quantity_pairs","sum"),cost=("freight_pkr","sum"))
            by_lane["non_otif"]=by_lane.lines-by_lane.otif
            by_lane["load"]=batches.groupby("lane").pairs.sum()/batches.groupby("lane").slot_capacity_pairs.sum()
            out=[(k,f"{r.lines:,.0f}",f"{r.non_otif:,.0f}",f"{r.cost/r.pairs:.2f}",pct(r.load))
                  for k,r in by_lane.sort_values("non_otif",ascending=False).head(6).iterrows()]
            headers=["Lane","Orders","Non-OTIF","PKR/pair","Slot load"]
            action="Review the highest exception lane and inspect its weekly carrier batches. Consolidate release windows where slot load is low and customer promise dates can still be met."
        elif i==2:
            hist=monthly.query("scenario=='Base' and plan=='Network MILP'")
            ax.plot(range(24),hist.demand,color=navy,label="Demand",linewidth=3)
            ax.plot(range(24),hist.fulfilled,color=teal,label="Fulfilled",linestyle=":")
            ax.set_ylabel("Pairs per month")
            cards(c,38,h-125,w-76,[("Pairs served",f"{opt.fulfilled:,.0f}"),("Coverage",pct(opt.fill_rate)),
                ("Peak node utilisation",pct(base_util.utilization.max())),("Average monthly landed cost",f"PKR {mpkr(opt.annualized_pkr/12)}")])
            out=[]
            for node,group in base_util.groupby("node"):
                r=group.loc[group.utilization.idxmax()]
                out.append((node,names[node],f"{r.pairs:,.0f}",f"{r.capacity:,.0f}",pct(r.utilization)))
            headers=["Node","Location","Peak pairs","Capacity","Use"]
            action="Pre-qualify overflow capacity and draft D0 fallback instructions. The Lahore plant outage leaves about one-fifth of total demand unserved over the stress horizon."
        else:
            for name,color in [("As-is",navy),("Network MILP",teal)]:
                hist=monthly.query("scenario=='Base' and plan==@name")
                ax.plot(range(24),hist.total_pkr/hist.fulfilled,color=color,label=name)
            ax.set_ylabel("PKR per delivered pair")
            cards(c,38,h-125,w-76,[("Annual savings",pkr(annual)),("Year 1 after setup",pkr(annual-cash)),
                                   ("Setup cash",pkr(cash)),("DC footprint","D0 to D1")])
            out=[]
            for case in results.scenario.unique():
                rr=results.query("scenario==@case").set_index("plan")
                lock=pct(rr.loc["Base footprint","fill_rate"]) if "Base footprint" in rr.index else "-"
                out.append((case,pct(rr.loc["As-is","fill_rate"]),pct(rr.loc["Network MILP","fill_rate"]),lock))
            headers=["Scenario","As-is","Replan","Locked"]
            action=f"Pilot the one-site Lahore design. Retain a fallback option and reconsider the move as recurring Lahore fixed cost approaches {pkr(run_break_even)} per month."
        ax.set_xticks([0,5,11,17,23],labels=[month_keys[j] for j in [0,5,11,17,23]],fontsize=8)
        ax.grid(axis="y",alpha=.25)
        ax.legend(loc="best",frameon=False,fontsize=8)
        fig.tight_layout()
        fig.savefig(figpath,bbox_inches="tight",facecolor="white")
        plt.close(fig)
        text(c,38,h-208,"Monthly trend | base case",13,True,teal)
        c.drawImage(str(figpath),38,h-410,width=364,height=189,anchor='c',preserveAspectRatio=True)
        text(c,427,h-208,{1:"Lane exceptions",2:"Throughput by node",3:"Scenario demand coverage"}[i],13,True,teal)
        widths={1:[76,65,67,70,74],2:[45,124,66,66,55],3:[151,66,64,69]}[i]
        table(c,427,h-221,widths,headers,out,step=23,size=8)
        rect(c,38,64,w-76,76,pale)
        text(c,51,120,"Management action",11,True,teal)
        paragraph(c,51,103,action,w-105,10,15)
        text(c,38,44,"Use the matching standalone HTML dashboard for filterable month, zone or scenario detail.",8,False,muted)
        c.showPage()
        figpath.unlink(missing_ok=True)
    c.save()

recommendation()
dashboard_export()
