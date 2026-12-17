# Weekly ERP exception summary

* **100 errors** logged; **90 resolved**, **10 still open**.
* Median time to resolve: **1.0 hours**.
* Top root cause: **Inventory balance** (27 errors, 27% of volume).
* The top 3 causes make up **59%** of all errors: Inventory balance, Lot / traceability, Locator setup.
* Unclassified errors needing a new rule: **2**.

## Errors by area

| Area | Errors |
|---|---:|
| Shipping | 37 |
| Receiving | 22 |
| Warehouse | 12 |
| Master data | 10 |
| Systems | 7 |
| Quality | 7 |
| Accounting | 3 |
| Unknown | 2 |

## Slowest to resolve (median hours open)

| Root cause | Median hours |
|---|---:|
| Labeling / scanning | 6.0 |
| Period close | 3.0 |
| Locator setup | 2.0 |
| Inventory balance | 2.0 |
| Item setup | 1.5 |

## Open high-priority items

| Created | Transaction | Item | Root cause | Standard fix |
|---|---|---|---|---|
| Mon 15:09 | PO Receipt | MAT-10008 | Lot / traceability | Create or correct the lot on the receipt, then re-process the transaction |
| Mon 15:37 | PO Receipt | MAT-10029 | Quality hold | Confirm the QC disposition; release the hold or move the material to the MRB locator |
| Mon 15:40 | Sales Order Pick | MAT-10019 | Inventory balance | Check for unposted receipts or a pending move order; cycle count the locator before forcing |
| Tue 12:41 | Sales Order Pick | MAT-10069 | Inventory balance | Check for unposted receipts or a pending move order; cycle count the locator before forcing |
| Wed 07:38 | PO Receipt | MAT-10111 | Lot / traceability | Create or correct the lot on the receipt, then re-process the transaction |
| Wed 08:39 | Ship Confirm | MAT-10005 | Shipping workflow | Finish pick release and staging for every line, then re-run ship confirm |
| Wed 09:22 | Sales Order Pick | MAT-10049 | Inventory balance | Check for unposted receipts or a pending move order; cycle count the locator before forcing |
