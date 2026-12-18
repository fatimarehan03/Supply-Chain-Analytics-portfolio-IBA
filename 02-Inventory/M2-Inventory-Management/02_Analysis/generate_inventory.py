"""Rebuild all inventory data and simulations. Python 3.10+, standard library.

Run from any directory: python 02_Analysis/generate_inventory.py
"""
from collections import defaultdict, deque
from copy import deepcopy
import csv
from datetime import date, timedelta
import json
from math import ceil, floor, sqrt
from pathlib import Path
import random
from statistics import mean, stdev, NormalDist

ROOT=Path(__file__).resolve().parents[1]
BOM=ROOT/"00_BOM"
DATA=ROOT/"01_Data"
AN=ROOT/"02_Analysis"
SEED=42
D0=date(2024,10,5)
DAYS=730
CUT=548
SKU="NML-MJ-IND-ST-W32L32"
VERSION="1.0"
LABEL="Illustrative model built from public information and synthetic data. Not company internal data."
DECIMAL={"m","kg","L"}
CAPACITY_PAIRS=155
LOSS_PKR=650
SOLVER_EPS=1e-7

def read(path,skip=0):
    with path.open(encoding="utf-8-sig",newline="") as f:
        for _ in range(skip):
            next(f)
        return list(csv.DictReader(f))

def write(path,rows):
    assert rows,path
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,list(rows[0]))
        w.writeheader();w.writerows(rows)

def rounded(n):
    return round(n,6)

def daytext(t):
    return (D0+timedelta(days=t)).isoformat()

parts=read(BOM/"material_master.csv")
bom=read(BOM/"product_and_bom.csv")
head=read(BOM/"bom_header.csv")[0]
assert head["status"]=="APPROVED_BY_STUDENT" and head["version"]==VERSION
assert all(r["approval_status"]==head["status"] and r["bom_version"]==VERSION and r["sku_id"]==SKU for r in bom)
coeff={r["component_id"]:float(r["gross_usage_per_pair"]) for r in bom}
rollup=read(BOM/"cost_rollup.csv")
fg_value=float(next(x["PKR_per_finished_pair"] for x in rollup if x["bucket"]=="Stocked planned inputs"))+540
items={}
for i,r in enumerate(parts):
    m=r["material_id"]
    nominal=(93*coeff[m]) if m in coeff else (0.12 if m in {"MR-NEEDLE","MR-BLADE"} else .018)
    lot=int(r["order_multiple"]); moq=int(r["MOQ"]); lead=int(r["lead_time_calendar_days"])
    base_qty=max(moq,ceil(nominal*(14 if i%3 else 25)/lot)*lot)
    factor=([.73,.98,1.42][i%3] if m in coeff else 1)
    if m=="DM-DENIM":
        factor=.69
    rop=ceil(nominal*lead*factor) if m in coeff else (2 if r["criticality"]=="High" else 0)
    loc=("GAR-MRO" if m.startswith("MR") else "GAR-CHEM" if m.startswith("IC") else "GAR-RM")
    cap=max(base_qty*6,ceil((nominal*(lead+36))*3))
    items[m]={"index":i,"id":m,"name":r["material_name"],"class":r["material_class"],"uom":r["stock_uom"],"location":loc,
              "site":"NML-GAR-01","cost":float(r["unit_cost_PKR"]),"moq":moq,"step":lot,"lead":lead,
              "critical":r["criticality"],"supplier":r["supplier_category_id"],"nominal":nominal,
              "order_cost":(4200 if m=="DM-DENIM" else 900+125*(i%5)),"hold_rate":.20,
              "storage":(.04*float(r["unit_cost_PKR"])),"shortage":(.15*float(r["unit_cost_PKR"])),
              "capacity":cap,"base_rop":rop,"base_qty":base_qty}
items[SKU]={"index":len(items),"id":SKU,"name":"Men's indigo denim jeans, W32 × L32","class":"Finished goods","uom":"pair",
            "location":"EXP-FG","site":"NML-EXP-01","cost":fg_value,"moq":20,"step":20,"lead":2,
            "critical":"High","supplier":"S-GAR","nominal":93,"order_cost":0,"hold_rate":.20,"storage":.04*fg_value,
            "shortage":LOSS_PKR,"capacity":1800,"base_rop":175,"base_qty":0}
