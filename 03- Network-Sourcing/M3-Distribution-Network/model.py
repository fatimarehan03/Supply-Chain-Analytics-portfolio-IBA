"""Rebuild the synthetic data and the distribution analysis with seed 42."""
from pathlib import Path
from calendar import monthrange
from itertools import product
from math import asin, ceil, cos, radians, sin, sqrt
import json

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import csr_matrix

ROOT = Path(__file__).resolve().parent
SKU = "NML-MJ-IND-ST-W32L32"   # approved BOM v1.0 SKU shared with Milestones 2 and 4
NOTICE = "Illustrative model built from public information and synthetic data. Not company internal data."
rng = np.random.default_rng(42)
book = {}

def save(name, records, folder="data"):
    frame = pd.DataFrame(records)
    frame.to_csv(ROOT / folder / (name + ".csv"), index=False, float_format="%.10g")
    book[name] = frame
    return frame

policy = pd.read_csv(ROOT / "upstream/fg_policy_reference.csv").iloc[0]
finished = pd.read_csv(ROOT / "upstream/product_master.csv", encoding="utf-8-sig").iloc[0]
bom = pd.read_csv(ROOT / "upstream/bom_lines.csv")            # approved BOM v1.0 (Milestone 2)
req = pd.read_csv(ROOT / "upstream/requirements_1000.csv", encoding="utf-8-sig")
rollup = pd.read_csv(ROOT / "upstream/cost_rollup.csv", encoding="utf-8-sig")
assert finished.sku_id == SKU and bom.bom_id.eq("NML-BOM-MJ-001").all() and bom.version.eq(1.0).all()
fabric = round(req.loc[req.material_id.eq("DM-DENIM"), "gross_per_pair"].item(), 6)
direct_pack = rollup.loc[rollup.bucket.eq("Direct materials and packaging"), "PKR_per_finished_pair"].item()
carton = int(finished.pairs_per_export_carton)
annual = round(pd.read_csv(ROOT / "upstream/forecast_reference.csv").forecast_pairs.mean() * 52)
kg_pair = .85
months = pd.period_range("2027-01", periods=24, freq="M").astype(str).tolist()
plants = {
    "P1": ("Lahore Apparel area", 31.41, 74.24, 5400, 1500, 2311.76),
    "P2": ("Faisalabad toll partner", 31.45, 73.13, 2200, 0, 2340.76),
}
dcs = {
    "D0": ("Sheikhupura dispatch hub", 31.71, 73.98, 6200, 1800, 24, 22200, 190000),
    "D1": ("Lahore east", 31.53, 74.36, 4200, 1200, 18, 15000, 110000),
    "D2": ("Multan", 30.20, 71.47, 4400, 1200, 20, 15500, 130000),
    "D3": ("Karachi", 24.91, 67.10, 4600, 1300, 17, 17500, 145000),
    "D4": ("Rawalpindi", 33.60, 73.05, 3900, 1100, 20, 17000, 125000),
}
zones = {
    "Z01": ("Lahore consolidation", 31.61, 74.34, .115, 3),
    "Z02": ("Faisalabad consolidation", 31.42, 73.08, .13, 3),
    "Z03": ("Multan consolidation", 30.14, 71.44, .09, 4),
    "Z04": ("Sialkot consolidation", 32.49, 74.53, .06, 3),
    "Z05": ("Islamabad consolidation", 33.68, 73.08, .07, 4),
    "Z06": ("Peshawar consolidation", 34.01, 71.58, .05, 4),
    "Z07": ("Sukkur consolidation", 27.71, 68.85, .05, 5),
    "Z08": ("Hyderabad consolidation", 25.39, 68.36, .07, 5),
    "Z09": ("Karachi export forwarder", 24.86, 67.02, .195, 6),
    "Z10": ("Port Qasim export forwarder", 24.78, 67.34, .17, 6),
}
nodes = []
for entries, kind in [(plants,"Plant"),(dcs,"DC"),(zones,"Demand zone")]:
    for key,(name,lat,lon,*rest) in entries.items():
        status = {"P1":"Modelled production allocation","P2":"Speculative overflow",
                  "D0":"Assumed as-is","D1":"Speculative","D2":"Speculative",
                  "D3":"Speculative","D4":"Speculative"}.get(key,"Assumed customer handoff")
        nodes.append([key,name,kind,lat,lon,rest[0] if kind!="Demand zone" else None,status,"ASSUMED"])
