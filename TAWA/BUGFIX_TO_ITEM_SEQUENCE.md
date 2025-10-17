# Bug Fix: TO Item Should Only Be Filled from LT12, Not Sequence

## Date: 2025-10-16

## Problem Identified

In `main.py`, the `preprocess_excel_to_csv()` function was **incorrectly** generating TO item numbers using a sequence counter:

```python
# ❌ WRONG - Line 345 (old code)
out["TO item"] = (df.groupby("TO", dropna=False).cumcount() + 1).astype("string")
```

This would generate sequential numbers (1, 2, 3, 4...) for each TO group, but SAP TO item numbers are **NOT** sequential - they come from the actual TAPOS field in LT12 and can be any numbers (e.g., 1, 3, 6, 8).

## Changes Made

### 1. Fixed TO Item Generation in Excel-to-CSV Conversion

**File**: `main.py` (Line 345)

**Before**:
```python
# Generate TO item sequence (increment per TO group)
out["TO item"] = (df.groupby("TO", dropna=False).cumcount() + 1).astype("string")
```

**After**:
```python
# TO item will be filled by LT12 query in preprocessing stage - DO NOT use sequence!
out["TO item"] = ""
```

### 2. Added Warning Comment in Function Docstring

**File**: `main.py` (Lines 282-284)

Added clear warning in `preprocess_excel_to_csv()` docstring:
```python
"""
IMPORTANT: This function only converts Excel to CSV structure.
TO item column is left EMPTY and will be filled by querying SAP LT12.
DO NOT use sequence/counter logic to fill TO item!
"""
```

### 3. Added Mandatory LT12 Query Step in Main Workflow

**File**: `main.py` (Lines 1088-1101)

Added a mandatory step to fill TO items from LT12 **before** Loop1 starts:

```python
# Step 1: Fill TO items from SAP LT12 (MANDATORY - always run)
print(f"\n{'='*60}")
print("PRE-LOOP1: Filling TO item numbers from SAP LT12")
print(f"{'='*60}")

from src.orchestrator_legacy.preprocess_csv import fill_to_items_from_sap
lgnum = self.config.get('warehouse_default', 'SC1')

if not fill_to_items_from_sap(csv_path=self.input_csv, lgnum=lgnum):
    print("[ERROR] Failed to fill TO items from LT12, cannot continue")
    print("[INFO] TO item column must be filled from SAP LT12 before processing")
    return {"total": 0, "success": 0, "failed": 1, "skipped": 0}

print(f"[OK] TO items successfully filled from LT12")
```

### 4. Created Policy Documentation

**File**: `TO_ITEM_FILLING_POLICY.md` (NEW)

Created comprehensive documentation explaining:
- The correct process for filling TO items
- Why sequence logic is wrong
- Implementation details
- Examples showing the difference

## Workflow After Fix

```
1. Excel Input
   ↓
2. preprocess_excel_to_csv() - Convert to CSV with TO item = ""
   ↓
3. fill_to_items_from_sap() - Query LT12 and fill real TO item values
   ↓
4. Loop1: LT11 Confirmation (uses real TO item numbers)
   ↓
5. Loop2: VL02N Adjustments
   ↓
6. Loop3: OB Batch Processing
```

## Example Impact

**Old Behavior (WRONG)**:
```
TO      | TO item | Article  | Comment
--------|---------|----------|------------------
2612000 | 1       | 1320070  | ❌ Sequential (wrong)
2612000 | 2       | 1320071  | ❌ Sequential (wrong)
2612000 | 3       | 1320072  | ❌ Sequential (wrong)
```

**New Behavior (CORRECT)**:
```
TO      | TO item | Article  | Comment
--------|---------|----------|------------------
2612000 | 6       | 1320070  | ✅ From SAP LT12
2612000 | 2       | 1320071  | ✅ From SAP LT12
2612000 | 8       | 1320072  | ✅ From SAP LT12
```

## Testing

To verify the fix:

```bash
# Test with dry run
python run_tawa.py --mode full --dry-run

# Expected output should show:
# PRE-LOOP1: Filling TO item numbers from SAP LT12
# [OK] TO items successfully filled from LT12
```

## Files Modified

1. `main.py`
   - Line 345: Removed sequence logic, set TO item to empty string
   - Lines 282-284: Added warning in docstring
   - Lines 1088-1101: Added mandatory LT12 query step

2. `TO_ITEM_FILLING_POLICY.md` (NEW)
   - Policy documentation

3. `BUGFIX_TO_ITEM_SEQUENCE.md` (NEW)
   - This file - bug fix summary

## Related Files (No Changes Needed)

- `src/orchestrator_legacy/preprocess_csv.py` - Already correctly implements LT12 query
- `notebooks/tawa_orchestrator_debug copy.ipynb` - Reference implementation (correct)
- `run_tawa.py` - Already correctly calls preprocessing

## Status

✅ **FIXED** - TO item is now ONLY filled from SAP LT12, never from sequence logic