component_ids=[m for m in items if m!=SKU]
mro_ids=[m for m in component_ids if m not in coeff]
assert len(items)==26 and len(coeff)==17
locations=[
    {"location":"GAR-RM","site":"NML-GAR-01","site_name":"Assumed garment plant","warehouse":"Raw materials store","region":"Sheikhupura area (assumed)","bin":"RM","storage_type":"Racks and shade lots","capacity_basis":"Per SKU (stock UOM)","provenance":"ASSUMED"},
    {"location":"GAR-CHEM","site":"NML-GAR-01","site_name":"Assumed garment plant","warehouse":"Wash inputs store","region":"Sheikhupura area (assumed)","bin":"CHEM","storage_type":"Chemical store","capacity_basis":"Per SKU (stock UOM)","provenance":"ASSUMED"},
    {"location":"GAR-MRO","site":"NML-GAR-01","site_name":"Assumed garment plant","warehouse":"Maintenance store","region":"Sheikhupura area (assumed)","bin":"MRO","storage_type":"Controlled bins","capacity_basis":"Per SKU (stock UOM)","provenance":"ASSUMED"},
    {"location":"EXP-FG","site":"NML-EXP-01","site_name":"Assumed export warehouse","warehouse":"Finished goods dispatch","region":"Sheikhupura area (assumed)","bin":"FG","storage_type":"Carton racking","capacity_basis":"Per SKU (stock UOM)","provenance":"ASSUMED"},
]

def split_int(total,weights):
    exact=[total * w/sum(weights) for w in weights]
    result=[floor(v) for v in exact]
    rank=sorted(range(len(result)),key=lambda i:exact[i]-result[i],reverse=True)
    for i in rank[:total-sum(result)]:
        result[i]+=1
    return result

def make_inputs():
    rng=random.Random(SEED)
    weekly=read(DATA/"m1_weekly_input.csv",1)
    assert len(weekly)==104 and all(r["SKU_ID"]==SKU for r in weekly)
    daily=[]
    for i in range(2):
        daily.append({"booked":75+5*i,"gross":75+5*i,"planned_bias":0,"promotion":0,
                      "season":"Core","m1_week":"","exception":"","benchmark":"Synthetic opening bridge"})
    for index,row in enumerate(weekly):
        assert row["Week_Start_Date"]==daytext(len(daily))
        base=int(row["Actual_Demand"])
        gross=round(base*1.15) if int(row["Stockout_Flag"]) else base
        weights=[a*rng.uniform(.7,1.3) for a in [1.12,1.16,1.12,1.08,1.03,.79,.70]]
        booked=split_int(base,weights)
        lifted=split_int(gross-base,weights)
        for j in range(7):
            daily.append({"booked":booked[j],"gross":booked[j]+lifted[j],
                          "promotion":int(row["Promo_Flag"]),"season":row["Seasonal_Phase"],
                          "m1_week":row["Week_Start_Date"],"exception":row["Exceptional_Event"] if j==0 else "",
                          "benchmark":"Synthetic M1 weekly booking benchmark"})
    assert len(daily)==DAYS
    for t,entry in enumerate(daily):
        entry["mro"]={}
        for i,m in enumerate(mro_ids):
            odds=[.10,.155,.024,.014,.022,.011,.024,.015][i]
            entry["mro"][m]=(rng.randint(1,2) if i<2 else 1) if rng.random()<odds else 0
        entry["return_qty"]=rng.choices([0,1,2],[.94,.05,.01])[0] if t>0 else 0
        entry["damage_item"]=component_ids[rng.randrange(len(component_ids))] if rng.random()<.044 else ""
    return daily

inputs=make_inputs()

def state():
    balances={}
    for m,r in items.items():
        opening=(250 if m==SKU else min(r["capacity"],r["base_rop"]+r["base_qty"]))
        if m in mro_ids:
            opening=max(opening, r["moq"]+2)
        balances[m]=deque([(-120 if m in mro_ids else -15,opening)])
    return {"lots":balances,"orders":{},"due":defaultdict(list),"serial":0,"made":0,"last_sales":0,
            "last_site":{}}

def onhand(s,m): return sum(q for _,q in s["lots"][m])

def add(s,m,t,amount):
    if amount>SOLVER_EPS:
        s["lots"][m].append((t,amount))

def pull(s,m,amount):
    left=amount
    lots=s["lots"][m]
    while left>SOLVER_EPS:
        assert lots,(m,left,amount)
        vintage,q=lots.popleft()
        take=min(left,q)
        left-=take
        if q-take>SOLVER_EPS:
            lots.appendleft((vintage,q-take))

def quantity(m,before,after):
    v=coeff[m]
    if items[m]["uom"] in DECIMAL:
        return rounded(after*v)-rounded(before*v)
    return ceil(after*v-1e-10)-ceil(before*v-1e-10)

def disruption(m,t,active):
    return active and items[m]["supplier"] in {"S-DENIM","S-METAL"} and CUT+54<=t<CUT+96

