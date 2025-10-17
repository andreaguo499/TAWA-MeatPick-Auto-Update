# ⚠️ CRITICAL: TO Item Filling Policy

## 🚨 ABSOLUTE RULE: TO Item MUST ONLY Come from SAP LT12

### DO NOT USE SEQUENCE FOR TO ITEM - EVER!

---

## The Problem with Sequence

**WRONG Approach** (❌ NEVER DO THIS):
```python
# ❌ WRONG - This creates fake numbers!
out["TO item"] = (df.groupby("TO", dropna=False).cumcount() + 1).astype("string")

# This generates: 1, 2, 3, 4, 5...
# But SAP has: 1, 3, 6, 8, 10... (real TAPOS values)
```

**Why This is WRONG**:
1. ❌ TO item is a **real SAP field** (TAPOS), not a sequence
2. ❌ SAP TO item numbers are **NOT always sequential** (can be 1, 3, 6, 8...)
3. ❌ Using sequence will cause **LT11 confirmation to fail** (wrong item number)
4. ❌ Data integrity is **completely broken**

---

## The CORRECT Approach

### ✅ Solution 1: Fill from LT12 (The ONLY Correct Way)

```python
# ✅ CORRECT - Leave empty, will be filled by LT12
out["TO item"] = ""

# Then run mandatory LT12 query to fill real values
from src.orchestrator_legacy.preprocess_csv import fill_to_items_from_sap
fill_to_items_from_sap(csv_path, lgnum="SC1")
```

**How LT12 Query Works**:
```
1. Connect to SAP
2. For each TO number (e.g., 2612000):
   - Navigate to /nLT12
   - Read table rows (0, 3, 6, 9...)
   - Enter each row detail (F2)
   - Read TAPOS field (TO item)
   - Match by Article number
3. Fill TO item with REAL SAP values
```

### ✅ Solution 2: If You Need a Sequence, Create a SEPARATE Column

```python
# ✅ CORRECT - TO item from LT12 only
out["TO item"] = ""

# ✅ CORRECT - Separate column for sequence tracking
out["Row Sequence"] = (df.groupby("TO", dropna=False).cumcount() + 1).astype("string")
```

**Result**:
```
TO      | TO item | Row Sequence | Article | Notes
--------|---------|--------------|---------|------------------
2612000 | 6       | 1            | 1320070 | TO item from SAP
2612000 | 2       | 2            | 1320071 | TO item from SAP
2612000 | 8       | 3            | 1320072 | TO item from SAP
```

- `TO item` = Real SAP value (6, 2, 8) ✅
- `Row Sequence` = Your tracking number (1, 2, 3) ✅

---

## Implementation in Code

### 1. Excel to CSV Conversion (`main.py`)

```python
def preprocess_excel_to_csv(self):
    """
    ⚠️ CRITICAL: TO item MUST be filled by LT12 query - NEVER use sequence!
    """
    # Remove leading zeros
    out["TO"] = df["TO"].astype(str).str.replace(r"^000", "", regex=True)
    
    # ✅ CORRECT: Leave TO item empty
    out["TO item"] = ""
    
    # ✅ OPTIONAL: Add separate sequence column if needed
    out["Row Sequence"] = (df.groupby("TO", dropna=False).cumcount() + 1).astype("string")
    
    # ... rest of code
```

### 2. Mandatory LT12 Query (`main.py::run_all_loops`)

```python
def run_all_loops(self):
    # Step 0: Convert Excel to CSV (if needed)
    if self.needs_preprocessing:
        self.preprocess_excel_to_csv()  # TO item = "" here
    
    # ⚠️ MANDATORY STEP: Fill TO items from LT12
    print("PRE-LOOP1: Filling TO item numbers from SAP LT12")
    from src.orchestrator_legacy.preprocess_csv import fill_to_items_from_sap
    
    if not fill_to_items_from_sap(csv_path=self.input_csv, lgnum="SC1"):
        print("[ERROR] Failed to fill TO items from LT12, cannot continue")
        return {"total": 0, "success": 0, "failed": 1, "skipped": 0}
    
    # NOW TO item is filled with real SAP values
    
    # Step 1: Run Loop1 (uses real TO item)
    # Step 2: Run Loop2
    # Step 3: Run Loop3
```

---

## Real Example

### SAP LT12 Screen (TO 2612000):

```
Item | Material | Quantity | TO item (TAPOS)
-----|----------|----------|----------------
  0  | 1320070  | 100      | 6
  3  | 1320071  | 200      | 2  
  6  | 1320072  | 150      | 8
```

Notice: TO item is 6, 2, 8 (NOT 1, 2, 3!)

### Excel Input:

```
TO          | Article
------------|----------
0002612000  | 1320070
0002612000  | 1320071
0002612000  | 1320072
```

