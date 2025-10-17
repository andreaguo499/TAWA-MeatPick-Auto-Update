# TAWA System Troubleshooting Solutions

## Problem Summary and Solutions

### 0. ✅ TORECREATE LT11 Confirmation Fix (October 17, 2025)
**Problem Description**: When picked quantity exceeds ordered quantity (TORECREATE case), articles were not being confirmed with the actual picked quantity during the first LT11 run in Loop1.

**Example**:
- Article 1330354 in TO 2611990-3
- Ordered: 0.5 LB, Picked: 10 LB
- Previous behavior: Skipped LT11 or confirmed with 0 quantity
- Expected behavior: Confirm with 10 LB (actual picked quantity)

**Root Cause**: 
- The system was calling `confirm_zero()` or skipping LT11 entirely for TORECREATE cases
- This resulted in losing the actual picked quantity information in Loop1
- Only Loop2/Loop3 would handle the quantity adjustments

**Solution**:
- **All TORECREATE items now confirm with actual picked quantity** (not 0)
- Uses `confirm_with_diff()` for both POSTWITHDIF and TORECREATE cases
- Properly records picked quantities in SAP during Loop1
- Loop2/Loop3 still handle OB adjustments and new TO creation

**Changed Files**:
- `src/rules/decision_model.py` - Updated `actual_qty` for TORECREATE
- `src/orchestrators/loop1_confirm.py` - Now calls `confirm_with_diff` instead of `confirm_zero`
- `main.py` - Now calls `_lt11_post_with_diff` instead of `_mark_to_recreate`
- `src/services/lt11.py` - Updated documentation

**Complete Workflow for TORECREATE**:
1. Loop1: Confirm original TO with actual picked quantity (e.g., 10 LB)
2. Loop2: Adjust OB to match picked quantity
3. Loop3: Create new TO and confirm with adjusted quantities

**See**: `docs/TORECREATE_FIX_SUMMARY.md` for detailed technical documentation

---

### 1. ✅ Picked Quantity Alignment Issue
**Problem Description**: Picked quantities in reports don't match the tickets, with many data points capturing weights from the previous row.

**Root Cause**: 
- After reading data from CSV, the program only writes results to `run_log.csv`
- Operation and Dif column results are not written back to the original CSV file
- This causes data misalignment when viewing reports

**Solution**:
- Created `postprocess_csv.py` module to write processing results back to original CSV
- Added data validation to ensure TO and TO item are correctly matched
- Integrated into the complete workflow in `main.py`

**Usage**:
```bash
# Set in config.yml
run_postprocessing: true  # Enable postprocessing
```

---

### 2. ✅ TO Item Column Fill Logic
**Your Question**: What logic is used to fill the TO item column? Is it copied from SAP's LT12?

**Answer**: 
- **Yes**, the TO item column is filled by querying SAP **LT12** (not LT21)
- Logic is implemented in the `preprocess_csv.py` module

**Detailed Process**:
1. Connect to SAP GUI
2. For each unique TO number, enter LT12 transaction code
3. Dynamically read table (row indices increment: 0, 3, 6, 9...)
4. Enter each row to read TO item number (TAPOS field)
5. Match CSV rows based on Article (material number)
6. Fill the "TO item" column of matched rows

**Code Location**: `src/orchestrator_legacy/preprocess_csv.py::fill_to_items_from_sap()`

**Usage Example**:
```python
from src.orchestrator_legacy.preprocess_csv import fill_to_items_from_sap

# Fill TO item from SAP LT12
fill_to_items_from_sap(
    csv_path="data/inbox/OCR_for_Picking_New.csv",
    lgnum="SC1"
)
```

---

### 3. ⏳ Transfer Order Number and Transfer order item Columns
**Your Question**: Are these two columns copied based on newly created data in SAP?

**Current Status**: 
- These two columns are currently **empty** in CSV
- No ready-made logic exists to fill them from newly created TOs