nodes.extend([["U1","N-Denim Bhikki","Upstream fabric plant",31.63,73.88,None,
               "Public site name, approximate pin; no finished-goods dispatch","REAL + ASSUMED"],
              ["I1","Karachi Port","Import gateway",24.84,66.99,None,
               "Context only: imported upstream inputs outside distribution model","ASSUMED"]])
save("nodes",pd.DataFrame(nodes,columns="node name type latitude longitude monthly_capacity_pairs status provenance".split()))
# Cap completed pairs using the same approved gross fabric usage at both production sources.
supply = save("supply",[
    dict(plant=p,production_capacity_pairs=t[3],dispatch_capacity_pairs=t[3],
         fabric_allocation_m=t[3]*fabric,gross_denim_m_pair=fabric,
         minimum_pairs_if_available=t[4],variable_pkr_pair=t[5],
         bom_direct_pack_pkr_pair=direct_pack,
         conversion_and_calibration_residual_pkr_pair=t[5]-direct_pack,provenance="ASSUMED + DERIVED")
    for p,t in plants.items()])
save("dc_costs",[dict(dc=d,throughput_pairs=t[3],storage_pairs=t[4],handling_pkr_pair=t[5],
     fixed_month_pkr=t[6],setup_cash_pkr=t[7],as_is_open=int(d=="D0"),
     dwell_days=3,holding_rate=policy.holding_rate,provenance="ASSUMED + DERIVED") for d,t in dcs.items()])
save("inventory_params",[dict(sku=SKU,location=d,source_sku=policy.sku,source_location=policy.location,
     service_level=policy.target_service,lead_days=policy.lead_days,baseline_safety_stock_pairs=policy.safety_stock,
     baseline_reorder_point_pairs=policy.normal_rop,legacy_applied_rop_pairs=policy.applied_rop,
     mean_daily=policy.mean_daily,sd_daily=policy.sd_daily,z=policy.z,
     holding_rate=policy.holding_rate,unit_value_pkr=policy.unit_cost,
     annual_holding_pkr_pair=policy.annual_holding_per_unit,
     provenance="DERIVED from M2 finished-goods policy (same SKU)") for d in dcs])

xy = {row[0]:row[3:5] for row in nodes}
def road(a,b):
    lat1,lon1 = map(radians,xy[a])
    lat2,lon2 = map(radians,xy[b])
    chord = sin((lat2-lat1)/2)**2 + cos(lat1)*cos(lat2)*sin((lon2-lon1)/2)**2
    return max(12, round(1.27*12742*asin(sqrt(chord))))

lane, rates = {}, {}
for a,b in [*product(plants,dcs),*product(dcs,zones),*product(plants,zones)]:
    key = f"{a}-{b}"
    km = road(a,b)
    days = max(1,ceil(km/460))
    cap = 7200 if a in plants and b in dcs else 2800
    kind = "Trunk" if b in dcs else ("Delivery" if a in dcs else "Direct")
    restriction = "Zone delivery deadline" if b in zones else "Booked carrier service"
    lane[key] = dict(lane=key,origin=a,destination=b,mode="Road pooled LTL",road_km=km,
        feasible=int(b not in zones or days<=zones[b][4]),lead_days=days,service_restriction=restriction,
        monthly_fleet_pairs=cap,leg=kind,provenance="DERIVED + ASSUMED")
    base, per_km = {"Trunk":(7,.060),"Delivery":(15,.065),"Direct":(33,.125)}[kind]
    rates[key] = dict(lane=key,currency="PKR",pkr_pair=base,pkr_pair_km=per_km,
        fuel_index=1,truck_slot_pairs=120,minimum_charge_slot=base*60,
        discount_rate=.12 if kind=="Trunk" else 0,commit_min_pairs=1300,
        fuel_share=.55,provenance="ASSUMED")
save("lanes_and_distances",list(lane.values()))
save("freight_rates",list(rates.values()))

scenario_settings = {
    "Base":{}, "Fuel +15%":{"fuel":1.15},"Demand +20%":{"demand":1.20},
    "Lahore plant outage":{"outage":"P1"}, "Selected DC unavailable":{"closure":"BASE"},
    "Freight commitment":{"discount":True},
}
save("scenarios",[dict(scenario=k,fuel_index=v.get("fuel",1),demand_multiplier=v.get("demand",1),
    plant_outage=v.get("outage",""),dc_unavailable=v.get("closure",""),commitment=int(v.get("discount",False)),
    provenance="ASSUMED") for k,v in scenario_settings.items()])
