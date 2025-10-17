# Operation Code and Diff Column Logic

## 📋 Overview

This document describes the implementation of **Operation Code determination** and **Diff column calculation** logic in the TAWA system. These features automatically determine the correct SAP operation based on the comparison between Picked and Ordered quantities.

---

## ✅ Operation Code Determination

### Purpose

The Operation Code helps determine the correct SAP operation based on the difference between *Picked* and *Ordered* quantities. This automated determination occurs during the **Excel to CSV conversion** and **preprocessing** steps.

### Logic Table

| Condition         | Operation Code | Description                          | SAP Action |
|------------------|----------------|--------------------------------------|------------|
| Picked = Ordered | `POST`         | Normal confirmation                  | LT11: Normal confirmation, no difference indicator |
| Picked < Ordered | `POSTWITHDIF`  | Short pick confirmation              | LT11: Confirmation with difference indicator = 2 |
| Picked > Ordered | `TORECREATE`   | Over pick – requires TO recreation   | VL02N: Update with available inventory, then LT11 zero confirmation |

### When to Use Each Code

#### POST (Normal Confirmation)
- **Condition**: Picked quantity equals Ordered quantity
- **Next Steps**: 
  - Proceed directly to **LT11** for normal confirmation
  - No additional steps required in VL02N

#### POSTWITHDIF (Short Pick)
- **Condition**: Picked quantity is less than Ordered quantity
- **Next Steps**: 
  - Proceed directly to **LT11** with difference indicator
  - No additional steps required in VL02N

#### TORECREATE (Over Pick)
- **Condition**: Picked quantity is greater than Ordered quantity
- **Example Scenario**: Order placed in boxes but picked in pounds
- **Next Steps**: 
  1. **VL02N**: Update delivery with available inventory (special handling)
  2. **LT11**: Zero confirmation to return items to stock
  3. **LT21**: Recreate Transfer Order with correct quantity

---

## 🔄 Diff Column Calculation

### Basic Calculation (All Cases)

**Formula**: `Dif = Ordered - Picked`

**Interpretation**:
- **Dif > 0**: Short pick (ordered more than picked)
- **Dif = 0**: Exact pick (ordered equals picked)
- **Dif < 0**: Over pick (picked more than ordered)

### Special Handling for TORECREATE (Over Pick)

When `Operation Code = TORECREATE`, additional logic is applied during VL02N processing:

#### Step-by-Step Process

1. **Initial Entry**: 
   - Enter a large quantity (e.g., `100000`) in the Picked Quantity field in VL02N
   - This triggers SAP's inventory availability check

2. **SAP Response**: 
   - SAP displays a popup or status message showing the **available inventory**
   - Example: "Only 7,184.200 available"

3. **Copy Available Inventory**:
   - Parse the available inventory from the popup/message
   - Update the Picked Quantity field with this value

4. **Update Diff Column**:
   - Calculate: `Diff = Picked (original) - Available Inventory`
   - Example: If original Picked = 10000 and Available = 7184.200, then Diff = 2815.8
   - Store this value in the **Dif column** of the Excel/CSV file

#### Example

```
Original Data:
- Ordered: 100 (boxes)
- Picked: 10000 (pounds)
- Operation Code: TORECREATE (because 10000 > 100)

After VL02N Processing:
1. Enter "100000" in VL02N picked quantity field
2. SAP responds: "Only 7,184.200 available"
3. Update picked quantity to "7184.200"
4. Calculate Diff: 10000 - 7184.200 = 2815.8
5. Update Excel:
   - Picked: 7184.200 (available inventory)
   - Dif: 2815.8 (difference between original and available)
   - Operation: TORECREATE
```

---

## 🔧 Implementation Details

### 1. Excel to CSV Conversion (`main.py`)

Location: `main.py::preprocess_excel_to_csv()`