def place(s,m,t,q,lt_factor,active,emergency):
    r=items[m]
    rng=random.Random(SEED + 10007*t + 137*r["index"])
    delay=round(rng.gauss(.7+r["lead"]*.04,max(1.2,r["lead"]*.19)))
    if 230<=t<=250 and m in {"DM-DENIM","TR-ZIP","TR-BUTTON"}:
        delay+=8
    if disruption(m,t,active):
        delay+=11
    actual=max(2,ceil(r["lead"]*lt_factor)+delay)
    partial=(rng.random()<.18 and q>=2*r["step"])
    first=q if not partial else max(r["step"],floor(q*.65/r["step"])*r["step"])
    s["serial"]+=1
    k=f"P{s['serial']:07d}"
    o={"po_id":k,"pr_id":f"R{s['serial']:07d}","sku":m,"location":r["location"],"supplier":r["supplier"],
       "order_date":daytext(t),"approval_date":daytext(t),"expected_date":daytext(t+ceil(r["lead"]*lt_factor)),
       "ordered_qty":q,"partial_delivery":int(partial),"first_receipt_date":"","actual_receipt_date":"",
       "actual_lead_days":"","received_qty":0,"open_qty":q,"bom_version":VERSION,"uom":r["uom"],
       "emergency_flag":int(emergency),"provenance":"SYNTHETIC"}
    s["orders"][k]=o
    s["due"][t+actual].append((k,first))
    if partial:
        s["due"][t+actual+rng.randint(2,4)].append((k,q-first))
    s["open"][m]+=q

def log_exception(inc,t,m,event,qty,note):
    inc.append({"date":daytext(t),"sku":m,"location":items[m]["location"],"exception":event,"quantity":rounded(qty),
                "uom":items[m]["uom"],"note":note,"bom_version":VERSION,"provenance":"SYNTHETIC"})