save("constraints",[
    dict(rule="Zone clock",scope=z,value=t[4],unit="days",basis="Plant dispatch through DC to forwarder; 1 DC day") for z,t in zones.items()
]+[
    dict(rule="Material sourcing",scope="All plants",value=fabric,unit="gross denim m/pair",basis="Approved BOM v1.0 gross shell-denim usage, shade-qualified assumed supply"),
    dict(rule="Toll qualification",scope="P2",value=2200,unit="pairs/month",basis="Simulated capacity available for same-spec BOM"),
    dict(rule="Plant minimum",scope="P1",value=1500,unit="pairs/month",basis="When operating, no contractual penalty included"),
    dict(rule="Staging dwell",scope="DCs",value=3,unit="days",basis="Throughput dwell plus buffer must fit storage"),
    dict(rule="Slot payload",scope="Road",value=120,unit="pairs/slot",basis="Six cartons in shared carrier vehicle"),
    dict(rule="Discount commitment",scope="Discounted trunks",value=1300,unit="pairs/month",basis="Minimum whenever discounted lane is used"),
    dict(rule="Monthly fleet",scope="All lanes",value="See lanes",unit="pairs/month",basis="Reserved payload at lane level"),
])

season = np.array([.86,.90,1,1.04,1.03,.9,.92,1,1.08,1.14,1.17,.96])
season /= season.mean()
weights = np.array([z[3] for z in zones.values()])
assert np.isclose(weights.sum(),1)

def split(n, shares):
    raw = n*np.asarray(shares)/sum(shares)
    result = np.floor(raw).astype(int)
    result[np.argsort(-(raw-result),kind="stable")[:n-result.sum()]] += 1
    return result

dem = {}
for year in range(2):
    totals = split(annual, season)
    for i, total in enumerate(totals):
        m = months[year*12+i]
        dem[m] = dict(zip(zones,split(total,weights)))

def rate(key, fuel=1., discount=False):
    r = rates[key]
    amount = r["pkr_pair"] + lane[key]["road_km"]*r["pkr_pair_km"]*(1+r["fuel_share"]*(fuel-1))
    return max(r["minimum_charge_slot"]/r["truck_slot_pairs"],amount)*(1-r["discount_rate"]*discount)

def route(p,d,z):
    if d is None:
        return (f"{p}-{z}",)
    return (f"{p}-{d}",f"{d}-{z}")

def transit(keys):
    return sum(lane[k]["lead_days"] for k in keys)+int(len(keys)==2)

def dc_buffer(d):
    return float(policy.safety_stock)  # reserve one inherited full buffer per active DC

def baseline(settings, demand):
    rows = []
    status = "Rule simulation"
    for m, target in demand.items():
        capacity = {p:(0 if p==settings.get("outage") else v[3]) for p,v in plants.items()}
        hub_remaining = dcs["D0"][3]
        fleet = {k:r["monthly_fleet_pairs"] for k,r in lane.items()}
        for z,q in target.items():
            remaining = q
            for p in plants:
                keys = route(p,"D0",z)
                alloc = min([remaining,hub_remaining,capacity[p],*[fleet[k] for k in keys]])
                if transit(keys)>zones[z][4]+settings.get("service",0):
                    alloc = 0
                if settings.get("closure")=="D0":
                    alloc = 0
                if alloc:
                    rows.append((m,p,"D0",z,float(alloc)))
                    for k in keys:
                        fleet[k] -= alloc
                    capacity[p] -= alloc
                    hub_remaining -= alloc
                    remaining -= alloc
    return rows,set() if settings.get("closure")=="D0" else {"D0"},status,set()

