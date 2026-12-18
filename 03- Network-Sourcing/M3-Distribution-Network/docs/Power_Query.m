// Create a blank query named ShipmentFact, then paste this into Advanced Editor.
// Replace the root with the unzipped m3 folder path. Keep Key columns as text.
let
    Root = "C:\Path\to\m3",
    ReadCsv = (rel as text) as table =>
        Table.PromoteHeaders(Csv.Document(File.Contents(Root & "\" & rel),
            [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]), [PromoteAllScalars=true]),
    Shipments = Table.TransformColumnTypes(ReadCsv("data\shipments.csv"),
        {{"dispatch", type date},{"promised", type date},{"delivered", type date},
         {"quantity_pairs", Int64.Type},{"gross_tonne", type number},{"freight_pkr", Currency.Type},
         {"damage_pairs", Int64.Type},{"on_time", Int64.Type},{"otif", Int64.Type}}, "en-US"),
    Lanes = Table.TransformColumnTypes(ReadCsv("data\lanes_and_distances.csv"),
        {{"road_km", Int64.Type},{"lead_days", Int64.Type},{"monthly_fleet_pairs", Int64.Type}}, "en-US"),
    Demand = Table.TransformColumnTypes(ReadCsv("data\demand_monthly.csv"),{{"seasonality",type number}}, "en-US"),
    Rates = Table.TransformColumnTypes(ReadCsv("data\freight_rates.csv"),{{"pkr_pair",type number}}, "en-US"),
    Dcs = Table.TransformColumnTypes(ReadCsv("data\dc_costs.csv"),
        {{"throughput_pairs", Int64.Type},{"fixed_month_pkr", Currency.Type}}, "en-US"),
    Match = (a as table, ak as list, b as table, bk as list, label as text, fields as list) as table =>
        let
            Joined = Table.NestedJoin(a,ak,b,bk,label,JoinKind.LeftOuter),
            Counts = Table.AddColumn(Joined,"__matches",each Table.RowCount(Record.Field(_,label)),Int64.Type),
            Checked = if Table.IsEmpty(Table.SelectRows(Counts, each [__matches] <> 1)) then Counts
                      else error "Missing or duplicate key on " & label,
            Expanded = Table.ExpandTableColumn(Table.RemoveColumns(Checked,{"__matches"}),label,fields)
        in Expanded,
    WithLane = Match(Shipments,{"lane"},Lanes,{"lane"},"Lane",{"origin","destination","road_km","lead_days","monthly_fleet_pairs"}),
    WithDemand = Match(WithLane,{"month","sku","zone"},Demand,{"month","sku","zone"},"Demand attributes",{"seasonality","event_flag"}),
    WithRates = Match(WithDemand,{"lane"},Rates,{"lane"},"Freight reference",{"pkr_pair"}),
    WithDc = Match(WithRates,{"origin"},Dcs,{"dc"},"DC reference",{"throughput_pairs"}),
    Fact = Table.AddColumn(WithDc,"tonne_km",each [gross_tonne]*[road_km],type number),
    Reconciled = if Table.RowCount(Fact)=Table.RowCount(Shipments)
        and List.Sum(Fact[quantity_pairs])=List.Sum(Shipments[quantity_pairs])
        then Fact else error "Shipment row or volume changed"
in
    Reconciled

// Create a separate blank query named PlanFlow and paste the block below
// (starting with let). It is at path grain and carries supply/DC/lane attributes.
// Never append this to shipment history or sum its repeating reference columns.
/*
let
    Root = "C:\Path\to\m3",
    ReadCsv = (rel as text) as table =>
        Table.PromoteHeaders(Csv.Document(File.Contents(Root & "\" & rel),
            [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]), [PromoteAllScalars=true]),
    Flows = Table.TransformColumnTypes(ReadCsv("outputs\plan_flows.csv"),
        {{"pairs",type number},{"transit_days",Int64.Type},{"production_pkr",type number},
         {"freight_pkr",type number}}, "en-US"),
    Supply = ReadCsv("data\supply.csv"),
    Dc = ReadCsv("data\dc_costs.csv"),
    Lanes = ReadCsv("data\lanes_and_distances.csv"),
    SafeJoin = (a as table, ak as list, b as table, bk as list, label as text, fields as list, allowEmpty as logical) =>
        let
            J = Table.NestedJoin(a,ak,b,bk,label,JoinKind.LeftOuter),
            Checked = if Table.IsEmpty(Table.SelectRows(J, each
                let n = Table.RowCount(Record.Field(_,label))
                in n > 1 or (n=0 and (not allowEmpty or [dc]<>"Direct"))))
                then J else error "Unexpected key cardinality in " & label
        in Table.ExpandTableColumn(Checked,label,fields),
    P = SafeJoin(Flows,{"plant"},Supply,{"plant"},"Supply",{"dispatch_capacity_pairs","gross_denim_m_pair"},false),
    D = SafeJoin(P,{"dc"},Dc,{"dc"},"DC",{"fixed_month_pkr","storage_pairs"},true),
    L = SafeJoin(D,{"delivery_lane"},Lanes,{"lane"},"Delivery",{"mode","lead_days"},false),
    Reconciled = if Table.RowCount(L)=Table.RowCount(Flows)
         and Number.Abs(List.Sum(L[pairs])-List.Sum(Flows[pairs]))<0.000001 then L else error "Plan grain changed"
in
    Reconciled
*/
