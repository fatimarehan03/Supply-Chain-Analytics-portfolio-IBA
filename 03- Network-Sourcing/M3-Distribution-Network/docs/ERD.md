# Network and data relationships

Illustrative model built from public information and synthetic data. Not company internal data.

```mermaid
erDiagram
    NODES ||--o{ LANES : endpoints
    LANES ||--|| RATES : prices
    LANES ||--o{ BATCHES : carries
    BATCHES ||--o{ SHIPMENTS : consolidates
    DEMAND_MONTHLY ||--o{ SHIPMENTS : attributes
    NODES ||--o| SUPPLY : production
    NODES ||--o| DC_COSTS : activation
    DC_COSTS ||--|| INVENTORY_PARAMS : policy
    LANES ||--o{ PLAN_FLOWS : planning
    DEMAND_MONTHLY ||--o{ PLAN_FLOWS : target
```

`NODES.node` is used for origin, destination, plant, DC and zone. `LANES.lane` is directed. Every shipment has one order ID, one batch, one lane and one demand composite key (month, SKU, zone). Route paths use a separate planning fact at scenario × plan × month × plant × DC/direct × zone. Monthly costs and demand commitments are separate fact tables. Join demand attributes onto shipment rows and keep volumes in the demand schedule. Count original orders or rows once. Aggregate flows to demand grain before comparing supply coverage. Use the batch fact for reserved payload and the node-month fact for fleet, plant and depot caps. Raw supply/DC reference fields repeated by a join cannot be summed as capacity.