def optimize(settings, demand, direct=False, pinned=None, relax=False, waive_min=False):
    """Continuous monthly path flows plus persistent DC opens and optional commitments."""
    keys = []
    upper = []
    integer = []
    obj = []
    index = {}
    constraints = []
    cost_factor = settings.get("fixed",1)
    handling_factor = settings.get("handling",1)
    closure = settings.get("closure")
    service_days = settings.get("service",0)
    fuel = settings.get("fuel",1)

    def variable(key, cap, cost, binary=False):
        index[key] = len(keys)
        keys.append(key)
        upper.append(cap)
        obj.append(cost)
        integer.append(int(binary))

    def row(terms, low=-np.inf, high=np.inf):
        constraints.append(([(index[k],v) for k,v in terms],low,high))

    available = [d for d in dcs if d!=closure and (pinned is None or d in pinned)]
    if not direct and not available:
        return [],set(),"Strict infeasible; no surviving DC",set()
    if not direct:
        for d in available:
            t = dcs[d]
            fixed = len(demand)*(t[6]*(1 if d=="D0" else cost_factor) + dc_buffer(d)*policy.annual_holding_per_unit/12)
            variable(d,1,fixed,True)
            if pinned is not None:
                row([(d,1)],1,1)

    for m,target in demand.items():
        days = monthrange(*map(int,m.split("-")))[1]
        paths = []
        for p,d,z in product(plants,[None] if direct else available,zones):
            r = route(p,d,z)
            if any(not lane[k]["feasible"] for k in r) or transit(r)>zones[z][4]+service_days:
                continue
            key = (m,p,d,z)
            vc = plants[p][5] + sum(rate(k,fuel) for k in r)
            if d:
                vc += dcs[d][5]*handling_factor + 3/days*policy.annual_holding_per_unit/12
            variable(key,np.inf,vc)
            paths.append((key,p,d,z,r))

        for z,q in target.items():
            terms = [(key,1) for key,p,d,zz,r in paths if zz==z]
            if relax:
                shortage = (m,z)
                variable(shortage,q,0)
                terms.append((shortage,1))
            row(terms,q,q)

        for p,t in plants.items():
            cap = min(t[3], supply.loc[supply.plant.eq(p),"fabric_allocation_m"].item()/fabric)
            if p==settings.get("outage"):
                row([(key,1) for key,pp,d,z,r in paths if pp==p],0,0)
            else:
                row([(key,1) for key,pp,d,z,r in paths if pp==p],0 if waive_min else t[4],cap)

        if not direct:
            for d in available:
                t = dcs[d]
                cap = min(t[3],(t[4]-dc_buffer(d))*days/3)
                row([(key,1) for key,p,dd,z,r in paths if dd==d]+[(d,-cap)],high=0)

        for k,l in lane.items():
            terms = [(key,1) for key,p,d,z,r in paths if k in r]
            if not terms:
                continue
            cap = l["monthly_fleet_pairs"]
            row(terms,high=cap)
            if settings.get("discount") and l["leg"]=="Trunk":
                # Discounted volume u equals lane flow when the commitment binary is on.
                flag,disc = (m,k,"on"),(m,k,"vol")
                variable(flag,1,0,True)
                variable(disc,cap,-rate(k,fuel)*rates[k]["discount_rate"])
                row(terms+[(disc,-1)],low=0)
                row(terms+[(disc,-1),(flag,cap)],high=cap)
                row([(disc,1),(flag,-cap)],high=0)
                row([(disc,1),(flag,-rates[k]["commit_min_pairs"])],low=0)

    def solve(cost):
        ri,ci,values = [],[],[]
        for j,(terms,lo,hi) in enumerate(constraints):
            for i,v in terms:
                ri.append(j)
                ci.append(i)
                values.append(v)
        matrix = csr_matrix((values,(ri,ci)),shape=(len(constraints),len(keys)))
        low = np.array([r[1] for r in constraints])
        high = np.array([r[2] for r in constraints])
        if direct:
            equal = low==high
            has_upper = (~equal)&np.isfinite(high)
            has_lower = (~equal)&np.isfinite(low)
            from scipy.sparse import vstack
            return linprog(cost,A_eq=matrix[equal],b_eq=high[equal],
                           A_ub=vstack([matrix[has_upper],-matrix[has_lower]]),
                           b_ub=np.r_[high[has_upper],-low[has_lower]],
                           bounds=list(zip(np.zeros(len(keys)),upper)),method="highs")
        return milp(cost,integrality=integer,bounds=Bounds(0,upper),
                    constraints=LinearConstraint(matrix,low,high),
                    options={"mip_rel_gap":1e-8,"time_limit":75})

    if relax:
        shortages = [(key,1) for key in keys if isinstance(key,tuple) and len(key)==2]
        objective = np.zeros(len(keys))
        for key,_ in shortages:
            objective[index[key]] = 1
        phase = solve(objective)
        if phase.x is None:
            if phase.status==2 and not waive_min:
                return optimize(settings,demand,direct,pinned,True,True)
            raise RuntimeError(phase.message)
        row(shortages,high=phase.fun+1e-7)
    result = solve(obj)
    if result.x is None:
        if result.status!=2 or relax:
            raise RuntimeError(result.message)
        return optimize(settings,demand,direct,pinned,True)
    if result.status!=0:
        raise RuntimeError(result.message)

    flows = [(*key,float(x)) for key,x in zip(keys,result.x)
             if isinstance(key,tuple) and len(key)==4 and x>1e-6]
    opens = {d for d in available if d in index and result.x[index[d]]>.5}
    discounts = {(key[0],key[1]) for key,x in zip(keys,result.x)
                 if isinstance(key,tuple) and len(key)==3 and key[2]=="on" and x>.5}
    label = "Strict infeasible; maximum-service recovery" if relax else "Optimal; full demand"
    if waive_min:
        label += "; plant minimum waived"
    return flows,opens,label,discounts