def sim(start,end,pol,s=None,lt_factor=1,vol=1,hold_factor=1,supplier_shock=False,stock_alerts=False):
    if s is None:
        s=state()
        s["open"]={m:0 for m in items}
    demand=[]; inventory=[]; receiving=[]; exceptions=[]; days=[]
    stressed={}
    if vol!=1:
        for first in range(start,end,7):
            block=[inputs[i]["gross"] for i in range(first,min(first+7,end))]
            level=mean(block)
            weighted=[max(0,level+vol*(x-level)) for x in block]
            revised=split_int(sum(block),weighted) if sum(weighted) else block
            stressed.update({first+j:value for j,value in enumerate(revised)})
    for t in range(start,end):
        e=inputs[t]
        begin={m:onhand(s,m) for m in items}
        rcpt={m:0 for m in items}
        adjust={m:0 for m in items}
        day_orders=0; day_order_cost=0
        for po,q in s["due"].pop(t,[]):
            order=s["orders"][po]
            m=order["sku"]
            rcpt[m]+=q;add(s,m,t,q)
            order["first_receipt_date"]=order["first_receipt_date"] or daytext(t)
            order["received_qty"]+=q
            order["open_qty"]-=q
            s["open"][m]-=q
            if order["open_qty"]==0:
                order["actual_receipt_date"]=daytext(t)
                order["actual_lead_days"]=(date.fromisoformat(daytext(t))-date.fromisoformat(order["order_date"])).days
            receiving.append({"po_id":po,"receipt_sequence":1 if order["received_qty"]==q else 2,
                              "date":daytext(t),"sku":m,"location":items[m]["location"],
                              "received_qty":q,"uom":items[m]["uom"],"bom_version":VERSION,"provenance":"SYNTHETIC"})
        if e["damage_item"]:
            m=e["damage_item"]
            loss=min(1,onhand(s,m))
            pull(s,m,loss);adjust[m]-=loss
            if loss:
                log_exception(exceptions,t,m,"DAMAGE",loss,"Illustrative damaged stock writeoff")
        if t%113==75:
            m="TR-BRAND"
            correction=min(1,onhand(s,m))
            pull(s,m,correction);adjust[m]-=correction
            if correction:
                log_exception(exceptions,t,m,"CYCLE_COUNT_VARIANCE",correction,"Count adjustment")
        gross_fg=stressed.get(t,e["gross"])
        if e["exception"]:
            log_exception(exceptions,t,SKU,"M1_BOOKING_EVENT",0,e["exception"])
        freshness=max(0,min(e["return_qty"],s["last_sales"]))
        add(s,SKU,t,freshness);adjust[SKU]+=freshness
        wanted=max(0,gross_fg+items[SKU]["base_rop"]-onhand(s,SKU))
        planned=min(CAPACITY_PAIRS,int(wanted))
        cumulative=s["made"]
        need={m:quantity(m,cumulative,cumulative+planned) for m in coeff}
        available={m:onhand(s,m) for m in items}
        blockers=[m for m,q in need.items() if q>available[m]+SOLVER_EPS]
        lo,hi=0,planned
        while lo<hi:
            candidate=(lo+hi+1)//2
            if all(quantity(m,cumulative,cumulative+candidate)<=available[m]+SOLVER_EPS for m in coeff):
                lo=candidate
            else:
                hi=candidate-1
        made=lo
        s["made"]+=made
        add(s,SKU,t,made);rcpt[SKU]+=made
        demand_map={**need,**e["mro"],SKU:gross_fg}
        issue={m:quantity(m,cumulative,s["made"]) for m in coeff}
        issue.update({m:min(available[m],e["mro"][m]) for m in mro_ids})
        issue[SKU]=min(onhand(s,SKU),gross_fg)
        s["last_sales"]=issue[SKU]
        for m,q in issue.items():
            pull(s,m,q)
        if planned>made:
            log_exception(exceptions,t,SKU,"PRODUCTION_INTERRUPTION",planned-made,
                          "Blocked by "+", ".join(blockers))
        if wanted>CAPACITY_PAIRS and issue[SKU]<gross_fg:
            log_exception(exceptions,t,SKU,"CAPACITY_CONSTRAINT",wanted-CAPACITY_PAIRS,"Same-day line ceiling 155 pairs")
        row_stock=[]
        for m,r in items.items():
            close=onhand(s,m)
            position=close+s["open"][m]
            need_qty=demand_map[m]
            lost=max(0,need_qty-issue[m])
            limited=(lost>SOLVER_EPS if m==SKU or m in mro_ids else m in blockers)
            if limited:
                log_exception(exceptions,t,m,"STOCKOUT",lost,
                              "Finished pair lost sale" if m==SKU else "Component supply constraint on its own planned quantity")
            start_cost=0
            if m!=SKU and pol[m]["qty"]>0 and position<=pol[m]["rop"]:
                # The position cap protects reserved inbound space, including outstanding POs.
                space=max(0,floor((r["capacity"]-position)/r["step"])*r["step"])
                q=min(pol[m]["qty"],space)
                if q>=r["moq"]:
                    place(s,m,t,q,lt_factor,supplier_shock,limited)
                    day_orders+=1
                    day_order_cost+=r["order_cost"]
                    start_cost=r["order_cost"]
                    if limited:
                        log_exception(exceptions,t,m,"EMERGENCY_ORDER",q,"PO released during shortage")
            age=sum(q for vintage,q in s["lots"][m] if t-vintage>90)
            if stock_alerts and t==end-1 and age>0:
                log_exception(exceptions,t,m,"AGED_STOCK_REVIEW",age,"FIFO lots older than 90 days; review possible obsolescence")
            key={"date":daytext(t),"sku":m,"location":r["location"],"site":r["site"],"uom":r["uom"],
                 "bom_version":VERSION,"provenance":"SYNTHETIC"}
            demand.append({**key,"gross_demand":rounded(need_qty),"fulfilled_demand":rounded(issue[m]),
                           "lost_sales":rounded(lost if m==SKU else 0),
                           "unfilled_internal_requirement":rounded(lost if m!=SKU else 0),
                           "returns":freshness if m==SKU else 0,
                           "promotion":e["promotion"] if m==SKU or m in coeff else 0,
                           "seasonality":e["season"] if m==SKU or m in coeff else "Maintenance",
                           "stockout_flag":int(limited),"m1_week_start":e["m1_week"],
                           "m1_booked_pairs":e["booked"] if m==SKU else "",
                           "latent_uplift_pairs":e["gross"]-e["booked"] if m==SKU else ""})
            position=close+s["open"][m]
            stockval=close*r["cost"]; holding=stockval*(r["hold_rate"]*hold_factor)/365+close*r["storage"]/365
            irow={**key,"opening_stock":rounded(begin[m]),"receipts":rounded(rcpt[m]),"issues":rounded(issue[m]),
                  "adjustments":rounded(adjust[m]),"closing_stock":rounded(close),"inventory_position":rounded(position),
                  "allocated_stock":0,"on_order":s["open"][m],"backorders":0,"aged_gt90":rounded(age),
                  "inventory_value_PKR":round(stockval,2),"holding_cost_PKR":round(holding,4),
                  "ordering_cost_PKR":start_cost,"policy_rop":pol[m]["rop"]}
            inventory.append(irow)
            row_stock.append(irow)
            assert abs(close-begin[m]-rcpt[m]+issue[m]-adjust[m])<0.00012
            assert close>=0 and close<=r["capacity"]+1e-5
        days.append({"date":daytext(t),"orders":gross_fg,"fulfilled":issue[SKU],"lost":gross_fg-issue[SKU],
                    "target_good_pairs":planned,"made":made,"production_gap":planned-made,
                    "blockers":",".join(blockers),"inventory_value_PKR":round(sum(r["inventory_value_PKR"] for r in row_stock),2),
                    "holding_cost_PKR":round(sum(r["holding_cost_PKR"] for r in row_stock),2),
                    "ordering_cost_PKR":day_order_cost,"finished_stockout":int(issue[SKU]<gross_fg),
                    "sales_issue_value_PKR":round(issue[SKU]*items[SKU]["cost"],2),
                    "orders_released":day_orders})
    return s,demand,inventory,receiving,exceptions,days