**Future Implementation Suggestions**:
- Need to integrate LT21 (create TO) or LT01 (create TO from delivery)
- After TO creation, write the new TO number and item back to CSV
- This is a feature to be implemented (TODO #5)

**Suggested Implementation Location**: 
- In Phase 2 or Loop2 processing
- When TO needs to be recreated (Operation = "TO RECREATE")
- Call LT21 to create new TO, get new TO number and item
- Write back to "Transfer Order Number" and "Transfer order item" columns

---

### 4. ✅ Operation Column Logic
**Your Requirement**: Operation column should prompt the second step to use LT11 to confirm each TO line, writing operation flags in three cases.

**Three Cases**:
1. **POST**: Picked = Ordered (exact match, normal posting)
2. **DIFFERENCE**: Picked < Ordered (short pick, with difference, normal confirmation)
3. **TO RECREATE**: Picked > Ordered (over pick, confirm with 0 and mark for TO rebuild)

**Special Rule**: 
Within the same OB and Item, if any row is marked as TO RECREATE, the aggregated row is marked as TO RECREATE, then redundant rows are deleted.

**Implementation Details**:

```python
# Decision logic (in decision_model.py)
if picked == 0:
    action = "CONFIRM_TORECREATE"  # Return to inventory
    operation = "TO RECREATE"
elif picked == ordered:
    action = "CONFIRM_POST"  # Normal confirmation
    operation = "POST"
elif picked > ordered:
    action = "CONFIRM_POSTWITHDIF"  # Confirmation with difference
    operation = "DIFFERENCE"
else:  # picked < ordered
    action = "CONFIRM_TORECREATE"  # Zero confirmation, rebuild TO
    operation = "TO RECREATE"
```

**SAP LT11 Calls**:
| Case | SAP Operation | Actual Quantity | Difference Indicator |
|-----|---------|---------|---------|
| Picked = 0 | CONFIRM_TORECREATE | 0 | Yes (2) |
| Picked = Ordered | CONFIRM_POST | Ordered | No |
| Picked > Ordered | CONFIRM_POSTWITHDIF | Picked | Yes (2) |
| Picked < Ordered | CONFIRM_TORECREATE | 0 | Yes (2) |

**Postprocessing**:
- Read processing results from `run_log.csv`
- Write back to Operation column of input CSV
- Generate summary file, apply TO RECREATE aggregation rules

---

### 5. ✅ Dif Column Calculation Logic
**Your Requirement**: 
- Dif column should show quantity difference (Ordered - Picked)
- In SAP, if input picked quantity is greater than available inventory, pick with available inventory
- Write the difference between picked quantity and available inventory in Dif column

**Calculation Formula**:
```python
# Basic calculation
Dif = Ordered - Picked

# With SAP inventory check (advanced mode)
if Picked > Available_Stock_in_SAP:
    Dif = Picked - Available_Stock
else:
    Dif = Ordered - Picked
```

**Meaning Explanation**:
- **Dif > 0**: Short pick (ordered quantity > picked quantity)
- **Dif = 0**: Exact pick (ordered quantity = picked quantity)
- **Dif < 0**: Over pick (picked quantity > ordered quantity)

**Implementation Methods**:

1. **Quick Mode** (preprocessing stage):
```python
from src.orchestrator_legacy.preprocess_csv import calculate_dif_column

calculate_dif_column("data/inbox/OCR_for_Picking_New.csv")
# Simple calculation: Dif = Ordered - Picked
```

2. **SAP Check Mode** (advanced feature):
```python
from src.orchestrator_legacy.sap_inventory_check import check_and_update_dif_with_availability

check_and_update_dif_with_availability(
    csv_path="data/inbox/OCR_for_Picking_New.csv",
    lgnum="SC1",
    check_sap=True  # Enable SAP inventory check
)
# Query LT11 to get available inventory
# If Picked > Available, then Dif = Picked - Available
```

**Example Scenarios**:
```
Scenario 1: Normal short pick
Ordered = 100, Picked = 80
Dif = 100 - 80 = 20  (short pick 20)

Scenario 2: Normal over pick
Ordered = 100, Picked = 120
Dif = 100 - 120 = -20  (over pick 20)

Scenario 3: SAP inventory insufficient (with check_sap=True enabled)
Ordered = 100, Picked = 120, Available in SAP = 90
Dif = 120 - 90 = 30  (requested 120, but only 90 available, shortage of 30)
```

---

## Complete Workflow

### Flowchart

```
┌─────────────────────────────────────────────────┐
│ Step 1: Preprocessing Stage                     │
│ - Fill TO item column from SAP LT12            │
│ - Calculate Dif column (Ordered - Picked)      │
│ Input: OCR_for_Picking_New.csv                  │
│ Output: Updated CSV (with TO item and Dif)     │
└─────────────────────────────────────────────────┘
                      ↓
┌─────────────────────────────────────────────────┐
│ Step 2: Main Processing Stage (Loop1)          │
│ - Read processed CSV                            │
│ - Apply decision model                          │
│ - Execute LT11 confirmation                     │
│ - Record results to run_log.csv                 │
└─────────────────────────────────────────────────┘
                      ↓
┌─────────────────────────────────────────────────┐
│ Step 3: Postprocessing Stage                    │
│ - Read run_log.csv                              │
│ - Write Operation values back to CSV            │
│ - Create summary file (optional)                │
│ Output: Updated CSV (with Operation column)     │
└─────────────────────────────────────────────────┘
```

---

## Configuration Settings

Add to `config/config.yml`:

```yaml
# Data processing options
run_preprocessing: true   # Run preprocessing (fill TO item, calculate Dif)
run_postprocessing: true  # Run postprocessing (write Operation to CSV)
create_summary: true      # Create summary file grouped by OB and Item
```

---

## Usage

### Complete Flow (Recommended)

```bash
# Run from project root directory
cd D:\File\AI\TAWA

# Run complete flow (includes preprocessing, main processing, postprocessing)
python -m src.orchestrator_legacy.main
```

### Run Individual Stages

**Preprocessing only**:
```bash
python -m src.orchestrator_legacy.preprocess_csv
```

**Postprocessing only**:
```bash
python -m src.orchestrator_legacy.postprocess_csv
```

**SAP inventory check**:
```bash
python -m src.orchestrator_legacy.sap_inventory_check
```

---

## File Structure

```
D:\File\AI\TAWA\
├── src/
│   └── orchestrator_legacy/
│       ├── main.py                    # Main program (updated)
│       ├── preprocess_csv.py          # New: preprocessing module
│       ├── postprocess_csv.py         # New: postprocessing module
│       └── sap_inventory_check.py     # New: SAP inventory check
├── config/
│   └── config.yml                     # Updated configuration
├── data/
│   └── inbox/
│       ├── OCR_for_Picking_New.csv    # Input/output CSV
│       └── OCR_for_Picking_New_summary.csv  # Summary output
└── logs/
    └── ecq_run_log.csv                # Processing log
```

---

## CSV Column Descriptions

| CSV Column Name | Purpose | Fill Method |
|---------|------|---------|
| Page Number | Page reference | Manual/OCR |
| TO | Transfer order number | Manual/OCR |
| **TO item** | TO line item number | **Preprocessing (from LT12)** |
| OB | Outbound delivery number | Manual/OCR |
| Ship To | Ship-to location | Manual/OCR |
| Item | OB line item number | Manual/OCR |
| Article | Material number | Manual/OCR |
| UOM | Unit of measure | Manual/OCR |
| Ordered | Order quantity | Manual/OCR |
| Picked | Picked quantity | Manual/OCR |
| **Operation** | Confirmation result | **Postprocessing (from run_log)** |
| **Dif** | Quantity difference | **Preprocessing (calculated)** |
| Transfer Order Number | New TO number (future) | Not implemented |
| Transfer order item | New TO item (future) | Not implemented |

---

## Common Issues Troubleshooting

### Issue: TO item column not filled
**Solution**: 
1. Ensure SAP GUI is running
2. Check SAP connection in preprocessing stage
3. Verify TO number exists in SAP LT12

### Issue: Operation column empty after processing
**Solution**:
1. Check if `run_log.csv` is created
2. Confirm `run_postprocessing: true` in configuration
3. Ensure TO and TO item match between CSV and run_log

### Issue: Dif column shows unexpected values
**Solution**:
1. Verify Ordered and Picked columns are numeric types
2. Check for empty or invalid data
3. Use `check_sap=True` for accurate inventory check

---

## Decision Model Reference

| Condition | Action | Operation Value | SAP LT11 | Difference Indicator |
|-----|------|-------------|----------|---------|
| Picked = 0 | CONFIRM_TORECREATE | TO RECREATE | Quantity = 0 | Yes (2) |
| Picked = Ordered | CONFIRM_POST | POST | Quantity = Ordered | No |
| Picked > Ordered | CONFIRM_POSTWITHDIF | DIFFERENCE | Quantity = Picked | Yes (2) |
| Picked < Ordered | CONFIRM_TORECREATE | TO RECREATE | Quantity = 0 | Yes (2) |

---

## Important Notes

1. **Preprocessing must run first**: Ensure TO item column is filled before running main processing
2. **SAP Connection**: All stages require SAP GUI to be running and logged in
3. **Data Backup**: Recommend backing up original CSV file before processing
4. **Dry Run Mode**: First-time use should set `dry_run: true` for testing
5. **Permission Check**: Ensure SAP user has execution permissions for LT11, LT12

---

## Next Steps Improvement Plan

1. ✅ Preprocessing: Fill TO item from LT12
2. ✅ Preprocessing: Calculate Dif column
3. ✅ Postprocessing: Write Operation to CSV
4. ✅ Postprocessing: Create summary with TO RECREATE rules
5. ⏳ Integration: Fill Transfer Order Number/item from newly created TO
6. ⏳ Advanced: Real-time SAP inventory availability check during processing
7. ⏳ Validation: Pre-check before LT11 execution

---

**Last Updated**: 2025-10-15
**Version**: 2.0