```python
# Calculate Operation Code based on Picked vs Ordered comparison
ordered_num = pd.to_numeric(df["Ordered"], errors='coerce').fillna(0)
picked_num = pd.to_numeric(df["Picked"], errors='coerce').fillna(0)

operation_codes = []
for o, p in zip(ordered_num, picked_num):
    if p == o:
        operation_codes.append("POST")
    elif p < o:
        operation_codes.append("POSTWITHDIF")
    else:  # p > o
        operation_codes.append("TORECREATE")

out["Operation"] = operation_codes

# Calculate initial Dif (Ordered - Picked)
out["Dif"] = ordered_num - picked_num
```

### 2. Preprocessing Module (`src/orchestrator_legacy/preprocess_csv.py`)

Two new functions added:

#### `calculate_operation_code(csv_path: str)`
- Determines Operation Code for each row
- Reads Ordered and Picked quantities
- Applies comparison logic
- Updates Operation column in CSV

#### `calculate_dif_column(csv_path: str)`
- Calculates initial Dif value: `Ordered - Picked`
- Note: For TORECREATE cases, this will be updated during VL02N processing

### 3. VL02N Processing (`src/services/vl02n.py`)

#### Enhanced Function: `set_lfimg_and_handle_msg150()`

New parameter: `operation_code`

**TORECREATE Logic**:
```python
if operation_code == "TORECREATE":
    # Step 1: Enter large quantity to trigger inventory check
    lf.text = "100000"
    session.findById("wnd[0]").sendVKey(0)  # Enter
    
    # Step 2: Check for popup or status bar showing available inventory
    time.sleep(0.5)
    
    # Step 3: Parse available inventory from message
    available_qty = _parse_first_number(status_message)
    
    if available_qty > 0 and available_qty < original_qty:
        # Step 4: Update with available inventory
        lf.text = str(available_qty)
        session.findById("wnd[0]").sendVKey(0)  # Enter
        
        # Step 5: Calculate difference
        diff = original_qty - available_qty
        
        return available_qty, diff, status_text
```

#### Enhanced Function: `update_delivery_quantity()`

New parameter: `operation_code`

Passes the operation code to `set_lfimg_and_handle_msg150()` for special handling.

---

## 📊 Workflow Integration

### Complete Flow

```
1. Excel Input
   ↓
2. Excel to CSV Conversion (main.py)
   - Calculate Operation Code
   - Calculate initial Dif
   ↓
3. Preprocessing (preprocess_csv.py)
   - Fill TO items from LT12
   - Recalculate Operation Code (if needed)
   - Update Dif column
   ↓
4. Loop Processing
   ↓
5. VL02N Processing (for TORECREATE)
   - Enter large quantity to check inventory
   - Update with available inventory
   - Calculate and return Diff
   - Update Excel/CSV with new Diff value
   ↓
6. LT11 Confirmation
   - POST: Normal confirmation
   - POSTWITHDIF: Short pick confirmation
   - TORECREATE: Zero confirmation
   ↓
7. Post-processing
   - Update Operation column with results
   - Generate summary
```

### Operation Code Flow Chart

```
Start: Compare Picked vs Ordered
    ↓
    ├─ Picked = Ordered? → YES → Operation = POST → LT11 Normal Confirmation
    │                      ↓ NO
    ├─ Picked < Ordered? → YES → Operation = POSTWITHDIF → LT11 with Difference
    │                      ↓ NO
    └─ Picked > Ordered → Operation = TORECREATE 
                          ↓
                          VL02N (check inventory)
                          ↓
                          Update Diff column
                          ↓
                          LT11 Zero Confirmation
                          ↓
                          LT21 Recreate TO
```

---

## 🎯 Usage Examples

### Example 1: Normal Pick (POST)

**Input**:
```
Ordered: 100
Picked: 100
```

**Processing**:
```
Operation Code: POST
Dif: 0
```

**Actions**:
- No VL02N required
- LT11: Normal confirmation with Actual Qty = 100

---

### Example 2: Short Pick (POSTWITHDIF)

