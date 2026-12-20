# ERP RAG assistant - evaluation results

Answerer: `extractive`. Documents: 94. Questions: 53. Top-k fed to answerer: 3.
Data: FAKE seeded demo DB. Ground truth computed from the DB by code.

| config | recall@1 | recall@3 | recall@5 | mrr | exact | faithfulness |
|---|---|---|---|---|---|---|
| baseline | 0.641 | 0.924 | 0.962 | 0.781 | 0.660 | 1.000 |
| improved | 0.943 | 1.000 | 1.000 | 0.972 | 0.924 | 1.000 |

## By category

### baseline

| category | n | recall@1 | recall@3 | recall@5 | mrr | exact | faithfulness |
|---|---|---|---|---|---|---|---|
| credit | 4 | 0.250 | 1.000 | 1.000 | 0.625 | 1.000 | 1.000 |
| credit_entity | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| payroll_entity | 2 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| payroll_line | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| payroll_total | 2 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| shift_fuel_amount | 4 | 0.250 | 1.000 | 1.000 | 0.542 | 0.250 | 1.000 |
| shift_fuel_litres | 4 | 0.750 | 1.000 | 1.000 | 0.875 | 0.750 | 1.000 |
| shift_recon | 4 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| shift_tender | 4 | 0.500 | 1.000 | 1.000 | 0.708 | 0.000 | 1.000 |
| shift_top_fuel | 3 | 0.000 | 0.667 | 1.000 | 0.400 | 0.000 | 1.000 |
| shift_total_amount | 4 | 0.500 | 0.750 | 0.750 | 0.637 | 0.500 | 1.000 |
| shift_total_litres | 7 | 0.429 | 0.714 | 0.857 | 0.617 | 0.429 | 1.000 |
| shift_txns | 2 | 0.500 | 1.000 | 1.000 | 0.667 | 0.500 | 1.000 |
| tank | 6 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| tank_entity | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |

### improved

| category | n | recall@1 | recall@3 | recall@5 | mrr | exact | faithfulness |
|---|---|---|---|---|---|---|---|
| credit | 4 | 0.250 | 1.000 | 1.000 | 0.625 | 1.000 | 1.000 |
| credit_entity | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| payroll_entity | 2 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| payroll_line | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| payroll_total | 2 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| shift_fuel_amount | 4 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| shift_fuel_litres | 4 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| shift_recon | 4 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| shift_tender | 4 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 |
| shift_top_fuel | 3 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| shift_total_amount | 4 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| shift_total_litres | 7 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| shift_txns | 2 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| tank | 6 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| tank_entity | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |

