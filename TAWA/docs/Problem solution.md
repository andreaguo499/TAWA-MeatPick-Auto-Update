Here’s the full English translation of your document, structured for clarity and professionalism:

---

# TAWA System Issue Resolution Guide

## Summary of Issues and Solutions

### 1. ✅ Picked Quantity Misalignment

**Issue**:  
The picked quantity shown in the report does not match the actual ticket data. Many entries captured the weight from the previous row.

**Root Cause**:  
- After reading data from the CSV, the program only writes results to `run_log.csv`.  
- It does not write the Operation and Dif columns back to the original CSV.  
- This causes misalignment when viewing the report.

**Solution**:  
- Created a `postprocess_csv.py` module to write results back to the original CSV.  
- Added data validation to ensure TO and TO item match correctly.  
- Integrated into the full workflow in `main.py`.

**Usage**:
```bash
# In config.yml
run_postprocessing: true  # Enable post-processing
```

---

### 2. ✅ TO Item Column Logic

**Your Question**:  
How is the TO item column populated? Is it copied from SAP LT12?

**Answer**:  
- Yes, the TO item column is populated by querying SAP **LT12** (not LT21).  
- The logic is implemented in the `preprocess_csv.py` module.

**Detailed Process**:
1. Connect to SAP GUI  
2. For each unique TO number, enter transaction LT12  
3. Dynamically read the table (row index increments: 0, 3, 6, 9...)  
4. Read the TO item number (TAPOS field) from each row  
5. Match the Article (material number) with the CSV row  
6. Fill the "TO item" column for the matched row

**Code Location**:  
`src/orchestrator_legacy/preprocess_csv.py::fill_to_items_from_sap()`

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

### 3. ⏳ Transfer Order Number and Transfer Order Item Columns

**Your Question**:  
Are these columns populated based on newly created TOs in SAP?

**Current Status**:  
- These columns are currently **empty** in the CSV.  
- No existing logic to populate them from newly created TOs.

