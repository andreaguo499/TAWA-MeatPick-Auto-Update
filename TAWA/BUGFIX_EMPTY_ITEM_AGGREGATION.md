# Bug Fix: Don't Aggregate Rows with Empty Item Column

## Date: 2025-10-16

## Problem Identified

The aggregation logic in Loop2 was **incorrectly grouping all rows with empty Item values together** under the same OB, causing different articles to be merged into one row.

### Example of Wrong Behavior

**Before (WRONG)**:
```
Input CSV:
OB        | Item | Article | Picked
----------|------|---------|--------
801312131 |      | 1320070 | 69.3
801312131 |      | 1320071 | 120.0
801312131 |      | 1320072 | 45.5

After Aggregation (WRONG):
OB        | Item | Article | Picked
----------|------|---------|--------
801312131 |      | 1320070 | 234.8  ❌ All articles merged!
```

**After Fix (CORRECT)**:
```
Input CSV:
OB        | Item | Article | Picked
----------|------|---------|--------
801312131 |      | 1320070 | 69.3
801312131 |      | 1320071 | 120.0
801312131 |      | 1320072 | 45.5

After Aggregation (CORRECT):
OB        | Item | Article | Picked
----------|------|---------|--------
801312131 |      | 1320070 | 69.3   ✅ Separate rows!
801312131 |      | 1320071 | 120.0  ✅ Separate rows!
801312131 |      | 1320072 | 45.5   ✅ Separate rows!
```

## Root Cause

The aggregation key was created using only `OB + Item`:

```python
# WRONG - All empty Items get grouped together
df["OBItemKey"] = df[COL_OB].astype(str) + df[COL_ITEM].astype(str)
```

When Item is empty (""), all rows with the same OB would have the same key:
- `"801312131" + "" = "801312131"`
- `"801312131" + "" = "801312131"` (same!)
- `"801312131" + "" = "801312131"` (same!)

## Solution

Create a smart aggregation key that uses **Article** when Item is empty:

```python
def create_agg_key(row):
    ob = str(row[COL_OB]).strip()
    item = str(row[COL_ITEM]).strip()
    article = str(row.get("Article", "")).strip()
    
    if not item:  # Item is empty - use Article to keep rows separate
        return f"{ob}_ARTICLE_{article}"
    else:  # Item has value - use Item for aggregation
        return f"{ob}_ITEM_{item}"
```

Now each row gets a unique key:
- Row 1: `"801312131_ARTICLE_1320070"`
- Row 2: `"801312131_ARTICLE_1320071"` (different!)
- Row 3: `"801312131_ARTICLE_1320072"` (different!)

## Changes Made

### 1. Fixed `main.py` (Lines 691-705)

**Before**:
```python
df["OBItemKey"] = df[COL_OB].astype(str) + df[COL_ITEM].astype(str)
```

**After**:
```python
def create_agg_key(row):
    ob = str(row[COL_OB]).strip()
    item = str(row[COL_ITEM]).strip()
    article = str(row.get("Article", "")).strip()
    
    if not item:  # Item is empty - use Article to keep rows separate
        return f"{ob}_ARTICLE_{article}"
    else:  # Item has value - use Item for aggregation
        return f"{ob}_ITEM_{item}"

df["OBItemKey"] = df.apply(create_agg_key, axis=1)
```

### 2. Fixed `src/orchestrator_legacy/postprocess_csv.py` (Lines 152-198)

**Before**:
```python
summary = df.groupby(['OB', 'Item'], as_index=False).agg({...})
```

**After**:
```python
def create_agg_key(row):
    ob = str(row['OB']).strip()
    item = str(row['Item']).strip()
    article = str(row.get('Article', '')).strip()
    
    if not item:  # Item is empty - use Article to keep rows separate
        return f"{ob}_ARTICLE_{article}"
    else:  # Item has value - use Item for aggregation
        return f"{ob}_ITEM_{item}"

df['AggKey'] = df.apply(create_agg_key, axis=1)
summary = df.groupby(['AggKey'], as_index=False).agg({
    'OB': 'first',
    'Item': 'first',  # Preserve Item column
    ...
})
summary = summary.drop(columns=['AggKey'], errors='ignore')
```

### 3. Fixed Notebook Cell 12 (`notebooks/tawa_orchestrator_debug copy.ipynb`)

Applied the same fix to the notebook's Loop2 aggregation logic.

## Aggregation Rules After Fix

| Item Value | Aggregation Key | Behavior |
|------------|----------------|----------|
| Empty ""   | `OB_ARTICLE_{article}` | Each article stays separate |
| Has value "10" | `OB_ITEM_10` | Rows with same OB+Item aggregate |
| Has value "20" | `OB_ITEM_20` | Rows with same OB+Item aggregate |

## Example Scenarios

### Scenario 1: Mixed Empty and Non-Empty Items

**Input**:
```
OB        | Item | Article | Picked
----------|------|---------|--------
801312131 |      | 1320070 | 69.3
801312131 |      | 1320071 | 120.0
801312131 | 10   | 1320072 | 45.5
801312131 | 10   | 1320072 | 30.2
```

**After Aggregation**:
```
OB        | Item | Article | Picked | Notes
----------|------|---------|--------|------------------------
801312131 |      | 1320070 | 69.3   | Kept separate (empty Item)
801312131 |      | 1320071 | 120.0  | Kept separate (empty Item)
801312131 | 10   | 1320072 | 75.7   | Aggregated (same OB+Item)
```

### Scenario 2: All Empty Items

**Input**:
```
OB        | Item | Article | Picked
----------|------|---------|--------
801312131 |      | 1320070 | 50.0
801312131 |      | 1320070 | 30.0
801312131 |      | 1320071 | 100.0
```

**After Aggregation**:
```
OB        | Item | Article | Picked | Notes
----------|------|---------|--------|------------------------
801312131 |      | 1320070 | 80.0   | Same Article aggregated
801312131 |      | 1320071 | 100.0  | Different Article separate
```

## Testing

To verify the fix:

```bash
# Run with test data containing empty Item values
python run_tawa.py --mode full --dry-run

# Check that rows with empty Item but different Article remain separate
# Look for log output showing preserved row counts
```

## Impact

✅ **Preserves data integrity** - Each article is processed separately  
✅ **Prevents over-aggregation** - Empty Item rows don't get merged incorrectly  
✅ **Maintains correct VL02N updates** - Each article gets its own operation  

## Files Modified

1. `main.py` (Lines 691-705)
2. `src/orchestrator_legacy/postprocess_csv.py` (Lines 152-198)
3. `notebooks/tawa_orchestrator_debug copy.ipynb` (Cell 12)
4. `BUGFIX_EMPTY_ITEM_AGGREGATION.md` (NEW) - This file

## Related Documentation

- `data/inbox/README_CSV_COLUMNS.md` - CSV column reference
- `TO_ITEM_FILLING_POLICY.md` - TO item filling policy

