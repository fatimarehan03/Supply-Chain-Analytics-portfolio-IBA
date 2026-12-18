# Inventory model relationships

Fatima Rehan · ERP 29142 · MGT-353

```mermaid
erDiagram
    ITEM ||--o{ DEMAND_DAILY : has
    ITEM ||--o{ INVENTORY_DAILY : has
    LOCATION ||--o{ DEMAND_DAILY : records
    LOCATION ||--o{ INVENTORY_DAILY : stores
    DEMAND_DAILY ||--|| INVENTORY_DAILY : matches_date_sku_location
    ITEM ||--o{ PURCHASE_ORDER : sourced
    PURCHASE_ORDER ||--o{ RECEIPT : receives
    BOM_HEADER ||--o{ BOM_LINK : defines
    ITEM ||--o{ BOM_LINK : component
    EQUIPMENT ||--o{ EQUIPMENT_MATERIAL_LINK : requires
    ITEM ||--o{ EQUIPMENT_MATERIAL_LINK : maintains
```

Daily demand and inventory use the same composite key `date, sku, location`. The raw receipt bridge uses `po_id, receipt_sequence`. Aggregate receipts by order or daily item/location before joining. Every product-dependent row uses BOM version 1.0 as a provenance key. Raw MRO demand links to equipment and is generated independently of finished pair output.