**Future Implementation Suggestion**:  
- Integrate LT21 (create TO) or LT01 (create TO from delivery).  
- After TO creation, write the new TO number and item back to the CSV.  
- This is a pending feature (TODO #5).

**Suggested Implementation Point**:  
- During Phase 2 or Loop2 processing  
- When Operation = "TO RECREATE"  
- Call LT21 to create new TO, retrieve TO number and item  
- Write back to "Transfer Order Number" and "Transfer Order Item" columns

---

### 4. ✅ Operation Column Logic

**Your Requirement**:  
The Operation column should guide the second step: confirming each TO line via LT11, with three operation types.

**Three Scenarios**:
1. **POST**: Picked = Ordered (exact match, normal posting)  
2. **DIFFERENCE**: Picked < Ordered (short pick, confirm with difference)  
3. **TO RECREATE**: Picked > Ordered (over pick, confirm with 0 and mark for TO recreation)

**Special Rule**:  
If any row under the same OB and Item is marked as TO RECREATE, the aggregated row is also marked as TO RECREATE. Extra rows are removed.

**Implementation Details**:
```python
# Decision logic (in decision_model.py)
if picked == 0:
    action = "CONFIRM_TORECREATE"
    operation = "TO RECREATE"
elif picked == ordered:
    action = "CONFIRM_POST"
    operation = "POST"
elif picked > ordered:
    action = "CONFIRM_POSTWITHDIF"
    operation = "DIFFERENCE"
else:  # picked < ordered
    action = "CONFIRM_TORECREATE"
    operation = "TO RECREATE"
```

**SAP LT11 Mapping**:

| Condition         | SAP Action           | Actual Qty | Difference Flag |
|------------------|----------------------|------------|-----------------|
| Picked = 0       | CONFIRM_TORECREATE    | 0          | Yes (2)         |
| Picked = Ordered | CONFIRM_POST          | Ordered    | No              |
| Picked > Ordered | CONFIRM_POSTWITHDIF   | Picked     | Yes (2)         |
| Picked < Ordered | CONFIRM_TORECREATE    | 0          | Yes (2)         |

**Post-Processing**:  
- Read results from `run_log.csv`  
- Write back to the Operation column in the input CSV  
- Generate summary file applying TO RECREATE aggregation rules

---

### 5. ✅ Dif Column Calculation Logic

**Your Requirement**:  
- The Dif column should show quantity gap (Ordered - Picked)  
- In SAP, if picked quantity exceeds available stock, use available stock for picking  
- The difference between picked and available stock is written to the Dif column

**Calculation Formula**:
```python
# Basic calculation
Dif = Ordered - Picked

# With SAP stock check (advanced mode)
if Picked > Available_Stock_in_SAP:
    Dif = Picked - Available_Stock
else:
    Dif = Ordered - Picked
```

**Interpretation**:
- **Dif > 0**: Short pick (Ordered > Picked)  
- **Dif = 0**: Exact pick  
- **Dif < 0**: Over pick (Picked > Ordered)

**Implementation**:

1. **Quick Mode** (Preprocessing):
```python
from src.orchestrator_legacy.preprocess_csv import calculate_dif_column

calculate_dif_column("data/inbox/OCR_for_Picking_New.csv")
# Simple calculation: Dif = Ordered - Picked
```

2. **SAP Check Mode** (Advanced):
```python
from src.orchestrator_legacy.sap_inventory_check import check_and_update_dif_with_availability

check_and_update_dif_with_availability(
    csv_path="data/inbox/OCR_for_Picking_New.csv",
    lgnum="SC1",
    check_sap=True  # Enable SAP stock check
)
# Query LT11 for available stock
# If Picked > Available, then Dif = Picked - Available
```

**Example Scenarios**:
```
Case 1: Normal short pick
Ordered = 100, Picked = 80
Dif = 100 - 80 = 20

Case 2: Normal over pick
Ordered = 100, Picked = 120
Dif = 100 - 120 = -20

Case 3: SAP stock insufficient (check_sap=True)
Ordered = 100, Picked = 120, Available = 90
Dif = 120 - 90 = 30
```

---

## Full Workflow

### Flowchart
```
┌─────────────────────────────────────────────────┐
│ Step 1: Preprocessing                            │
│ - Fill TO item column from SAP LT12              │
│ - Calculate Dif column (Ordered - Picked)        │
│ Input: OCR_for_Picking_New.csv                   │
│ Output: Updated CSV with TO item and Dif         │
└─────────────────────────────────────────────────┘
                      ↓
┌─────────────────────────────────────────────────┐
│ Step 2: Main Processing (Loop1)                  │
│ - Read processed CSV                             │
│ - Apply decision model                           │
│ - Confirm via LT11                               │
│ - Log results to run_log.csv                     │
└─────────────────────────────────────────────────┘
                      ↓
┌─────────────────────────────────────────────────┐
│ Step 3: Post-Processing                          │
│ - Read run_log.csv                               │
│ - Write Operation values back to CSV             │
│ - Create summary file (optional)                 │
│ Output: Updated CSV with Operation column        │
└─────────────────────────────────────────────────┘
```

---

## Configuration Settings

In `config/config.yml`:

```yaml
# Data processing options
run_preprocessing: true   # Run preprocessing (fill TO item, calculate Dif)
run_postprocessing: true  # Run post-processing (write Operation to CSV)
create_summary: true      # Create summary file grouped by OB and Item
```

---

## Usage Instructions

### Full Workflow (Recommended)
```bash
# Run from project root
cd D:\File\AI\TAWA

# Run full workflow (preprocessing, main, post-processing)
python -m src.orchestrator_legacy.main
```

### Run Individual Stages

**Preprocessing only**:
```bash
python -m src.orchestrator_legacy.preprocess_csv
```

**Post-processing only**:
```bash
python -m src.orchestrator_legacy.postprocess_csv
```

**SAP Inventory Check**:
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
│       ├── postprocess_csv.py         # New: post-processing module
│       └── sap_inventory_check.py     # New: SAP