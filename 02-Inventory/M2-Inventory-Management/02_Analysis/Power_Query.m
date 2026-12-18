// Paste into a blank query named InventoryModel.
// Change Root to the absolute path of the unzipped Milestone 2 directory.
let
    Root = "C:\MGT353_M2_Fatima_Rehan_29142",
    ReadCsv = (directory as text, filename as text) as table =>
        Table.PromoteHeaders(
            Csv.Document(File.Contents(Root & "\" & directory & "\" & filename),
              [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
            [PromoteAllScalars=true]
        ),
    Types = (t as table, pairs as list) as table => Table.TransformColumnTypes(t,pairs,"en-US"),
    Key = {"date","sku","location"},
    EnsureUnique = (t as table, columns as list, name as text) as table =>
        if Table.RowCount(t) = Table.RowCount(Table.Distinct(t,columns)) then t
        else error Error.Record("Duplicate keys", name, columns),
    DemandRaw = ReadCsv("01_Data","demand_daily.csv"),
    Demand = EnsureUnique(
        Types(DemandRaw,{
            {"date",type date},{"sku",type text},{"location",type text},{"uom",type text},
            {"gross_demand",type number},{"fulfilled_demand",type number},{"lost_sales",type number},
            {"unfilled_internal_requirement",type number},{"returns",Int64.Type},{"promotion",Int64.Type},
            {"stockout_flag",Int64.Type},{"bom_version",type text}}),Key,"Demand"),
    Inventory = EnsureUnique(
        Types(ReadCsv("01_Data","inventory_daily.csv"),{
            {"date",type date},{"sku",type text},{"location",type text},{"opening_stock",type number},
            {"receipts",type number},{"issues",type number},{"adjustments",type number},
            {"closing_stock",type number},{"inventory_position",type number},{"on_order",type number},
            {"backorders",type number},{"allocated_stock",type number},{"aged_gt90",type number},
            {"inventory_value_PKR",Currency.Type},{"holding_cost_PKR",type number},{"ordering_cost_PKR",Currency.Type}}),Key,"Inventory"),
    Item = EnsureUnique(Types(ReadCsv("01_Data","item_master.csv"),{{"material_capacity",type number},{"bom_version",type text}}),{"sku"},"Item"),
    Location = EnsureUnique(ReadCsv("01_Data","sites_and_locations.csv"),{"location"},"Location"),
    Costs = EnsureUnique(
        Types(ReadCsv("01_Data","costs_and_policy.csv"),{{"unit_value_PKR",Currency.Type},{"order_cost_PKR",Currency.Type},
            {"annual_holding_rate",type number},{"annual_storage_PKR_per_unit",Currency.Type},
            {"unit_shortage_cost_PKR",Currency.Type},{"MOQ",type number},{"current_ROP",type number},{"lot_size",type number}
        }),{"sku","location"},"Costs"),
    DateColumns = {"first_receipt_date","actual_receipt_date","actual_lead_days"},
    PurchaseBlankToNull = Table.ReplaceValue(ReadCsv("01_Data","replenishment_orders.csv"),"",null,Replacer.ReplaceValue,DateColumns),
    Purchase = EnsureUnique(Types(PurchaseBlankToNull,{
        {"order_date",type date},{"approval_date",type date},{"expected_date",type date},
        {"first_receipt_date",type date},{"actual_receipt_date",type date},{"actual_lead_days",Int64.Type},
        {"ordered_qty",type number},{"received_qty",type number},{"open_qty",type number},{"partial_delivery",Int64.Type}
        }),{"po_id"},"Purchase"),
    Receipts = EnsureUnique(Types(ReadCsv("01_Data","replenishment_receipts.csv"),{
        {"date",type date},{"receipt_sequence",Int64.Type},{"received_qty",type number}}),{"po_id","receipt_sequence"},"Receipts"),
    ReceiptAgg = Table.Group(Receipts,{"po_id"},{{"posted_receipts",each List.Sum([received_qty]),type number}}),
    OrderJoined = Table.ExpandTableColumn(
        Table.NestedJoin(Purchase,{"po_id"},ReceiptAgg,{"po_id"},"ReceiptSum",JoinKind.LeftOuter),
        "ReceiptSum",{"posted_receipts"},{"posted_receipts"}),
    OrderFact = Table.ReplaceValue(OrderJoined,null,0,Replacer.ReplaceValue,{"posted_receipts"}),
    Exceptions = Types(ReadCsv("01_Data","exceptions.csv"),{{"date",type date},{"quantity",type number}}),
    Bom = Types(ReadCsv("00_BOM","product_and_bom.csv"),{{"pairs_per_carton",Int64.Type},{"gross_usage_per_pair",type number}}),
    SupplierNulls = Table.ReplaceValue(ReadCsv("01_Data","suppliers_and_lead_times.csv"),"",null,Replacer.ReplaceValue,
        {"historical_actual_lead_days","actual_lead_sd_days","on_time_completion_rate"}),
    Suppliers = Types(SupplierNulls,{{"promised_lead_days",Int64.Type},{"historical_actual_lead_days",type number},
        {"actual_lead_sd_days",type number},{"on_time_completion_rate",type number}}),
    StockFields = {"opening_stock","receipts","issues","adjustments","closing_stock","inventory_position","on_order","backorders",
                   "aged_gt90","inventory_value_PKR","holding_cost_PKR","ordering_cost_PKR"},
    Joined = Table.NestedJoin(Demand,Key,Inventory,Key,"Stock",JoinKind.LeftOuter),
    Checked = if Table.RowCount(Table.SelectRows(Joined,each Table.RowCount([Stock])<>1)) <> 0 then error "Unmatched or duplicated stock day" else Joined,
    DailyFact = Table.ExpandTableColumn(Checked,"Stock",StockFields,StockFields)
in
    [DailyFact=DailyFact, Demand=Demand, Inventory=Inventory, Item=Item, Location=Location,
     Costs=Costs, OrderFact=OrderFact, Receipts=Receipts, Exceptions=Exceptions, BOM=Bom, Suppliers=Suppliers]