def analyse(case,plan,solution,settings,demand):
    flows,opens,status,discounts = solution
    frows,monthly,util,zone_rows = [],[],[],[]
    for m,targets in demand.items():
        days = monthrange(*map(int,m.split("-")))[1]
        fixed = sum(dcs[d][6]*(1 if d=="D0" else settings.get("fixed",1)) for d in opens)
        stock = sum(dc_buffer(d)*policy.annual_holding_per_unit/12 for d in opens)
        pqty = dict.fromkeys(plants,0.)
        dqty = dict.fromkeys(dcs,0.)
        zqty = dict.fromkeys(zones,0.)
        lqty = dict.fromkeys(lane,0.)
        prod = freight = handling = hold = 0.
        for mm,p,d,z,q in flows:
            if m!=mm:
                continue
            keys = route(p,d,z)
            pqty[p] += q
            zqty[z] += q
            for k in keys:
                lqty[k] += q
            if d:
                dqty[d] += q
            p_cost = q*plants[p][5]
            f_cost = q*sum(rate(k,settings.get("fuel",1),(m,k) in discounts) for k in keys)
            h_cost = q*dcs[d][5]*settings.get("handling",1) if d else 0.
            i_cost = q*3/days*policy.annual_holding_per_unit/12 if d else 0.
            prod += p_cost
            freight += f_cost
            handling += h_cost
            hold += i_cost
            frows.append(dict(scenario=case,plan=plan,month=m,plant=p,dc=d or "Direct",zone=z,pairs=q,
                  trunk_lane=keys[0] if d else "",delivery_lane=keys[-1],transit_days=transit(keys),
                  zone_limit_days=zones[z][4]+settings.get("service",0),road_km=sum(lane[k]["road_km"] for k in keys),
                  production_rate=plants[p][5],freight_rate=f_cost/q,handling_rate=h_cost/q,
                  cycle_rate=i_cost/q,production_pkr=p_cost,freight_pkr=f_cost,handling_pkr=h_cost,
                  cycle_hold_pkr=i_cost))
        for p,q in pqty.items():
            cap = 0 if settings.get("outage")==p else plants[p][3]
            util.append(dict(scenario=case,plan=plan,month=m,node=p,kind="plant",pairs=q,capacity=cap,
                             utilization=q/cap if cap else 0,stock_pairs=0,stock_capacity=0))
            assert q <= cap+1e-5
            if plan != "As-is" and "waived" not in status and "no surviving" not in status:
                assert q >= (plants[p][4] if cap else 0)-1e-5
        for d,q in dqty.items():
            cap = dcs[d][3] if d in opens else 0
            used = q*3/days + (dc_buffer(d) if cap else 0)
            util.append(dict(scenario=case,plan=plan,month=m,node=d,kind="DC",pairs=q,capacity=cap,
                             utilization=q/cap if cap else 0,stock_pairs=used,stock_capacity=dcs[d][4] if cap else 0))
            assert q<=cap+1e-5 and used <= dcs[d][4]+1e-5
        for k,q in lqty.items():
            assert q<=lane[k]["monthly_fleet_pairs"]+1e-5
            if (m,k) in discounts:
                assert q>=rates[k]["commit_min_pairs"]-1e-5
        for z,q in zqty.items():
            assert q<=targets[z]+1e-5
            zone_rows.append(dict(scenario=case,plan=plan,month=m,zone=z,demand=targets[z],
                                  fulfilled=q,shortage=max(0,targets[z]-q)))
        if status.startswith("Optimal"):
            assert abs(sum(zqty.values())-sum(targets.values()))<1e-5
        assert abs(sum(pqty.values())-sum(zqty.values()))<1e-5
        monthly.append(dict(scenario=case,plan=plan,month=m,status=status,demand=sum(targets.values()),
            fulfilled=sum(zqty.values()),production_pkr=prod,freight_pkr=freight,handling_pkr=handling,
            fixed_pkr=fixed,cycle_hold_pkr=hold,safety_hold_pkr=stock,total_pkr=prod+freight+handling+fixed+hold+stock,
            open_dcs=" ".join(sorted(opens))))
    return frows,monthly,util,zone_rows