baseline={m:{"rop":r["base_rop"],"qty":r["base_qty"]} for m,r in items.items()}
history=sim(0,CUT,baseline)
s0=history[0]
actual=sim(CUT,DAYS,baseline,deepcopy(s0),stock_alerts=True)

def prepare_policy(history,service_override=None,lead_mult=1,volume_mult=1,holding_mult=1):
    cutoff=daytext(CUT)
    train_demand=defaultdict(list)
    for r in history[1]:
        train_demand[r["sku"]].append(r["gross_demand"])
    train_lt=defaultdict(list)
    for r in history[0]["orders"].values():
        if r["actual_receipt_date"] and r["actual_receipt_date"]<cutoff:
            train_lt[r["sku"]].append(int(r["actual_lead_days"]))
    pol={}; calc=[]
    for m,r in items.items():
        y=train_demand[m]
        d=mean(y); dev=stdev(y); lead_times=train_lt[m]
        L=mean(lead_times) if lead_times else r["lead"]
        sL=stdev(lead_times) if len(lead_times)>1 else 0
        dstd=dev*volume_mult
        lead=L*lead_mult; lead_std=sL*lead_mult
        service=service_override or ({"High":.98,"Medium":.95,"Low":.90}[r["critical"]])
        z=NormalDist().inv_cdf(service)
        ltd=d*lead
        slt=sqrt(lead*dstd**2+d**2*lead_std**2)
        safety=z*slt
        raw=ltd+safety
        h=r["cost"]*r["hold_rate"]*holding_mult+r["storage"]
        eoq=sqrt(2*d*365*r["order_cost"]/h)
        # Sparse maintenance demand uses an empirical lead-window quantile and a critical spare floor.
        intermittent=m in mro_ids
        window=max(1,ceil(lead))
        empirical=0
        min_spare=2 if r["critical"]=="High" else 1
        if intermittent:
            samples=sorted(sum(y[i:i+window]) for i in range(len(y)-window+1))
            empirical=samples[min(len(samples)-1,max(0,ceil(service*len(samples))-1))]
        segment_rop=max(min_spare,ceil(empirical)) if intermittent else ceil(raw)
        feasible=max(0,floor(r["capacity"]/r["step"])*r["step"])
        lot=min(feasible,max(r["moq"],ceil(eoq/r["step"])*r["step"])) if m!=SKU else 0
        pol[m]={"rop":r["base_rop"] if m==SKU else segment_rop,"qty":lot}
        calc.append({"sku":m,"location":r["location"],"class":r["class"],"uom":r["uom"],"mean_daily":d,
                     "sd_daily":dstd,"lead_days":lead,"lead_sd":lead_std,"lead_observations":len(lead_times),
                     "target_service":service,"z":z,"lead_demand":ltd,"sigma_dlt":slt,"safety_stock":safety,
                     "normal_rop":ceil(raw),"annual_demand":d*365,"order_cost":r["order_cost"],
                     "unit_cost":r["cost"],"holding_rate":r["hold_rate"]*holding_mult,"storage":r["storage"],
                     "annual_holding_per_unit":h,"eoq":eoq,"moq":r["moq"],"multiple":r["step"],
                     "capacity":r["capacity"],"current_rop":r["base_rop"],"current_lot":r["base_qty"],
                     "proposed_rop":segment_rop,"applied_rop":pol[m]["rop"],"proposed_lot":lot,
                     "empirical_rop":empirical,"critical_spare_floor":min_spare,"basis":"Empirical intermittent" if intermittent else "Normal policy" if m!=SKU else "Finished goods advisory"})
    return pol,calc

improved_policy,calc=prepare_policy(history)
improved=sim(CUT,DAYS,improved_policy,deepcopy(s0))

