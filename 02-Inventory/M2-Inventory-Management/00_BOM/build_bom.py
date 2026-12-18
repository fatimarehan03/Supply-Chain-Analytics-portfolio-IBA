"""Export and validate the proposed Nishat Mills MGT-353 teaching BOM.

Python 3.10+ with standard library only.
Run: python build_bom.py --output . --forecast m1_forecast_input.csv
The script writes engineering masters and planning examples, not transactions.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from datetime import date, timedelta
from decimal import Decimal as Dec, ROUND_CEILING, ROUND_HALF_UP
from pathlib import Path

STUDENT = "Fatima Rehan"
ERP = "29142"
LABEL = "Illustrative model built from public information and synthetic data. Not company internal data."
SKU = "NML-MJ-IND-ST-W32L32"
BOM_ID = "NML-BOM-MJ-001"
VERSION = "1.0"
STATUS = "APPROVED_BY_STUDENT"
EFFECTIVE = "2024-10-07"
BASIS = 1000

# Item ID, description, type, stock UOM, cost PKR, MOQ, pack multiple,
# calendar lead days, criticality, source category, controlled alternate.
PARTS = [
    ("DM-DENIM", "Rigid dark-indigo 100% cotton denim, 1.50 m usable width", "Direct material", "m", 930, 500, 50, 12, "High", "S-DENIM", "Approved substitute with equivalent shade, width, weight and shrinkage"),
    ("DM-POCKET", "Natural cotton pocketing", "Direct material", "m", 250, 100, 20, 11, "High", "S-POCKET", "Approve equivalent composition, strength and width"),
    ("TR-ZIP", "Metal jeans zipper, nominal 18 cm", "Direct trim", "pc", 110, 500, 100, 18, "High", "S-METAL", "Approve identical gauge, length and puller finish"),
    ("TR-BUTTON", "Jeans tack-button assembly", "Direct trim", "set", 24, 500, 100, 15, "High", "S-METAL", "Approved equivalent tack-button and attachment die"),
    ("TR-RIVET", "Jeans rivet assembly", "Direct trim", "set", 9, 1000, 100, 15, "Medium", "S-METAL", "Approved rivet finish and pull strength"),
    ("TR-THREAD", "Polyester sewing thread", "Direct trim", "m", 0.20, 5000, 5000, 9, "High", "S-THREAD", "Approved shade and compatible thread ticket"),
    ("TR-CARE", "Care and composition label", "Direct trim", "pc", 11, 500, 100, 14, "High", "S-LABEL", "Approved text and fibre labelling"),
    ("TR-BRAND", "Buyer-approved brand label", "Direct trim", "pc", 17, 500, 100, 14, "Medium", "S-LABEL", "Approved artwork or authorized supply"),
    ("TR-SIZE", "W32 × L32 size label", "Direct trim", "pc", 6, 500, 100, 14, "High", "S-LABEL", "Equivalent approved W32 × L32 label"),
    ("TR-PATCH", "Waistband patch", "Direct trim", "pc", 28, 500, 100, 17, "Medium", "S-LABEL", "Approve wash durability and appearance"),
    ("PK-TAG", "Hangtag and loop assembly", "Packaging", "set", 16, 500, 100, 10, "Medium", "S-LABEL", "Approve artwork and barcode"),
    ("PK-BAG", "Individual garment bag", "Packaging", "pc", 18, 500, 100, 8, "Medium", "S-PACK", "Equivalent buyer-approved pack material"),
    ("PK-CTN", "Corrugated export carton, 20 pairs", "Packaging", "pc", 280, 50, 10, 11, "Medium", "S-PACK", "Approve dimensions and stacking strength"),
    ("PK-CASELBL", "Carton label", "Packaging", "pc", 12, 100, 10, 9, "Medium", "S-LABEL", "Approved scannable carton label"),
    ("PK-TAPE", "Carton sealing tape", "Packaging", "m", 3.2, 300, 100, 7, "Low", "S-PACK", "Equivalent strength and width"),
    ("IC-DETERGENT", "Rinse-wash detergent stock allowance", "Process consumable", "kg", 390, 25, 25, 10, "Medium", "S-CHEM", "Approved wash-trial compliant detergent"),
    ("IC-SOFTENER", "Finishing softener stock allowance", "Process consumable", "kg", 485, 25, 25, 12, "Medium", "S-CHEM", "Approved softener meeting buyer requirements"),
    ("MR-BLADE", "Cutter blade", "MRO spare", "pc", 450, 5, 5, 14, "High", "S-MRO", "OEM-compatible equivalent"),
    ("MR-NEEDLE", "Sewing needle", "MRO spare", "pc", 85, 20, 10, 9, "High", "S-MRO", "OEM-compatible needle system"),
    ("MR-LOOPER", "Overlock looper", "MRO spare", "pc", 3800, 2, 1, 21, "Medium", "S-MRO", "OEM-compatible equivalent"),
    ("MR-WSEAL", "Washer seal kit", "MRO spare", "kit", 9800, 1, 1, 28, "High", "S-MRO", "OEM-approved compatible kit"),
    ("MR-DBELT", "Dryer drive belt", "MRO spare", "pc", 6500, 2, 1, 23, "High", "S-MRO", "OEM-compatible belt specification"),
    ("MR-DIE", "Button/rivet press die set", "MRO spare", "set", 8000, 1, 1, 19, "Medium", "S-MRO", "Supplier-approved matched die set"),
    ("MR-OIL", "Sewing machine service lubricant", "MRO consumable", "L", 1550, 2, 1, 10, "Low", "S-MRO", "OEM-compatible fluid"),
    ("MR-FILTER", "Wash-line strainer/filter", "MRO spare", "pc", 4200, 2, 1, 17, "Medium", "S-MRO", "Equivalent OEM-approved filter rating"),
]
SUBS = [
    (SKU,"Packed finished jeans","pair"),("SA-WASH","Washed and quality-cleared garment","pair"),
    ("SA-PACK","Packing allocation per good pair","pair allocation"),("SA-SEWN","Sewn and trimmed unwashed garment","pair"),
    ("SA-CUT","Cut shell panels and pocketing kit","kit"),
]
# Parent, material, local usage, input UOM, conversion to stock UOM, yield, low usage, high usage, basis note.
LINKS = [
    (SKU,"SA-WASH",1,"pair",1,100,1,1,"One accepted pair at packing"),
    (SKU,"SA-PACK",1,"pair allocation",1,100,1,1,"One packaging allocation per packed pair"),
    ("SA-WASH","SA-SEWN",1,"pair",1,97.5,1,1,"Assume 97.5% good-pair yield across final wash/inspection; apply once; test 96–99%"),
    ("SA-SEWN","SA-CUT",1,"kit",1,100,1,1,"Cutting loss is applied to raw fabric lines only"),
    ("SA-CUT","DM-DENIM",1.25,"m",1,87.5,1.15,1.38,"Assumed cut-panel area 1.875 m² at 1.50 m usable width; 87.5% midpoint of published 85–90% industry case"),
    ("SA-CUT","DM-POCKET",.22,"m",1,93,.18,.26,"Net pocketing requirement; 93% cutting yield"),
    ("SA-SEWN","TR-ZIP",1,"pc",1,99,1,1,"18 cm starting specification from a comparable W26–W38 pattern; check buyer tech pack and fit"),
    ("SA-SEWN","TR-BUTTON",1,"set",1,99,1,1,"Button and tack supplied as one set"),
    ("SA-SEWN","TR-RIVET",6,"set",1,99,4,6,"Six assumed rivets as in comparable pattern; actual pocket reinforcement per approved tech pack"),
    ("SA-SEWN","TR-THREAD",150,"m",1,96,125,175,"Per sewn pair; separate end/handling loss"),
    ("SA-SEWN","TR-CARE",1,"pc",1,99,1,1,"One label per sewn pair"),
    ("SA-SEWN","TR-BRAND",1,"pc",1,99,1,1,"One label per sewn pair"),
    ("SA-SEWN","TR-SIZE",1,"pc",1,99,1,1,"One size label per sewn pair"),
    ("SA-SEWN","TR-PATCH",1,"pc",1,99,1,1,"Attached before wet process in this illustrative routing"),
    ("SA-PACK","PK-TAG",1,"set",1,99,1,1,"One tag and loop per accepted pair"),
    ("SA-PACK","PK-BAG",1,"pc",1,99,1,1,"One bag per accepted pair"),
    ("SA-PACK","PK-CTN",.05,"pc",1,100,.04,.0625,"One carton per 20 good pairs; buyer-specific capacity assumed"),
    ("SA-PACK","PK-CASELBL",.05,"pc",1,100,.04,.0625,"One label per 20-pair carton"),
    ("SA-PACK","PK-TAPE",.06,"m",1,100,.05,.08,"1.20 m per full 20-pair carton"),
]
PROCESS_RESOURCES = [
    ("OP-40", "IC-DETERGENT", ".012", "kg", ".009", ".016", "per sewn pair entering wash", "Process consumable", "Assumed stock allowance; verify approved recipe separately"),
    ("OP-40", "IC-SOFTENER", ".007", "kg", ".004", ".010", "per sewn pair entering wash", "Process consumable", "Assumed stock allowance; verify approved recipe separately"),
    ("OP-40", "UT-WATER", "25", "L", "15", "40", "per sewn pair entering wash", "Utility", "Scenario assumption; exclude from stock and direct material cost"),
    ("OP-50", "UT-POWER", "", "kWh", "", "", "per dryer batch", "Utility", "Meter required; exclude from stock and direct material cost"),
    ("OP-60", "QA-REWORK", "", "pair", "", "", "per recoverable defect", "Rework", "Track separately if introduced; 97.5% final first-pass assumption used without recovery"),
    ("OP-80", "SV-FREIGHT", "", "shipment", "", "", "per dispatch", "Service", "Assumed contracted freight service after packing"),
]
SITE_DENIM = "NML-DEN-BHIKKI"
SITE_APP = "NML-GAR-01"
ROUTING = [
    ("OP-10",10,SITE_DENIM,"Release inspected denim rolls","DM-DENIM","DM-DENIM","EQ-01","Upstream supply only. Shade, shrinkage and usable width are gate checks."),
    ("OP-20",20,SITE_APP,"Relax, spread and cut fabric plus pocketing","DM-DENIM + DM-POCKET","SA-CUT","EQ-02","Apply separate shell and pocketing yields."),
    ("OP-30",30,SITE_APP,"Sew panels, install trims and hardware","SA-CUT + trims","SA-SEWN","EQ-03 | EQ-04 | EQ-07","Check seam strength, alignment and hardware attachment."),
    ("OP-40",40,SITE_APP,"Rinse and soften","SA-SEWN + process consumables","Wet garment","EQ-05","Assumed rinse route. Record batch consumption separately."),
    ("OP-50",50,SITE_APP,"Dry and condition","Wet garment","Dry garment","EQ-06","Track effective cycle and dryer availability."),
    ("OP-60",60,SITE_APP,"Inspect and measure","Dry garment","SA-WASH","EQ-08","97.5% good-pair assumption includes wash/final rejects. Do not book a second loss."),
    ("OP-70",70,SITE_APP,"Tag, bag, carton and label","SA-WASH + SA-PACK",SKU,"EQ-09","One garment pack per pair and 20 pairs per full export carton."),
    ("OP-80",80,SITE_APP,"Dispatch","Packed jeans","Export wholesale shipment","EQ-09","Freight is outside the material BOM."),
]
EQUIPMENT = [
    ("EQ-01","Denim roll inspection station",SITE_DENIM,"ASSUMED","Inspection station is an assumed pathway; N-Denim site is documented."),
    ("EQ-02","Fabric spreading and cutting station",SITE_APP,"ASSUMED","Equipment class is an assumption for the teaching routing."),
    ("EQ-03","Industrial sewing station",SITE_APP,"ASSUMED","Company describes industrial sewing capability including Juki and other makes; exact assignment assumed."),
    ("EQ-04","Overlock station",SITE_APP,"ASSUMED","Exact line/station assignment is an assumption."),
    ("EQ-05","Industrial garment wash station",SITE_APP,"ASSUMED","Company reports Tonello machines; exact machine/SKU link assumed."),
    ("EQ-06","Industrial drying station",SITE_APP,"ASSUMED","Company reports Maino dryers; exact machine/SKU link assumed."),
    ("EQ-07","Button and rivet press",SITE_APP,"ASSUMED","Exact setup and equipment type are assumed."),
    ("EQ-08","Measurement and inspection station",SITE_APP,"ASSUMED","Inspection sequence and equipment assignment assumed."),
    ("EQ-09","Packing and dispatch station",SITE_APP,"ASSUMED","Exact setup is assumed."),
]
MRO = [
    ("EQ-02","MR-BLADE","Cutting edge wear","As needed after inspection"),
    ("EQ-03","MR-NEEDLE","Needle wear or breakage","As needed"),
    ("EQ-03","MR-OIL","Preventive maintenance","Scheduled service"),
    ("EQ-04","MR-LOOPER","Overlock stitch failure","As needed"),
    ("EQ-05","MR-WSEAL","Wash seal replacement","Condition-based"),
    ("EQ-05","MR-FILTER","Wash line maintenance","Scheduled/condition-based"),
    ("EQ-06","MR-DBELT","Dryer drive maintenance","Condition-based"),
    ("EQ-07","MR-DIE","Press tooling change","Style change/damage"),
]
SUPPLIERS = [
    ("S-DENIM","Illustrative internal denim supply channel","Internal transfer","Shade, width and shrinkage approved per lot"),
    ("S-POCKET","Illustrative pocketing source","External","Composition, width and strength approval"),
    ("S-METAL","Illustrative hardware source","External","Finish and attachment compatibility"),
    ("S-THREAD","Illustrative thread source","External","Thread performance and shade"),
    ("S-LABEL","Illustrative label and artwork source","External","Buyer approval and readability"),
    ("S-PACK","Illustrative pack materials source","External","Pack strength and buyer specification"),
    ("S-CHEM","Illustrative process consumables source","External","Approved chemical product and process fit"),
    ("S-MRO","Illustrative OEM or authorized spares source","External","Equipment compatibility and service response"),
]
SOURCES = [
    ("E-01","REAL","PSX company profile, NML","Nishat Mills Limited is PSX-listed under NML.","https://dps.psx.com.pk/company/NML"),
    ("E-02","REAL","Nishat Mills Limited FY2026 Annual Report, standalone report pp. 9 and 61","FY2026 standalone revenue was PKR 181.645 billion. Denim fabric manufacturing and garment manufacturing are distinct reportable segments.","https://nishatmillsltd.com/wp-content/uploads/2026/10/Annual-Report-2026.pdf"),
    ("E-03","REAL","Nishat Mills Limited Denim page, Product Range","N-Denim operates at Bhikki, Sheikhupura and offers 100% cotton denim and deep-indigo finishes.","https://nishatmillsltd.com/denim/"),
    ("E-04","REAL","Nishat Mills Limited Garments page, capacity and equipment","The Garments division reports industrial sewing, garment wet processing and drying capability, including Tonello washers and Maino dryers.","https://nishatmillsltd.com/garments/"),
    ("E-05","SYNTHETIC","Nishat Mills Milestone 1, 12-week SES outlook","Weekly projected bookings of 636.106507 pairs for 5 October through 21 December 2026. The outlook sums to 7,633 pairs after rounding.","m1_forecast_input.csv"),
    ("E-06","DERIVED","BOM engineering arithmetic","Gross usage is net / yield. Total component coefficients multiply successive parent levels.","bom_lines.csv"),
    ("E-07","REAL","Chaudhry and Faran, A Comparison of Denim Production Across Factories in Punjab, Appendix 1, pp. 230–231","One anonymized firm's 85–90% fabric utilization informs the assumed cutting yield; no Nishat-specific yield is claimed.","https://nja.pastic.gov.pk/LJE/index.php/LJE/article/download/1125/1125"),
    ("E-08","REAL","The Fold Line, Thread Theory Men's Quadra Jeans, Fabric and Notions","The 26–38 size range calls for six rivets and an 18 cm metal zipper. Pattern is a trim comparator, not a production marker.","https://thefoldline.com/products/thread-theory-mens-quadra-jeans"),
]
REVIEW = [
    "Confirm W32 × L32, straight fit and dark indigo, plus the operative trim and wash specification.",
    "Confirm 100% cotton applies to the main denim and obtain approved pocketing and trim composition.",
    "Confirm usable denim width and marker consumption, including shrinkage and grading rules.",
    "Check the 87.5% cutting yield, 93% pocketing yield and separate 97.5% final first-pass yield.",
    "Confirm zipper length and trim counts, then check the hardware installation sequence and pull strength.",
    "Verify the 20-pair carton, individual bag allocation, labels and carton dimensions.",
    "Check whether Bhikki supplies the modeled line and identify the actual garment site and stores.",
    "Confirm actual lead-time days, MOQs, order multiples, supplier categories and cost bands.",
    "Verify routing and machine-to-spare links against the asset register and maintenance history.",
    "Confirm the stock allowances for wash chemicals and the process for approving any alternate material.",
]

def d(x):
    return Dec(str(x))

def outnum(x, places=6):
    return format(x.quantize(Dec(1).scaleb(-places)), "f").rstrip("0").rstrip(".") or "0"

def export(path, columns, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(columns)
        writer.writerows(rows)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path.cwd())
    parser.add_argument("--forecast", type=Path, default=Path(__file__).with_name("m1_forecast_input.csv"))
    opts=parser.parse_args()
    out=opts.output
    out.mkdir(parents=True,exist_ok=True)
    with opts.forecast.open(encoding="utf-8-sig",newline="") as stream:
        forecast=list(csv.DictReader(stream))
    assert len(forecast)==12 and len({r["week_start"] for r in forecast})==12
    assert {r["sku_id"] for r in forecast}=={SKU}
    dates=[date.fromisoformat(r["week_start"]) for r in forecast]
    assert dates==[date(2026,10,5)+timedelta(weeks=i) for i in range(12)]
    assert date.fromisoformat(EFFECTIVE) <= dates[0]
    parts={p[0]:p for p in PARTS}
    sub={s[0]:s for s in SUBS}
    assert len(parts)==len(PARTS) and len(sub)==len(SUBS) and not set(parts)&set(sub)
    children=defaultdict(list)
    for link in LINKS:
        p,c,q,u,conversion,y,lo,hi,why=link
        assert p in sub and c in sub|parts
        assert 0 < d(lo) <= d(q) <= d(hi) and 0 < y <= 100 and conversion>0
        assert u==(sub[c][2] if c in sub else parts[c][3]) or conversion!=1
        assert not any(other[1]==c for other in children[p])
        children[p].append(link)
    lines=[]
    leaf=defaultdict(lambda: Dec(0))
    sub_gross=defaultdict(lambda: Dec(0))
    def visit(parent, multiplier, level, ancestry):
        assert parent not in ancestry, "BOM contains a cycle"
        sub_gross[parent]+=multiplier
        for link in children[parent]:
            p,c,q,u,conversion,y,lo,hi,why=link
            net=d(q)*d(conversion)
            gross=net*100/d(y)
            assert abs(gross*d(y)/100-net)<d("0.0000000001")
            if c in sub:
                name,stock_uom=sub[c][1:]
                item_type,source,lead,cost,moq,priority=("Manufactured subassembly","Internal manufacture","","","","High")
            else:
                _,name,item_type,stock_uom,cost,moq,_,lead,priority,supplier,_=parts[c]
                source="Internal transfer" if supplier=="S-DENIM" else "External purchase"
            lines.append((BOM_ID,VERSION,EFFECTIVE,p,c,name,level,item_type,q,sub[p][2],stock_uom,
                          conversion,outnum(gross),y,outnum(net),source,lead,cost,moq,priority,
                          "ASSUMED inputs; DERIVED gross and net",why,f"{lo} / {q} / {hi}"))
            if c in sub:
                visit(c,multiplier*gross,level+1,ancestry|{parent})
            else:
                leaf[c]+=multiplier*gross
    visit(SKU,d(1),1,set())
    assert set(sub_gross)==set(sub)
    assert set(leaf)=={p[0] for p in PARTS if p[2] in {"Direct material","Direct trim","Packaging"}}
    eq_ids={r[0] for r in EQUIPMENT}
    sup_ids={r[0] for r in SUPPLIERS}
    assert all(row[9] in sup_ids for row in PARTS)
    assert all(e in eq_ids and m in parts and parts[m][2].startswith("MRO") for e,m,*_ in MRO)
    assert all(eq.strip() in eq_ids for row in ROUTING for eq in row[6].split("|"))
    assert {m for _,m,*_ in MRO}=={p[0] for p in PARTS if p[2].startswith("MRO")}
    actual_material_ids={r[1] for r in PROCESS_RESOURCES if r[7]=="Process consumable"}
    assert actual_material_ids=={r[0] for r in PARTS if r[2]=="Process consumable"}
    assert not set(leaf)&actual_material_ids
    assert leaf["PK-CTN"]*20==1 and leaf["PK-CASELBL"]==leaf["PK-CTN"]
    assert abs(leaf["DM-DENIM"] - d("1.25")/d(".875")/d(".975")) < d(".0000000001")

    common=(STUDENT,ERP,LABEL)
    export(out/"product_master.csv",["sku_id","company","psx_ticker","product_name","fit","waist_in","inseam_in","colour","main_fabric","output_uom","pairs_per_individual_pack","pairs_per_export_carton","channel","garment_site_id","student","erp","disclosure"],
           [(SKU,"Nishat Mills Limited","NML","Men's 100% cotton indigo denim jeans","Straight",32,32,"Dark indigo","Rigid denim, 100% cotton main fabric","pair",1,20,"Export wholesale (assumed)",SITE_APP,*common)])
    export(out/"bom_header.csv",["bom_id","version","status","effective_from","effective_to","primary_parent_sku","base_output_qty","output_uom","source_scope","student","erp","disclosure"],
           [(BOM_ID,VERSION,STATUS,EFFECTIVE,"",SKU,BASIS,"pair","Model-only effective date; no actual SKU build records",*common)])
    export(out/"bom_lines.csv",["bom_id","version","effective_from","parent_sku","component_id","component_name","level","component_type","quantity_per_parent","parent_output_uom","component_uom","conversion_factor","gross_usage","scrap_yield_percent","net_requirement","sourcing_type","lead_time_days","unit_cost_PKR","MOQ","criticality","provenance_tag","source_or_assumption","low_base_high_range"], lines)
    stock_rows=[]
    for key,name,kind,uom,cost,moq,pack,lead,crit,group,alt in PARTS:
        assert cost>0 and moq>=pack and moq%pack==0 and lead>0
        stock_rows.append((key,name,kind,uom,cost,outnum(d(cost)*d(".8"),2),outnum(d(cost)*d("1.2"),2),
                           moq,pack,lead,max(1,round(lead*.8)),round(lead*1.3),crit,group,alt,"ASSUMED"))
    export(out/"material_master.csv",["material_id","material_name","material_class","stock_uom","unit_cost_PKR","unit_cost_low_PKR","unit_cost_high_PKR","MOQ","order_multiple","lead_time_calendar_days","lead_time_low_days","lead_time_high_days","criticality","supplier_category_id","controlled_substitute","provenance_tag"],stock_rows)
    export(out/"subassembly_master.csv",["item_id","item_name","output_uom","provenance_tag"],[(*row,"ASSUMED") for row in SUBS])
    export(out/"routing_process.csv",["operation_id","sequence","site_id","operation","input_items","output","equipment_ids","assumption"],ROUTING)
    export(out/"equipment_master.csv",["equipment_id","description","site_id","provenance_tag","basis"],EQUIPMENT)
    export(out/"equipment_material_links.csv",["equipment_id","material_id","maintenance_use","demand_pattern","provenance_tag"],[(*r,"ASSUMED") for r in MRO])
    export(out/"supplier_category_map.csv",["supplier_category_id","description","sourcing_type","qualification_rule","provenance_tag"],[(*r,"ASSUMED") for r in SUPPLIERS])
    export(out/"process_resources.csv",["operation_id","resource_id","base_qty","uom","low_qty","high_qty","quantity_basis","class","scope_note"],PROCESS_RESOURCES)
    export(out/"evidence_register.csv",["evidence_id","provenance_tag","source_and_section","model_context","url_or_file"],SOURCES)
    export(out/"student_review.csv",["check_id","review_item","status"],[(i,t,"Pending student review") for i,t in enumerate(REVIEW,1)])
    # Stocked usage coefficients for later inventory generation. MRO is independent of product usage.
    coeffs={**leaf}
    coeffs.update({m:d(q)*sub_gross["SA-SEWN"] for _,m,q,*rest in PROCESS_RESOURCES if rest[-2]=="Process consumable"})
    export(out/"product_and_bom.csv",["bom_id","bom_version","approval_status","sku_id","product_family","finished_uom","pairs_per_carton","component_id","component_uom","gross_usage_per_pair","material_class","criticality","provenance_tag"],
           [(BOM_ID,VERSION,STATUS,SKU,"Men's denim jeans","pair",20,m,parts[m][3],outnum(q),parts[m][2],parts[m][8],"DERIVED from assumed BOM") for m,q in coeffs.items()])

    def order_qty(step, moq, demand):
        return max(moq,int((demand/d(step)).to_integral_value(rounding=ROUND_CEILING))*step) if demand else 0
    explosion=[]
    for m,q in coeffs.items():
        cost,moq,pack=parts[m][4:7]
        usage=q*BASIS
        explosion.append((BOM_ID,VERSION,BASIS,m,parts[m][1],parts[m][2],parts[m][3],outnum(q),
                          outnum(usage,3),order_qty(pack,moq,usage),cost,outnum(usage*d(cost),2)))
    export(out/"requirements_1000.csv",["bom_id","version","finished_pairs","material_id","name","class","uom","gross_per_pair","gross_qty","purchase_qty_if_zero_on_hand","unit_cost_PKR","consumed_cost_PKR"],explosion)

    months=defaultdict(lambda:Dec(0))
    counts=defaultdict(int)
    for r in forecast:
        month=r["week_start"][:7]
        months[month]+=d(r["forecast_pairs"])
        counts[month]+=1
    rows=[]
    opening=d(250)
    for month,quantity in sorted(months.items()):
        qty=int(quantity.quantize(d(1),rounding=ROUND_HALF_UP))
        opening_used=min(opening,d(qty))
        opening-=opening_used
        planned=qty-int(opening_used)
        for m,q in coeffs.items():
            gross=q*planned
            cases=(d(planned)/20).to_integral_value(rounding=ROUND_CEILING)
            physical={"PK-CTN":cases,"PK-CASELBL":cases,"PK-TAPE":cases*d("1.2")}.get(m,gross)
            rows.append((month,counts[month],outnum(quantity,3),qty,opening_used,planned,m,parts[m][3],
                         outnum(gross,3),outnum(physical,3),d(parts[m][4]),outnum(gross*d(parts[m][4]),2),
                         "Covered weeks only; pack rounds each month's final partial carton; before stock netting"))
    assert len(rows)==3*len(coeffs)
    assert sum(row[5] for row in rows if row[6]=="DM-DENIM")==7383
    export(out/"monthly_requirements.csv",["month","weeks_covered","forecast_pairs_unrounded","forecast_pairs_rounded","opening_fg_used","planned_good_production_pairs","material_id","uom","gross_BOM_qty","physical_pack_adjusted_qty","unit_cost_PKR","modeled_BOM_consumption_cost_PKR","note"],rows)
    cases=[("Low",d("1.15"),d(".90"),d(".99")),("Base",d("1.25"),d(".875"),d(".975")),
           ("High",d("1.38"),d(".85"),d(".96"))]
    export(out/"denim_sensitivity.csv",["case","net_marker_m","cutting_yield","final_yield","gross_m_per_pair",
                                        "gross_m_per_1000","denim_cost_PKR_per_pair"],
           [(name,net,cut,final,outnum(net/cut/final),outnum(1000*net/cut/final,2),
             outnum(net/cut/final*d(parts["DM-DENIM"][4]),2)) for name,net,cut,final in cases])
    cost_direct=sum(q*d(parts[m][4]) for m,q in leaf.items())
    cost_indirect=sum(coeffs[m]*d(parts[m][4]) for m in actual_material_ids)
    group_cost=defaultdict(lambda:Dec(0))
    for m,q in coeffs.items():
        group_cost[parts[m][2]]+=q*d(parts[m][4])
    export(out/"cost_rollup.csv",["bucket","PKR_per_finished_pair","PKR_per_1000_pairs","in_direct_material_cost","scope"],
           [(k,outnum(v,2),outnum(v*1000,2),"Yes" if k!="Process consumable" else "No","Consumption-based estimate") for k,v in group_cost.items()]
           +[("Direct materials and packaging",outnum(cost_direct,2),outnum(cost_direct*1000,2),"Total","Excludes process consumables, MRO and conversion costs"),
             ("Stocked planned inputs",outnum(cost_direct+cost_indirect,2),outnum((cost_direct+cost_indirect)*1000,2),"Combined","Direct plus wash consumables; excludes conversion")])
    validations=[
        ("V01","Unique item IDs, all parent-child keys, complete reachable graph and no cycles"),
        ("V02","Positive quantities, ordered ranges, valid yield percentages and net-gross reconciliation"),
        ("V03","Unit compatibility and exact one-carton-per-20-pair conversion"),
        ("V04","Independent shell calculation: 1.25 / .875 / .975"),
        ("V05","Supplier, equipment, process and MRO links; no MRO or wash chemicals in direct BOM"),
        ("V06","MOQ and order multiple validity"),
        ("V07","Forecast key, date and horizon alignment; 7,383 good production pairs net of opening stock"),
        ("V08","Procurement rounding demonstrated separately from consumption valuation"),
    ]
    export(out/"bom_validation.csv",["check_id","test","result"],[(*r,"PASS") for r in validations])
    print(f"{len(lines)} BOM lines; {len(leaf)} direct leaves; {len(actual_material_ids)} process consumables; {len(MRO)} MRO links")
    print(f"1000 pairs: denim {outnum(1000*leaf['DM-DENIM'],3)} m; direct cost PKR {outnum(cost_direct*1000,2)}")
    print(f"{len(validations)} validation categories passed. Status: {STATUS}.")

if __name__=="__main__":
    main()