def scaled(multiplier):
    return {m:dict(zip(zones,split(round(sum(d.values())*multiplier),list(d.values())))) for m,d in dem.items()}

all_rows = [[],[],[],[]]

def record(case,plan,solution,settings,demand):
    for total,rows in zip(all_rows,analyse(case,plan,solution,settings,demand)):
        total.extend(rows)

base = optimize({},dem)
for case, settings in scenario_settings.items():
    settings = settings.copy()
    if settings.get("closure")=="BASE":
        settings["closure"] = sorted(base[1])[0]
    demand = scaled(settings.get("demand",1))
    record(case,"As-is",baseline(settings,demand),settings,demand)
    if case=="Base":
        record(case,"Transport LP",optimize(settings,demand,direct=True),settings,demand)
    record(case,"Network MILP",base if case=="Base" else optimize(settings,demand),settings,demand)
    if case!="Base" and settings.get("closure") not in base[1]:
        record(case,"Base footprint",optimize(settings,demand,pinned=base[1]),settings,demand)
    elif case!="Base":
        # Remaining base DCs can be used after closure, including a zero-DC footprint.
        record(case,"Base footprint",optimize(settings,demand,pinned=base[1]-{settings["closure"]}),settings,demand)

flows,monthly,util,zone_plan = [save(n,r,"outputs") for n,r in
    zip(("plan_flows","monthly_results","utilization","zone_plan"),all_rows)]

def summarize(m):
    vals = m[["demand","fulfilled","production_pkr","freight_pkr","handling_pkr","fixed_pkr",
              "cycle_hold_pkr","safety_hold_pkr","total_pkr"]].sum()
    opens = m.open_dcs.iloc[0].split()
    return dict(**vals.to_dict(),fill_rate=vals.fulfilled/vals.demand,
         pkr_per_pair=vals.total_pkr/vals.fulfilled if vals.fulfilled else None,
         annualized_pkr=vals.total_pkr/2,open_dcs=" ".join(opens),
         setup_cash_pkr=sum(dcs[d][7] for d in opens if d!="D0"),status=m.status.iloc[0])

summary = save("scenario_results",[dict(scenario=s,plan=p,**summarize(g)) for (s,p),g in
                   monthly.groupby(["scenario","plan"],sort=False)],"outputs")

sensitivity = []
for driver,levels in {"fixed":[.5,1,2,3,4],"handling":[.5,1,1.5],
                      "fuel":[.7,1,1.5],"demand":[.70,1,1.30],
                      "service":[-2,-1,0,1]}.items():
    for level in levels:
        setting = {driver:level}
        demand = scaled(setting.get("demand",1))
        sol = optimize(setting,demand)
        trial = pd.DataFrame(analyse("Sensitivity","MILP",sol,setting,demand)[1])
        existing = pd.DataFrame(analyse("Sensitivity","As-is",baseline(setting,demand),setting,demand)[1])
        a,b = summarize(trial),summarize(existing)
        sensitivity.append(dict(driver=driver,level=level,open_dcs=a["open_dcs"],
            annualized_pkr=a["annualized_pkr"],baseline_annualized_pkr=b["annualized_pkr"],
            fill_rate=a["fill_rate"],baseline_fill=b["fill_rate"],
            annual_savings_like_for_like=b["annualized_pkr"]-a["annualized_pkr"]
            if a["fill_rate"]>1-1e-7 and b["fill_rate"]>1-1e-7 else None,status=a["status"]))
save("sensitivity",sensitivity,"outputs")

