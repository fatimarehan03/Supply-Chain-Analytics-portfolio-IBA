"""Build portable dashboards, a network map and workbook input tables."""
from pathlib import Path
import json
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parent

def read(path):
    return pd.read_csv(ROOT/(path+".csv"),keep_default_na=False)

def records(df):
    return json.loads(df.to_json(orient="records",double_precision=12))

nodes=read("data/nodes")
flows=read("outputs/plan_flows")
monthly=read("outputs/monthly_results")
scenarios=read("outputs/scenario_results")
util=read("outputs/utilization")
zone=read("outputs/zone_plan")
fact=read("outputs/shipment_fact")
batches=read("data/shipment_batches")
lanes=read("data/lanes_and_distances")
sensitivity=read("outputs/sensitivity")
base=flows.query("scenario=='Base' and plan=='Network MILP'")
baseline=monthly.query("scenario=='Base' and plan=='As-is'")
base_detail=flows.query("scenario=='Base'")
aug=fact.groupby(["month","zone","lane"],as_index=False).agg(
    orders=("shipment_id","size"),pairs=("quantity_pairs","sum"),freight=("freight_pkr","sum"),
    tonne_km=("tonne_km","sum"),on_time=("on_time","sum"),otif=("otif","sum"),damage=("damage_pairs","sum"))
batch=batches.groupby(["month","lane"],as_index=False).slot_capacity_pairs.sum()
aug=aug.merge(batch,on=["month","lane"],validate="one_to_one").merge(
    lanes[["lane","monthly_fleet_pairs"]],on="lane",validate="many_to_one")
aug["exceptions"]=aug.orders-aug.otif
names=dict(zip(nodes.node,nodes.name))
data=dict(operations=records(aug),util=records(util),names=names,monthly=records(monthly),
          scenario=records(scenarios),zone=records(zone),sens=records(sensitivity),
          flows=records(flows.groupby(["scenario","plan","month","plant","dc","zone"],as_index=False).pairs.sum()))
template=(ROOT/"dashboard_template.html").read_text()
for view in ["Distribution","COO","CEO"]:
    (ROOT/"dashboards"/(view+".html")).write_text(template.replace("__VIEW__",view).replace("__DATA__",json.dumps(data)))

fig,ax=plt.subplots(figsize=(10,7),facecolor="#f2f6fa")
ax.set_facecolor("#f2f6fa")
points=nodes.set_index("node")
for row in base.groupby(["plant","dc","zone"],as_index=False).pairs.sum().itertuples():
    ids=[row.plant,row.dc,row.zone]
    ax.plot(points.loc[ids].longitude,points.loc[ids].latitude,c="#3884a1",alpha=.29,linewidth=.6+row.pairs/12000,zorder=1)
styles={"Plant":("s","#163659"),"DC":("D","#b08145"),"Demand zone":("o","#177d89"),
        "Upstream fabric plant":("^","#7b6491"),"Import gateway":("v","#596b80")}
offsets={"P1":(-24,-22),"P2":(-47,9),"D0":(-40,14),"D1":(15,-1),"Z01":(11,10),
         "Z02":(-37,-11),"U1":(-38,-7),"Z09":(-34,-8),"Z10":(13,-13),"D3":(-34,15),
         "I1":(-34,-24),"Z08":(14,10),"D2":(10,14),"Z03":(-35,-9),"D4":(-34,-12),"Z05":(9,10)}
for label,(marker,color) in styles.items():
    group=nodes[nodes.type==label]
    ax.scatter(group.longitude,group.latitude,marker=marker,color=color,label=label,zorder=3)
    for row in group.itertuples():
        ax.annotate(row.node,(row.longitude,row.latitude),xytext=offsets.get(row.node,(7,7)),
                    textcoords="offset points",fontsize=8,color="#163659")
ax.legend(loc="center left",bbox_to_anchor=(1.0,.5),frameon=False)
ax.set_xlim(66.1,75.5)
ax.set_ylim(24.0,35)
ax.set_xlabel("Approximate longitude (°E)")
ax.set_ylabel("Approximate latitude (°N)")
ax.grid(alpha=.2)
ax.set_title("Pakistan distribution network | Base MILP flows",loc="left",fontsize=15,weight="bold")
fig.text(.07,.025,"Illustrative model built from public information and synthetic data. Not company internal data.\n"
         "DC and demand-zone pins are indicative. Lines indicate model flows; road routing is estimated.",fontsize=9)
fig.tight_layout(rect=[0,.075,.98,.98])
fig.savefig(ROOT/"dashboards/network_map.png",dpi=160)
plt.close(fig)

excel=dict(Scenarios=records(scenarios),Monthly=records(monthly),Flows=records(base_detail),
    Demand=records(read("data/demand_monthly")),Nodes=records(nodes),
    Operations=records(aug),Utilization=records(util.query("scenario=='Base'")),
    Sensitivity=records(sensitivity),Checks=records(read("outputs/independent_checks")),
    Inventory=records(read("data/inventory_params")),Supply=records(read("data/supply")),
    Lanes=records(lanes),Rates=records(read("data/freight_rates")),DCs=records(read("data/dc_costs")))
(ROOT/"outputs/workbook_data.json").write_text(json.dumps(excel))
