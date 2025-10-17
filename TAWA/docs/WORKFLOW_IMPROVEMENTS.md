# TAWA Workflow Improvements

## Overview
This document explains the improvements made to the TAWA (Transfer Order Warehouse Automation) system to address data alignment issues, Operation column filling, and Dif column calculation.

## Problems Addressed

### 1. Picked Quantities Misalignment ✅
**Issue**: Picked quantities in the report didn't line up with the ticket - many were capturing the weight of the item above it.

**Root Cause**: Data was being read from CSV but results were only written to `run_log.csv`, not back to the original input CSV. This caused misalignment when viewing the report.

**Solution**: 
- Created `postprocess_csv.py` to write Operation results back to the input CSV
- Added data validation to ensure TO and TO item numbers are properly matched
- Integrated post-processing into `main.py` workflow

---

### 2. TO Item Column Filling Logic ✅
**Question**: How is the "TO item" column in `OCR_for_Picking_New.csv` filled? Is it from SAP LT12?

**Answer**: 
- **YES**, the TO item column is filled by querying SAP **LT12** (not LT21)
- The logic is implemented in `preprocess_csv.py`
- Process:
  1. Connect to SAP GUI
  2. For each unique TO number, navigate to LT12
  3. Read the table dynamically (rows increment by 3: 0, 3, 6, 9...)
  4. Enter each row to get the TO item number (TAPOS field)
  5. Match Article numbers with CSV rows
  6. Fill the "TO item" column for matching rows

**Code Location**: `src/orchestrator_legacy/preprocess_csv.py::fill_to_items_from_sap()`

---

### 3. Transfer Order Number and Transfer Order Item Columns ⏳
**Question**: Are "Transfer Order Number" and "Transfer order item" columns filled from newly created TOs in SAP?

**Current Status**: 
- These columns are currently **empty** in the CSV
- No existing logic to fill them from newly created TOs

**Future Implementation Needed**:
- Would require integration with LT21 (Create TO) or LT01 (Create TO from Delivery)
- After TO creation, the new TO number and item should be written back
- This is **TODO #5** in the task list

---

### 4. Operation Column Logic ✅
**Requirement**: Operation column should show the result of LT11 confirmation with three possible values:
- **POST**: Picked = Ordered (exact match)
- **DIFFERENCE**: Picked < Ordered (short pick with difference indicator)
- **TO RECREATE**: Picked > Ordered (over pick, confirmed with 0 and marked for recreation)

**Special Rule**: When summarizing by OB and Item, if ANY row is marked "TO RECREATE", the entire summarized row is marked "TO RECREATE".

**Implementation**:
```python
# Decision Logic (in decision_model.py)
if picked == 0:
    action = "CONFIRM_TORECREATE"  # Return to stock
elif picked == ordered:
    action = "CONFIRM_POST"  # Normal confirmation
elif picked > ordered:
    action = "CONFIRM_POSTWITHDIF"  # Confirm with difference
else:  # picked < ordered
    action = "CONFIRM_TORECREATE"  # Zero confirmation, recreate TO
```

**LT11 SAP Calls**:
1. **CONFIRM_POST**: No difference indicator, Actual Qty = Ordered
2. **CONFIRM_POSTWITHDIF**: Difference indicator = 2, Actual Qty = Picked
3. **CONFIRM_TORECREATE**: Difference indicator = 2, Actual Qty = 0

**Post-Processing**:
- Results from `run_log.csv` are written back to the input CSV
- Operation column is populated based on the action and to_recreate flag
- Summary file applies the TO RECREATE aggregation rule

---

### 5. Dif Column Calculation ✅
**Requirement**: 
- Calculate difference between Ordered and Picked quantities
- Handle SAP inventory availability: If picked quantity > available stock, show the difference

**Formula**: 
```
Basic: Dif = Ordered - Picked
With SAP Check: If Picked > Available Stock in SAP, Dif = Picked - Available Stock
```

**Interpretation**:
- **Dif > 0**: Short pick (ordered more than picked)
- **Dif = 0**: Exact pick (ordered = picked)
- **Dif < 0**: Over pick (picked more than ordered)

**Implementation**:
- Basic calculation in `preprocess_csv.py::calculate_dif_column()`
- Advanced SAP availability check in `sap_inventory_check.py`
- SAP check queries LT11 to get available stock quantity
- If picked > available, updates Dif to show excess requested

---

## Workflow Integration

### Complete Processing Flow

```
┌─────────────────────────────────────────────────┐
│ 1. PRE-PROCESSING PHASE                         │
│    - Fill TO item numbers from SAP LT12         │
│    - Calculate Dif column (Ordered - Picked)    │
│    Input: OCR_for_Picking_New.csv               │
│    Output: Updated CSV with TO item and Dif     │
└─────────────────────────────────────────────────┘
                      ↓
┌─────────────────────────────────────────────────┐
│ 2. MAIN PROCESSING PHASE (Loop1)                │
│    - Read processed CSV                         │
│    - Apply decision model                       │
│    - Execute LT11 confirmations                 │
│    - Log results to run_log.csv                 │
└─────────────────────────────────────────────────┘
                      ↓
┌─────────────────────────────────────────────────┐
│ 3. POST-PROCESSING PHASE                        │
│    - Read run_log.csv                           │
│    - Write Operation values back to CSV         │
│    - Create summary (optional)                  │
│    Output: Updated CSV with Operation column    │
└─────────────────────────────────────────────────┘
```