# Historical-style baseline order lines. Each buyer release is fulfilled by a
# consolidated carrier batch; only the delivered leg is one row per order.
history = []
delivery_rollups = []
as_is = zone_plan.query("scenario=='Base' and plan=='As-is'")
for m,zones_demand in dem.items():
    days = monthrange(*map(int,m.split("-")))[1]
    seasonal = season[int(m[5:])-1]
    for z,amount in zones_demand.items():
        planned = int(round(as_is.loc[(as_is.month==m)&(as_is.zone==z),"fulfilled"].item()))
        # 66–70 independent order lines per zone-month; pooled through weekly batches.
        count = 67 + (int(z[-2:])%4)
        batch_loads = split(planned-count,rng.uniform(.4,2.1,count)) + 1
        key = f"D0-{z}"
        kmeta,r = lane[key],rates[key]
        for week,indices in enumerate(np.array_split(np.arange(count),4)):
            qty = int(batch_loads[indices].sum())
            slots = ceil(qty/r["truck_slot_pairs"])
            actual_pkr = round(max(qty*rate(key),slots*r["minimum_charge_slot"]),2)
            day = 2+week*7
            dispatch = pd.Timestamp(f"{m}-{day:02}")
            due = dispatch+pd.Timedelta(days=kmeta["lead_days"]+1)
            batch_delay = int(rng.choice([0,1,2,3],p=[.87,.05,.06,.02]))
            delivered = dispatch+pd.Timedelta(days=kmeta["lead_days"]+batch_delay)
            batch = f"{m}-{z}-W{week+1}"
            freight = split(round(actual_pkr*100),batch_loads[indices])/100
            delivery_rollups.append(dict(batch=batch,month=m,lane=key,pairs=qty,slot_count=slots,
                slot_capacity_pairs=slots*r["truck_slot_pairs"],freight_pkr=actual_pkr))
            for j,i in enumerate(indices):
                q = int(batch_loads[i])
                damage = int(rng.random()<.017)
                identifier = f"{m}-{z}-{i+1:03}"
                history.append(dict(shipment_id="SH-"+identifier,order_id="ORD-"+identifier,batch=batch,
                    lane=key,sku=SKU,zone=z,month=m,dispatch=dispatch.date(),promised=due.date(),
                    delivered=delivered.date(),quantity_pairs=q,gross_tonne=q*kg_pair/1000,
                    freight_pkr=freight[j],damage_pairs=damage,on_time=int(delivered<=due),
                    otif=int(delivered<=due and damage==0),provenance="SYNTHETIC seed 42"))
shipments = save("shipments",history)
batches = save("shipment_batches",delivery_rollups)
demand_data = save("demand_monthly",[dict(month=m,sku=SKU,zone=z,unconstrained_pairs=q,
    fulfilled_pairs=int(round(as_is.loc[(as_is.month==m)&(as_is.zone==z),"fulfilled"].item())),
    seasonality=season[int(m[5:])-1],event_flag="Peak booking" if int(m[5:]) in (10,11) else "Routine",
    provenance="SYNTHETIC; annual M1 scale and assumed zone mix") for m,t in dem.items() for z,q in t.items()])
# Join dimensions at their true grain. Demand quantities stay in their own fact.
fact = shipments.merge(book["lanes_and_distances"],on="lane",validate="many_to_one",suffixes=("","_lane"))
fact = fact.merge(demand_data[["month","zone","sku","seasonality","event_flag"]],
                  on=["month","zone","sku"],validate="many_to_one")
fact["tonne_km"] = fact.gross_tonne*fact.road_km
save("shipment_fact",fact,"outputs")

