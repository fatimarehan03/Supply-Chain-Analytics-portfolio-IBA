# Source-to-pay relationships

Read each edge as one-to-many unless the generated snapshot has only one event on the child side. PK/FK field names and tests are documented in the data dictionary and validation log.

```mermaid
flowchart TD
  PR["PR header"] --> RL["PR line"]
  PR --> PA["PR approvals"]
  RL --> RFQ["RFQ event"]
  RFQ --> BID["Supplier bids"]
  BID --> BA["Bid evaluation"]
  BID --> AW["Sourcing award"]
  AW --> PO["PO header"]
  PO --> POL["PO line"]
  PO --> AP["PO approval"]
```

```mermaid
flowchart TD
  POL["PO line"] --> ASN["Shipment or ASN"]
  ASN --> GRN["Receipt header"]
  GRN --> GRL["Receipt line"]
  GRL --> QA["Quality inspection"]
  QA --> NCR["NCR case"]
  NCR --> C["Supplier communications"]
  GRL --> IL["Invoice line"]
  IH["Invoice header"] --> IL
  IL --> EX["Match exception"]
  IL --> CR["Credit or debit note"]
  IH --> AL["Payment allocation"]
  PY["Payment header"] --> AL
```

Supplier and contract dimensions connect sourcing, PO, invoice and payment records. The material master and BOM requirements connect PR and PO lines through the item ID, SKU ID and BOM version. The line fact is one snapshot row per PO line. This generated snapshot uses one invoice line per invoice header and one allocation per payment header, with multiple receipts and therefore invoices possible per PO line and multiple payments possible per invoice. The schemas preserve event keys for auditing.