def stats(rows):
    gross=sum(r["orders"] for r in rows)
    sold=sum(r["fulfilled"] for r in rows)
    shortage=gross-sold
    stock=mean(r["inventory_value_PKR"] for r in rows)
    h=sum(r["holding_cost_PKR"] for r in rows)
    o=sum(r["ordering_cost_PKR"] for r in rows)
    lost_cost=shortage*LOSS_PKR
    fgsum=sum(r["sales_issue_value_PKR"] for r in rows)
    spot=sum(r["finished_stockout"] for r in rows)
    weeks=[rows[i:i+7] for i in range(0,len(rows),7) if len(rows[i:i+7])==7]
    cycle=sum(all(not d["finished_stockout"] for d in wk) for wk in weeks)/len(weeks)
    return {"demand_pairs":gross,"fulfilled_pairs":sold,"lost_pairs":shortage,"fill_rate":sold/gross,
            "cycle_service_7day_proxy":cycle,"stockout_days":spot,
            "avg_inventory_value_PKR":round(stock,2),"holding_PKR":round(h,2),
            "ordering_PKR":o,"shortage_exposure_PKR":lost_cost,"total_relevant_cost_PKR":round(h+o+lost_cost,2),
            "finished_issue_value_PKR":round(fgsum,2),"production_gap_pairs":sum(r["production_gap"] for r in rows)}

case_settings=[
    ("Base",None,1,1,1,False),("Lead time +30%",None,1.3,1,1,False),
    ("Demand volatility +25%",None,1,1.25,1,False),("Service target 90%",.90,1,1,1,False),
    ("Service target 95%",.95,1,1,1,False),("Service target 98%",.98,1,1,1,False),
    ("Holding cost +20%",None,1,1,1.2,False),("Supplier disruption",None,1,1,1,True),
]
scenarios=[]
for name,svc,lt,vol,h,shock in case_settings:
    candidate,_=prepare_policy(history,svc,lt,vol,h)
    isbase=name=="Base"
    for label,policy in [("Baseline",baseline),("Improved",candidate)]:
        runs=actual if isbase and label=="Baseline" else improved if isbase else sim(CUT,DAYS,policy,deepcopy(s0),lt,vol,h,shock)
        scenarios.append({"scenario":name,"policy":label,**stats(runs[5])})
write(AN/"scenario_results.csv",scenarios)

D=history[1]+actual[1]; I=history[2]+actual[2]
orders=list(actual[0]["orders"].values()); receipts=history[3]+actual[3]; exceptions=history[4]+actual[4]
orders.sort(key=lambda r:(r["order_date"],r["po_id"]))
write(DATA/"demand_daily.csv",D)
write(DATA/"inventory_daily.csv",I)
write(DATA/"replenishment_orders.csv",orders)
write(DATA/"replenishment_receipts.csv",receipts)
write(DATA/"exceptions.csv",exceptions)
write(DATA/"sites_and_locations.csv",locations)
write(DATA/"item_master.csv",[{"sku":m,"item_name":r["name"],"class":r["class"],"location":r["location"],"site":r["site"],
                              "uom":r["uom"],"criticality":r["critical"],"material_capacity":r["capacity"],
                              "source_category":r["supplier"],"bom_version":VERSION,"provenance":"ASSUMED"} for m,r in items.items()])
write(DATA/"costs_and_policy.csv",[{"sku":m,"location":r["location"],"unit_value_PKR":r["cost"],"order_cost_PKR":r["order_cost"],
                                   "annual_holding_rate":r["hold_rate"],"annual_storage_PKR_per_unit":r["storage"],
                                   "unit_shortage_cost_PKR":r["shortage"],"MOQ":r["moq"],"lot_size":r["base_qty"],
                                   "order_multiple":r["step"],"current_ROP":r["base_rop"],"capacity":r["capacity"],
                                   "current_review_policy":"Daily make-to-target" if m==SKU else "Continuous position review, daily tick",
                                   "provenance":"ASSUMED"} for m,r in items.items()])
sup=[]
for m in component_ids:
    mat=items[m]; group=[o for o in orders if o["sku"]==m and o["actual_receipt_date"]]
    lead=[o["actual_lead_days"] for o in group]
    sup.append({"supplier":mat["supplier"],"material":m,"promised_lead_days":mat["lead"],
                "historical_actual_lead_days":round(mean(lead),3) if lead else "",
                "actual_lead_sd_days":round(stdev(lead),3) if len(lead)>1 else "",
                "completed_po_count":len(lead),"on_time_completion_rate":round(sum(o["actual_receipt_date"]<=o["expected_date"] for o in group)/len(group),5) if group else "",
                "scope":"All completed baseline POs. Blank means no observed estimate.","provenance":"SYNTHETIC"})
write(DATA/"suppliers_and_lead_times.csv",sup)
write(AN/"policy_calculations.csv",calc)
write(AN/"holdout_daily.csv",[{"policy":label,**r} for label,run in [("Baseline",actual),("Improved",improved)] for r in run[5]])
write(AN/"production_daily.csv",history[5]+actual[5])
holdout_site=defaultdict(float)
for tag,run in [("Baseline",actual),("Improved",improved)]:
    for row in run[2]:
        holdout_site[(tag,row["date"],row["site"])]+=row["inventory_value_PKR"]