# Independent toy calculation: use source A up to its binding 60-unit limit,
# then buy the remaining 40 from B; 60 x 12 + 40 x 17 = 1,400.
toy = linprog([12,17],A_eq=[[1,1]],b_eq=[100],bounds=[(0,60),(0,100)],method="highs")
planned = monthly.query("scenario=='Base' and plan=='As-is'").iloc[0]
jan = flows.query("scenario=='Base' and plan=='As-is' and month==@months[0]")
first = shipments.iloc[0]
checks = [
    ("Toy LP by hand",1400,toy.fun),
    ("BOM v1.0 cartons per thousand",50,ceil(1000/carton)),
    ("M2 normal reorder point",int(policy.normal_rop),ceil(policy.lead_days*policy.mean_daily +
        policy.z*sqrt(policy.lead_days)*policy.sd_daily)),
    ("January baseline total PKR",planned.total_pkr,
        sum(jan.pairs*jan.production_rate)+sum(jan.pairs*jan.freight_rate)+sum(jan.pairs*jan.handling_rate)
        +sum(jan.pairs*jan.cycle_rate)+dcs["D0"][6]+policy.safety_stock*(policy.unit_cost*policy.holding_rate+policy.storage)/12),
    ("First order tonne-km",first.quantity_pairs*.00085*lane[first.lane]["road_km"],fact.iloc[0].tonne_km),
    ("Shipment rows retained",len(shipments),len(fact)),
    ("Baseline fulfilled versus shipment pairs",demand_data.fulfilled_pairs.sum(),shipments.quantity_pairs.sum()),
    ("Carrier batch allocation cents",round(batches.freight_pkr.sum()*100),round(shipments.freight_pkr.sum()*100)),
]
assert shipments.shipment_id.is_unique and shipments.order_id.is_unique and len(shipments)>=15000
assert not shipments.isna().any().any()
assert ((shipments.dispatch<=shipments.delivered)&(shipments.dispatch<=shipments.promised)).all()
assert ((shipments.damage_pairs<=shipments.quantity_pairs)&(shipments.quantity_pairs>0)).all()
assert set(shipments.lane)<=set(lane) and set(lane)==set(rates)
assert all(l["origin"] in xy and l["destination"] in xy for l in lane.values())
assert np.allclose(shipments.groupby(["month","zone"]).quantity_pairs.sum(),
                   demand_data.set_index(["month","zone"]).fulfilled_pairs)
assert np.allclose(batches.set_index("batch").sort_index().freight_pkr,
                   shipments.groupby("batch").freight_pkr.sum())
assert np.allclose(season.mean(),1)
assert (flows.transit_days<=flows.zone_limit_days).all()
assert np.allclose(monthly.total_pkr,monthly[["production_pkr","freight_pkr","handling_pkr","fixed_pkr",
                                                      "cycle_hold_pkr","safety_hold_pkr"]].sum(axis=1))
assert all(np.isclose(actual,expected,atol=1e-5,rtol=1e-10) for _,expected,actual in checks), checks
save("independent_checks",[dict(check=k,expected=e,observed=o,delta=o-e,result="PASS") for k,e,o in checks],"outputs")

dictionary = []
grains = {
    "nodes":"node","demand_monthly":"month × SKU × zone","supply":"plant × one SKU",
    "lanes_and_distances":"directed lane","freight_rates":"directed lane","dc_costs":"DC",
    "shipments":"delivered order line","shipment_batches":"consolidated delivery batch",
    "inventory_params":"SKU × DC","constraints":"constraint × scope","scenarios":"scenario",
    "plan_flows":"scenario × plan × month × plant × DC/direct × zone",
    "monthly_results":"scenario × plan × month","utilization":"scenario × plan × month × plant/DC",
    "zone_plan":"scenario × plan × month × zone","scenario_results":"scenario × plan",
    "sensitivity":"driver × level","independent_checks":"independent check",
    "shipment_fact":"delivered order line"
}
for name,frame in book.items():
    for field,kind in frame.dtypes.items():
        unit = ("PKR" if "pkr" in field else "pairs" if "pairs" in field or field in
            ("demand","fulfilled","shortage","capacity","safety_stock") else
            "km" if field=="road_km" else "tonne-km" if field=="tonne_km" else
            "metric tonne" if field=="gross_tonne" else "days" if "days" in field else "see field definition")
        dictionary.append(dict(table=name,grain=grains[name],field=field,dtype=str(kind),unit=unit,
            definition=field.replace("_"," ").capitalize()))
save("data_dictionary",dictionary,"docs")

manifest = dict(sku=SKU,seed=42,orders=len(shipments),months=len(months),zones=len(zones),
    annual_demand_pairs=annual,model_label=NOTICE,primary_bom="NML-BOM-MJ-001 v1.0 (approved in Milestone 2)",
    shipment_pairs=int(shipments.quantity_pairs.sum()),modeled_otif=float(shipments.otif.mean()),
    checks_passed=len(checks),base_dc=sorted(base[1]))
(ROOT/"outputs/validation.json").write_text(json.dumps(manifest,indent=2)+"\n")
print(json.dumps(manifest,indent=2))
print(summary[["scenario","plan","annualized_pkr","fill_rate","open_dcs"]].to_string(index=False))