### After Excel-to-CSV (Wrong vs Right):

**❌ WRONG (Using Sequence)**:
```
TO      | TO item | Article
--------|---------|----------
2612000 | 1       | 1320070  ❌ Wrong! SAP has 6
2612000 | 2       | 1320071  ✓ Luck! Matches SAP
2612000 | 3       | 1320072  ❌ Wrong! SAP has 8
```

**✅ CORRECT (Empty, then LT12)**:
```
After Excel-to-CSV:
TO      | TO item | Row Sequence | Article
--------|---------|--------------|----------
2612000 |         | 1            | 1320070
2612000 |         | 2            | 1320071
2612000 |         | 3            | 1320072

After LT12 Query:
TO      | TO item | Row Sequence | Article
--------|---------|--------------|----------
2612000 | 6       | 1            | 1320070  ✅ Correct!
2612000 | 2       | 2            | 1320071  ✅ Correct!
2612000 | 8       | 3            | 1320072  ✅ Correct!
```

---

## Why This Matters

### Scenario: Loop1 LT11 Confirmation

```python
# LT11 needs exact TO + TO item to confirm
# Script calls: LT11.vbs <TO> <TO_item> <qty>
```

**With Wrong TO item (sequence)**:
```
Call: LT11.vbs 2612000 1 100  ❌ Item 1 doesn't exist!
SAP Error: "Item 000001 not found in TO 2612000"
```

**With Correct TO item (from LT12)**:
```
Call: LT11.vbs 2612000 6 100  ✅ Item 6 exists!
SAP Success: "TO 2612000 item 6 confirmed"
```

---

## Files That Enforce This Rule

### 1. `main.py` (Lines 344-350)

```python
# ⚠️ CRITICAL: TO item MUST be filled by LT12 query - NEVER use sequence!
out["TO item"] = ""
out["Row Sequence"] = (df.groupby("TO", dropna=False).cumcount() + 1).astype("string")
```

### 2. `main.py` (Lines 1093-1107)

```python
# ⚠️ MANDATORY STEP: Fill TO items from SAP LT12
from src.orchestrator_legacy.preprocess_csv import fill_to_items_from_sap
if not fill_to_items_from_sap(csv_path=self.input_csv, lgnum=lgnum):
    print("[ERROR] Failed to fill TO items from LT12, cannot continue")
    return {"total": 0, "success": 0, "failed": 1, "skipped": 0}
```

### 3. `notebooks/tawa_orchestrator_debug copy.ipynb` (Cell 1)

```python
# ⚠️ CRITICAL: TO item 必须由 LT12 查询填充 - 绝不使用序列！
out["TO item"] = ""
out["Row Sequence"] = (df.groupby("TO", dropna=False).cumcount() + 1).astype("string")
```

---

## Testing

### Verify Correct Implementation:

```bash
# Run full workflow
python run_tawa.py --mode full

# Expected output:
# PRE-LOOP1: Filling TO item numbers from SAP LT12
# [1/N] Processing TO: 2612000
#   ✓ LT12 query completed: Found X items
#   ✓ Updated Y row(s): Article 1320070 → TO item 6
# [OK] TO items successfully filled from LT12
# LOOP1: LT11 Confirmation...
```

### Verify Data Integrity:

```python
import pandas as pd

df = pd.read_csv("data/inbox/OCR_for_Picking_New.csv")

# Check 1: TO item should NOT be sequential
to_groups = df.groupby("TO")["TO item"].apply(list)
print("TO item values (should NOT be [1,2,3...]):")
print(to_groups)

# Check 2: Row Sequence IS sequential
df["Row Sequence"] = df.groupby("TO").cumcount() + 1
print("\nRow Sequence (SHOULD be [1,2,3...]):")
print(df[["TO", "TO item", "Row Sequence"]])
```

---

## Summary

| Column | Source | Example Values | Use Case |
|--------|--------|----------------|----------|
| **TO item** | ✅ SAP LT12 ONLY | 6, 2, 8 | SAP operations (LT11, VL02N) |
| **Row Sequence** | ✅ Python sequence | 1, 2, 3 | Internal tracking (optional) |

### Golden Rules:

1. ✅ **TO item** = ONLY from LT12 query
2. ✅ **Row Sequence** = Use this if you need a counter
3. ❌ **NEVER** use sequence logic for TO item
4. ✅ **ALWAYS** run LT12 query before Loop1

---

## References

- Implementation: `src/orchestrator_legacy/preprocess_csv.py::fill_to_items_from_sap()`
- Notebook: `notebooks/tawa_orchestrator_debug copy.ipynb` (Cell 1 & PRE-LOOP1 cell)
- Main workflow: `main.py::run_all_loops()`
- Documentation: This file