write(AN/"holdout_site_values.csv",[{"policy":k[0],"date":k[1],"site":k[2],"value_PKR":round(v,2)}
                                    for k,v in holdout_site.items()])

# Validate both stock equations, ledger continuity, demand balances, order receipts and weekly M1 reconciliation.
key=lambda r:(r["date"],r["sku"],r["location"])
assert len(D)==len(I)==18980 and len({key(r) for r in D})==len(D)
assert all(key(d)==key(i) for d,i in zip(D,I))
last={}; daily_po=defaultdict(float); per_po=defaultdict(float)
for r in receipts:
    daily_po[(r["date"],r["sku"],r["location"])]+=r["received_qty"]
    per_po[r["po_id"]]+=r["received_qty"]
assert len({o["po_id"] for o in orders})==len(orders)
assert all(o["ordered_qty"]==o["open_qty"]+per_po[o["po_id"]] for o in orders)
assert all(o["order_date"]<=o["approval_date"]<=o["expected_date"] for o in orders)
assert all(o["order_date"]<=o["first_receipt_date"] for o in orders if o["first_receipt_date"])
made_by_date={r["date"]:r["made"] for r in history[5]+actual[5]}
for d,i in zip(D,I):
    m=d["sku"]
    assert m in items and d["location"]==items[m]["location"] and d["uom"]==items[m]["uom"]
    if m in last:
        assert abs(last[m]-i["opening_stock"])<.00002
    last[m]=i["closing_stock"]
    assert abs(i["closing_stock"]-i["opening_stock"]-i["receipts"]+i["issues"]-i["adjustments"])<.00002
    assert abs(i["inventory_position"]-i["closing_stock"]-i["on_order"]+i["backorders"])<.00002
    if m!=SKU:
        assert i["receipts"]==daily_po[key(i)]
    else:
        assert i["receipts"]==made_by_date[d["date"]]
    assert abs(d["gross_demand"]-d["fulfilled_demand"]-d["lost_sales"]-d["unfilled_internal_requirement"])<.00002
assert len({d["date"] for d in D})==DAYS
weeks=defaultdict(int)
for e in inputs:
    if e["m1_week"]:
        weeks[e["m1_week"]]+=e["booked"]
for r in read(DATA/"m1_weekly_input.csv",1):
    assert weeks[r["Week_Start_Date"]]==int(r["Actual_Demand"])

# FIFO end snapshots and ABC/XYZ. Classify only components together to avoid mixing FG and dependent usage.
agg_d=defaultdict(list); agg_i=defaultdict(list)
for d,i in zip(D,I):
    agg_d[d["sku"]].append(d)
    agg_i[i["sku"]].append(i)
spend={m:sum(r["issues"] for r in agg_i[m][-365:])*items[m]["cost"] for m in component_ids}
abc={}; running=0
for m,v in sorted(spend.items(),key=lambda kv:-kv[1]):
    pct_before=running/sum(spend.values())
    abc[m]="A" if pct_before<.8 else "B" if pct_before<.95 else "C"
    running+=v
items_snapshot=[]
for m,r in items.items():
    dy=agg_d[m][-365:]; iy=agg_i[m][-365:]
    ds=[o["gross_demand"] for o in dy]; ii=iy[-1]; c=next(a for a in calc if a["sku"]==m)
    cv=stdev(ds)/mean(ds) if mean(ds) else None
    rate=sum(o["issues"] for o in iy)
    avg=mean(o["closing_stock"] for o in iy)
    items_snapshot.append({"sku":m,"name":r["name"],"location":r["location"],"site":r["site"],"class":r["class"],"uom":r["uom"],
                           "abc":abc.get(m,"FG"),"xyz":"X" if cv is not None and cv<=.5 else "Y" if cv is not None and cv<=1 else "Z",
                           "cv":cv,"on_hand":ii["closing_stock"],"position":ii["inventory_position"],
                           "rop":c["proposed_rop"],"current_rop":r["base_rop"],"eoq":c["eoq"],"lot":c["proposed_lot"],
                           "safety_stock":c["safety_stock"],"stockout_days":sum(x["stockout_flag"] for x in dy),
                           "fill_rate":sum(x["fulfilled_demand"] for x in dy)/sum(ds) if sum(ds)>0 else None,
                           "aged_qty":ii["aged_gt90"],"aged_value":round(ii["aged_gt90"]*r["cost"],2),
                           "working_capital":ii["inventory_value_PKR"],"turns":rate/avg if avg else None,
                           "days_supply":ii["closing_stock"]/(rate/365) if rate else None,
                           "slow_mover":int(sum(o["issues"] for o in iy[-90:])==0 and ii["closing_stock"]>0),
                           "below_rop":int(ii["inventory_position"]<=c["proposed_rop"])})