**Input**:
```
Ordered: 100
Picked: 75
```

**Processing**:
```
Operation Code: POSTWITHDIF
Dif: 25 (100 - 75)
```

**Actions**:
- No VL02N required
- LT11: Confirmation with difference indicator = 2, Actual Qty = 75

---

### Example 3: Over Pick (TORECREATE)

**Input**:
```
Ordered: 100
Picked: 10000
```

**Initial Processing**:
```
Operation Code: TORECREATE
Dif: -9900 (100 - 10000)
```

**VL02N Processing**:
```
1. Enter "100000" in VL02N
2. SAP Response: "Only 7,184.200 available"
3. Update Picked Quantity: 7184.200
4. Calculate Diff: 10000 - 7184.200 = 2815.8
```

**Final Result**:
```
Operation Code: TORECREATE
Picked: 7184.200 (updated)
Dif: 2815.8 (updated)
```

**Actions**:
- VL02N: Update delivery with 7184.200
- LT11: Zero confirmation (Actual Qty = 0)
- LT21: Recreate TO for correct quantity

---

## 🔍 Testing

### Test Cases

#### Test 1: POST Operation
```python
# Input
ordered = 100
picked = 100

# Expected
operation_code = "POST"
dif = 0

# Verify
assert operation_code == "POST"
assert dif == 0
```

#### Test 2: POSTWITHDIF Operation
```python
# Input
ordered = 100
picked = 75

# Expected
operation_code = "POSTWITHDIF"
dif = 25

# Verify
assert operation_code == "POSTWITHDIF"
assert dif == 25
```

#### Test 3: TORECREATE Operation
```python
# Input
ordered = 100
picked = 10000

# Initial Expected
operation_code = "TORECREATE"
dif = -9900

# After VL02N (assume available inventory = 7184.200)
final_picked = 7184.200
final_dif = 10000 - 7184.200  # = 2815.8

# Verify
assert operation_code == "TORECREATE"
assert final_picked == 7184.200
assert final_dif == 2815.8
```

### Running Tests

```bash
# Run preprocessing with operation code calculation
python -m src.orchestrator_legacy.preprocess_csv

# Run complete workflow with operation code support
python run_tawa.py --mode full

# Test VL02N with operation code
python -m tests.test_services_vl02n
```

---

## 📝 Important Notes

### For POST and POSTWITHDIF
- **No additional steps required in VL02N**
- Proceed directly to LT11 confirmation
- Dif column remains as initially calculated

### For TORECREATE
- **Additional VL02N processing required**
- Inventory availability check is automatic
- Dif column is updated with actual difference
- Requires subsequent LT21 to recreate TO

### Data Consistency
- Operation Code is calculated during conversion and preprocessing
- Dif column has two stages:
  1. Initial calculation: `Ordered - Picked`
  2. Updated calculation (TORECREATE only): `Original Picked - Available Inventory`

### Error Handling
- If inventory check fails, uses original picked quantity
- Logs all VL02N operations for debugging
- Returns detailed status messages

---

## 🔗 Related Documentation

- [AGGREGATION_RULES.md](../AGGREGATION_RULES.md) - Data aggregation rules
- [WORKFLOW_IMPROVEMENTS.md](WORKFLOW_IMPROVEMENTS.md) - Overall workflow documentation
- [LOOP2_VL02N_FIXES_SUMMARY.md](LOOP2_VL02N_FIXES_SUMMARY.md) - VL02N fixes and improvements

---

## 📅 Version History

| Date       | Version | Changes |
|------------|---------|---------|
| 2025-10-17 | 1.0     | Initial implementation of Operation Code and Diff column logic |

---

## 👥 Maintenance

For questions or issues related to Operation Code and Diff column logic, please refer to:
- Implementation files: `main.py`, `src/orchestrator_legacy/preprocess_csv.py`, `src/services/vl02n.py`
- Test files: `tests/test_services_vl02n.py`, `tests/test_improved_vl02n.py`

