# KPI catalogue

Illustrative model built from public information and synthetic data. Not company internal data.

| KPI · audience | Formula and grain | Filters and counting risks |
| --- | --- | --- |
| Order releases · Distribution | Count shipment_id at order line grain | Month and zone. Source IDs are unique. Avoid adding planning rows. |
| On-time · Distribution | Count delivered on/before promised ÷ orders | Month and zone. All simulated releases have delivery dates. |
| OTIF · Distribution | Count on-time releases with zero damaged pairs ÷ orders | Month and zone. Full refers to undamaged receipt of the ordered quantity. Excludes upstream propagation. |
| Non-OTIF · Distribution | Orders minus OTIF numerator | Lane, month and zone. Late and damaged orders may overlap. |
| Freight/pair · Distribution | Sum allocated delivery freight PKR ÷ delivered pairs | Lane, month and zone. Delivery leg only. |
| Freight/tonne-km · Distribution | Sum delivery freight ÷ sum(pair quantity × gross tonne/pair × road km) | Weighted ratio at release grain. Avoid averaging individual ratios. |
| Slot utilisation · Distribution | Sum pair payload ÷ sum booked slots × 120 | Consolidated batch grain; count each slot once. |
| Peak booked lane capacity · Distribution | Max over selected months of delivered lane pairs ÷ monthly fleet pair ceiling | Lane-month grain. Lane caps repeat on order rows. |
| Plant/DC utilisation · COO | Throughput ÷ available pair capacity by node-month | Scenario, plan and month. Closed or unavailable capacity omitted in ratios. |
| DC storage utilisation · COO | (Buffer + throughput × dwell/days) ÷ storage capacity | DC-month. Show peak independently of peak throughput. |
| Coverage and shortage · COO/CEO | Delivered pairs ÷ demand and max(0, demand minus delivered) | Month, zone, plan, scenario. Use zone-plan grain. Strict optimisation filters noncompliant routes. |
| Cost to serve · CEO | Sum production, freight, handling, fixed and holding ÷ delivered pairs | Scenario and plan. Setup separate. Use total-cost grain to avoid repeated fixed charges. |
| Annual savings · CEO | (As-is landed cost minus improved landed cost) ÷ 2 | Same scenario and full coverage in both plans. |
| Year-one net savings · CEO | Annual savings minus incremental setup cash | Full-service cases only. Right-to-return fee or standby is unpriced. |
| Footprint/one-off exposure · CEO | Active DC IDs and sum incremental setup | Persistent DC decisions, count each facility once in horizon. |
