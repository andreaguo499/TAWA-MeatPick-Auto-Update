# TORECREATE LT11 Confirmation Fix

## Issue Description

**Problem**: When a transfer order item had `picked > ordered` (TORECREATE case), the system was skipping actual LT11 confirmation or confirming with quantity 0, instead of confirming with the actual picked quantity.

**Example**: Article 1330354 in TO 2611990-3
- Ordered: 0.5 LB
- Picked: 10 LB
- Previous behavior: Skipped LT11 or confirmed with 0
- Expected behavior: Confirm with 10 LB (actual picked quantity)

## Root Cause

The system had two implementations with the same issue:

1. **`src/rules/decision_model.py`**: For TORECREATE cases, returned `actual_qty=0`
2. **`src/orchestrators/loop1_confirm.py`**: Called `lt11.confirm_zero()` for TORECREATE
3. **`main.py`**: Called `self._mark_to_recreate()` which only queued the item without LT11 confirmation

## Changes Made

### 1. Decision Model (`src/rules/decision_model.py`)

**Before**:
```python
else:  # picked > order
    return Decision(
        action="CONFIRM_TORECREATE",
        reason="picked>ordered -> over_pick_requires_to_recreate",
        to_recreate=True,
        actual_qty=0  # Used 0 - WRONG
    )
```

**After**:
```python
else:  # picked > order
    return Decision(
        action="CONFIRM_TORECREATE",
        reason="picked>ordered -> confirm_with_picked_then_recreate",
        to_recreate=True,
        actual_qty=picked  # Use actual picked quantity - CORRECT
    )
```

### 2. Loop1 Orchestrator (`src/orchestrators/loop1_confirm.py`)

**Before**:
```python
elif decision["action"] == "CONFIRM_TORECREATE":
    result = execute_with_retry(
        lt11.confirm_zero,  # Confirmed with 0 - WRONG
        to_number=row["to_number"],
        to_item=row["to_item"],
        warehouse=whs_default
    )
```

**After**:
```python
elif decision["action"] == "CONFIRM_TORECREATE":
    # TORECREATE: Confirm with actual picked quantity (not zero)
    # This properly records what was picked before Loop2/Loop3 adjustments
    result = execute_with_retry(
        lt11.confirm_with_diff,  # Use difference confirmation - CORRECT
        to_number=row["to_number"],
        to_item=row["to_item"],
        warehouse=whs_default,
        picked_qty=decision["actual_qty"]  # Actual picked quantity
    )
```

### 3. Main Orchestrator (`main.py`)

**Before**:
```python
elif op == "TORECREATE":
    ok, code, text = self._mark_to_recreate(to_num, to_item)  # Only marked, no LT11 - WRONG
```

**After**:
```python
elif op == "TORECREATE":
    # TORECREATE: Confirm with actual picked quantity (not zero)
    # This properly records what was picked before Loop2/Loop3 adjustments
    ok, code, text = self._lt11_post_with_diff(to_num, to_item, p, o)  # Actual confirmation - CORRECT
```

### 4. LT11 Service Documentation (`src/services/lt11.py`)

Updated function docstrings to reflect new behavior:

```python
def confirm_with_diff(to_number: str, to_item: str, warehouse: str, picked_qty: float) -> dict:
    """
    POSTWITHDIF/TORECREATE: Difference confirmation for any quantity mismatch
    - Used when picked < ordered (POSTWITHDIF)
    - Used when picked > ordered (TORECREATE)
    Following VBA script: Set difference indicator, Actual Qty = picked quantity
    """
```

```python
def confirm_zero(to_number: str, to_item: str, warehouse: str) -> dict:
    """
    DEPRECATED: Previously used for TORECREATE cases
    Now TORECREATE uses confirm_with_diff with actual picked quantity
    This function kept for backward compatibility only
    """
```

## Business Logic Flow

The complete workflow for TORECREATE cases (picked > ordered) is now:

1. **Loop1 - LT11 Confirmation**:
   - Detect: `picked > ordered` (e.g., 10 > 0.5)
   - Action: Call LT11 with difference indicator, confirm with picked quantity (10)
   - Mark: Set `to_recreate=True` for Loop2/Loop3 processing
   - Result: Original TO confirmed with actual picked quantity

2. **Loop2 - OB Adjustment**:
   - Update OB delivery note with actual picked quantity
   - Ensure inventory records reflect reality

3. **Loop3 - New TO Creation**:
   - Create new TO from adjusted OB
   - New TO will have correct quantities matching picked amount
   - Confirm new TO

## Testing Results

### Test Run with Article 1330354

**Input**:
```csv
TO,TO item,Article,Ordered,Picked
2611990,3,1330354,0.5,10
```

**Before Fix**:
- Loop1: Item skipped or confirmed with 0
- No actual quantity recorded in SAP

**After Fix**:
- Loop1: Item processed with LT11 difference confirmation (quantity=10)
- Loop2: OB adjusted to 10 LB
- Loop3: New TO created and confirmed with 10 LB
- Complete audit trail of actual quantities

## Benefits

1. **Accurate Inventory**: SAP records reflect actual picked quantities
2. **Complete Audit Trail**: All quantity changes are properly logged
3. **Proper Workflow**: Each loop performs its intended function
4. **No Data Loss**: Picked quantities are never discarded or set to 0

## Related Files

- `src/rules/decision_model.py` - Decision logic for operation types
- `src/orchestrators/loop1_confirm.py` - Loop1 orchestrator
- `main.py` - Main orchestrator
- `src/services/lt11.py` - LT11 SAP service functions

## Date

October 17, 2025