---

## Configuration

Add these settings to `config/config.yml`:

```yaml
# 数据处理选项
run_preprocessing: true   # Run pre-processing (fill TO item, calc Dif)
run_postprocessing: true  # Run post-processing (write Operation to CSV)
create_summary: true      # Create summary file grouped by OB and Item
```

---

## Usage

### Running the Complete Workflow

```bash
# From the project root
cd D:\File\AI\TAWA
python -m src.orchestrator_legacy.main
```

### Running Individual Steps

**Pre-processing only**:
```python
from src.orchestrator_legacy.preprocess_csv import preprocess_csv

preprocess_csv(
    csv_path="data/inbox/OCR_for_Picking_New.csv",
    lgnum="SC1",
    fill_to_items=True,
    calc_dif=True
)
```

**Post-processing only**:
```python
from src.orchestrator_legacy.postprocess_csv import postprocess_csv

postprocess_csv(
    csv_path="data/inbox/OCR_for_Picking_New.csv",
    runlog_path="logs/ecq_run_log.csv",
    summarize=True
)
```

**SAP Inventory Check**:
```python
from src.orchestrator_legacy.sap_inventory_check import check_and_update_dif_with_availability

check_and_update_dif_with_availability(
    csv_path="data/inbox/OCR_for_Picking_New.csv",
    lgnum="SC1",
    check_sap=True  # Set to False for quick calculation without SAP queries
)
```

---

## File Structure

```
D:\File\AI\TAWA\
├── src/
│   └── orchestrator_legacy/
│       ├── main.py                    # Main orchestrator (updated)
│       ├── preprocess_csv.py          # NEW: Pre-processing module
│       ├── postprocess_csv.py         # NEW: Post-processing module
│       └── sap_inventory_check.py     # NEW: SAP inventory check
├── config/
│   └── config.yml                     # Updated with new flags
├── data/
│   └── inbox/
│       ├── OCR_for_Picking_New.csv    # Input/output CSV
│       └── OCR_for_Picking_New_summary.csv  # Summary output
└── logs/
    └── ecq_run_log.csv                # Processing log
```

---

## CSV Column Mapping

| CSV Column | Purpose | Filled By |
|------------|---------|-----------|
| Page Number | Page reference | Manual/OCR |
| TO | Transfer Order number | Manual/OCR |
| TO item | TO item number | **Pre-processing (LT12)** |
| OB | Outbound Delivery number | Manual/OCR |
| Ship To | Ship-to location | Manual/OCR |
| Item | OB item number | Manual/OCR |
| Article | Material number | Manual/OCR |
| UOM | Unit of measure | Manual/OCR |
| Ordered | Order quantity | Manual/OCR |
| Picked | Picked quantity | Manual/OCR |
| **Operation** | Confirmation result | **Post-processing (from run_log)** |
| **Dif** | Quantity difference | **Pre-processing (calculated)** |
| Transfer Order Number | New TO number (future) | Not implemented |
| Transfer order item | New TO item (future) | Not implemented |

---

## Decision Model Reference

| Condition | Action | Operation | SAP LT11 | Difference Indicator |
|-----------|--------|-----------|----------|---------------------|
| Picked = 0 | CONFIRM_TORECREATE | TO RECREATE | Qty = 0 | Yes (2) |
| Picked = Ordered | CONFIRM_POST | POST | Qty = Ordered | No |
| Picked > Ordered | CONFIRM_POSTWITHDIF | DIFFERENCE | Qty = Picked | Yes (2) |
| Picked < Ordered | CONFIRM_TORECREATE | TO RECREATE | Qty = 0 | Yes (2) |

---

## Troubleshooting

### Issue: TO item column not filled
**Solution**: 
1. Ensure SAP GUI is running
2. Check SAP connection in pre-processing phase
3. Verify TO numbers exist in SAP LT12

### Issue: Operation column empty after processing
**Solution**:
1. Check `run_log.csv` was created
2. Verify `run_postprocessing: true` in config
3. Ensure TO and TO item match between CSV and run_log

### Issue: Dif column shows unexpected values
**Solution**:
1. Verify Ordered and Picked columns are numeric
2. Check for empty or invalid data
3. Run with `check_sap=True` for accurate inventory checks

---

## Future Enhancements

1. ✅ Pre-processing: Fill TO item from LT12
2. ✅ Pre-processing: Calculate Dif column
3. ✅ Post-processing: Write Operation to CSV
4. ✅ Post-processing: Create summary with TO RECREATE rule
5. ⏳ Integration: Fill Transfer Order Number/item from newly created TOs
6. ⏳ Advanced: Real-time SAP inventory availability checks during processing
7. ⏳ Validation: Pre-flight checks before LT11 execution

---

## Support

For questions or issues, please refer to:
- Main documentation: `README.md`
- Code documentation: Inline comments in Python files
- SAP integration: `src/services/lt11.py`
- Decision logic: `src/rules/decision_model.py`

---

**Last Updated**: 2025-10-15
**Version**: 2.0