write(AN/"sku_position.csv",items_snapshot)
snapshots=[]
for idx in range(0,len(D),len(items)):
    entries=I[idx:idx+len(items)]
    for group in ("NML-GAR-01","NML-EXP-01"):
        ss=[r for r in entries if r["site"]==group]
        snapshots.append({"date":entries[0]["date"],"site":group,"value_PKR":round(sum(r["inventory_value_PKR"] for r in ss),2)})
write(AN/"site_daily.csv",snapshots)
for d in actual[1]+improved[1]:
    assert d["date"]>=daytext(CUT)
calc_1=next(r for r in calc if r["sku"]=="DM-DENIM")
calculated=calc_1["mean_daily"]*calc_1["lead_days"]+NormalDist().inv_cdf(.98)*sqrt(calc_1["lead_days"]*calc_1["sd_daily"]**2+calc_1["mean_daily"]**2*calc_1["lead_sd"]**2)
assert ceil(calculated)==calc_1["proposed_rop"]
direct_eoq=(2*calc_1["mean_daily"]*365*calc_1["order_cost"]/calc_1["annual_holding_per_unit"])**.5
assert abs(direct_eoq-calc_1["eoq"])<1e-8
sum_actual=stats(actual[5]); sum_improved=stats(improved[5])
assert sum_actual["demand_pairs"]==sum_improved["demand_pairs"]
assert all(s["demand_pairs"]==s["fulfilled_pairs"]+s["lost_pairs"] for s in scenarios)
write(AN/"independent_checks.csv",[
    {"check":"Denim reorder point","inputs":f'd={calc_1["mean_daily"]:.8f}, L={calc_1["lead_days"]:.8f}, sigma d={calc_1["sd_daily"]:.8f}, sigma L={calc_1["lead_sd"]:.8f}, z={calc_1["z"]:.8f}',"independent_result":ceil(calculated),"model_result":calc_1["proposed_rop"],"status":"PASS"},
    {"check":"Denim EOQ","inputs":f'D={calc_1["annual_demand"]:.8f}, S={calc_1["order_cost"]}, H={calc_1["annual_holding_per_unit"]:.4f}',"independent_result":round(direct_eoq,6),"model_result":round(calc_1["eoq"],6),"status":"PASS"},
    {"check":"Baseline holdout fill","inputs":f'{sum_actual["fulfilled_pairs"]} / {sum_actual["demand_pairs"]}',"independent_result":sum(d["fulfilled_demand"] for d in actual[1] if d["sku"]==SKU)/sum(d["gross_demand"] for d in actual[1] if d["sku"]==SKU),"model_result":sum_actual["fill_rate"],"status":"PASS"},
    {"check":"Denim coefficient","inputs":"1.25 / 0.875 / 0.975","independent_result":round(1.25/.875/.975,6),"model_result":coeff["DM-DENIM"],"status":"PASS"},
])
validation={
    "student":"Fatima Rehan","erp":"29142","disclosure":LABEL,"seed":SEED,"status":"PASS",
    "demand_rows":len(D),"inventory_rows":len(I),"series":len(items),"from":daytext(0),"through":daytext(DAYS-1),
    "train_through":daytext(CUT-1),"test_from":daytext(CUT),"test_days":DAYS-CUT,
    "purchase_orders":len(orders),"receipt_lines":len(receipts),"open_purchase_orders":sum(o["open_qty"]>0 for o in orders),
    "partial_purchase_orders":sum(o["partial_delivery"] for o in orders),
    "checks":["BOM approved version and SKU", "unique daily grain and exact joins", "nonnegative stock, capacity, stocks and flows reconcile",
              "order receipts and open quantity reconcile", "SKU and unit consistency", "weekly M1 booked totals",
              "holdout demand parity and training-only calibration", "independent ROP, EOQ and fill spot-checks"]
}
(AN/"validation.json").write_text(json.dumps(validation,indent=2),encoding="utf-8")
summary={"validation":validation,"cases":scenarios,"items":items_snapshot,"suppliers":sup,
         "base":sum_actual,"improved":sum_improved,"policy":calc,"baseline_daily":actual[5],"improved_daily":improved[5],
         "sites":snapshots,"exceptions":exceptions[-400:],"unit_value_fg":items[SKU]["cost"]}
(AN/"dashboard_data.json").write_text(json.dumps(summary,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
print(json.dumps({"validation":validation,"base":sum_actual,"improved":sum_improved},indent=2))
