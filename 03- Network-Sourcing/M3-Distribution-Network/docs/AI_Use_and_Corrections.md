# AI use and correction log

Illustrative model built from public information and synthetic data. Not company internal data.

| Stage | Request or instruction applied | Check, correction and evidence |
| --- | --- | --- |
| Scope | “Do this milestone 3 for the sku men's 100% cotton indigo jean.” | Checked the Milestone 3 brief, both BOM variants, earlier files and the SKU name. First draft used a separately approved BOM under another SKU ID through a crosswalk. Corrected in December 2026 to the approved BOM v1.0 and SKU shared with Milestones 2 and 4, as the brief requires; the optimisation results did not change because fabric usage only scales a non-binding fabric cap. |
| Evidence | Build a defensible product-specific network from public context. | Matched Nishat Denim to Bhikki and authoritative report/PSX context. Assigned speculative pins and stand-alone synthetic cost fields. |
| Files and model | Generate fixed-seed data, route restrictions, baseline, LP, location model and scenario review. | Ran Python model, checked 16,440 lines, unique keys, order dates, lane limits, stock and closures. |
| Closure | Measure locked-footprint exposure when the chosen DC is unavailable. | An empty decision vector initially made the solver error. Added explicit strict infeasibility for zero surviving sites and 0% locked-footprint fill. |
| Sensitivity | Test tighter service windows and explicitly report infeasibility. | A two-day tighter promise made the recovery solve incompatible with the plant shipping floor. Added a clearly flagged floor waiver only when recovery under the original floor is infeasible. |
| Cost audit | Recompute January cost independently. | First recalculation missed the source policy's PKR 92.47 yearly per-pair storage allowance on buffer stock. Restored the allowance and reran reconciliation. |
| Reporting | Test the proposed footprint against fixed-cost, demand, fuel and service changes. | Stressed prospective DC fixed charges relative to the existing hub. Showed footprint reversal and suppressed savings where both plans do not fulfil demand. |
| Dashboard and packaging | Produce portable management views, workbook and submission ZIP. | Checked dashboard exports, workbook cost formulas, ZIP integrity and the repository URL as supplied by the student. Existing earlier files are retained as source inputs. |

AI authored the model and reporting drafts, and the execution environment ran the validation. The course participant should independently review the solution, run the Python and be prepared to explain both feasible and infeasible cases.
