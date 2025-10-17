# Data Aggregation Rules

## ⚠️ CRITICAL RULE: Don't Aggregate Rows with Empty Item Column

### The Problem

When the **Item** column is empty, rows should **NOT** be aggregated together, even if they have the same OB number.

**Why?** Because when Item is empty, each row represents a different **Article** (material), and aggregating them would merge different products into one row!

---

## Aggregation Logic

### Smart Aggregation Key

```python
def create_agg_key(row):
    ob = str(row[COL_OB]).strip()
    item = str(row[COL_ITEM]).strip()
    article = str(row.get("Article", "")).strip()
    
    if not item:  # Item is empty - DON'T aggregate
        return f"{ob}_ARTICLE_{article}"  # Each article stays separate
    else:  # Item has value - aggregate normally
        return f"{ob}_ITEM_{item}"
```

### Rules

| Item Value | Aggregation Key | Behavior |
|------------|----------------|----------|
| Empty `""` | `OB_ARTICLE_{article}` | ✅ Each article is separate (NO aggregation) |
| Has value `"10"` | `OB_ITEM_10` | ✅ Rows with same OB+Item are aggregated |
| Has value `"20"` | `OB_ITEM_20` | ✅ Rows with same OB+Item are aggregated |

---

## Examples

### Example 1: Empty Item Rows (DON'T Aggregate)

**Input**:
```
OB        | Item | Article | Picked | Transfer Order Number | Transfer order item
----------|------|---------|--------|-----------------------|--------------------
801313038 |      | 1320070 | 69.3   | 2612000               | 4
801313038 |      | 1320071 | 120.0  | 2612000               | 2
801313038 |      | 1320072 | 45.5   | 2612000               | 10
```

**After Aggregation** (✅ CORRECT - Rows stay separate):
```
OB        | Item | Article | Picked | Transfer Order Number | Transfer order item
----------|------|---------|--------|-----------------------|--------------------
801313038 |      | 1320070 | 69.3   | 2612000               | 4    ✅ Separate!
801313038 |      | 1320071 | 120.0  | 2612000               | 2    ✅ Separate!
801313038 |      | 1320072 | 45.5   | 2612000               | 10   ✅ Separate!
```

**Keys Used**:
- Row 1: `801313038_ARTICLE_1320070`
- Row 2: `801313038_ARTICLE_1320071` (different!)
- Row 3: `801313038_ARTICLE_1320072` (different!)

---

### Example 2: Filled Item Rows (DO Aggregate)

**Input**:
```
OB        | Item | Article | Picked | Transfer Order Number | Transfer order item
----------|------|---------|--------|-----------------------|--------------------
801313038 | 10   | 1320070 | 50.0   | 2612053               | 1
801313038 | 10   | 1320070 | 30.0   | 2612053               | 1
801313038 | 20   | 1320071 | 100.0  | 2612053               | 2
```

**After Aggregation** (✅ CORRECT - Same Item aggregated):
```
OB        | Item | Article | Picked | Transfer Order Number | Transfer order item
----------|------|---------|--------|-----------------------|--------------------
801313038 | 10   | 1320070 | 80.0   | 2612053               | 1    ✅ Aggregated!
801313038 | 20   | 1320071 | 100.0  | 2612053               | 2    ✅ Separate (different Item)
```

**Keys Used**:
- Row 1 & 2: `801313038_ITEM_10` (same key - aggregated!)
- Row 3: `801313038_ITEM_20` (different key)

---

### Example 3: Mixed (Empty and Filled Items)

**Input**:
```
OB        | Item | Article | Picked | Transfer Order Number | Transfer order item
----------|------|---------|--------|-----------------------|--------------------
801313038 |      | 1320070 | 69.3   | 2612000               | 4
801313038 |      | 1320071 | 120.0  | 2612000               | 2
801313038 | 10   | 1320072 | 45.5   | 2612053               | 1
801313038 | 10   | 1320072 | 30.2   | 2612053               | 1
```

**After Aggregation**:
```
OB        | Item | Article | Picked | Transfer Order Number | Transfer order item
----------|------|---------|--------|-----------------------|--------------------
801313038 |      | 1320070 | 69.3   | 2612000               | 4    ✅ Empty Item - separate
801313038 |      | 1320071 | 120.0  | 2612000               | 2    ✅ Empty Item - separate
801313038 | 10   | 1320072 | 75.7   | 2612053               | 1    ✅ Same Item - aggregated
```

---

## Preserved Columns During Aggregation

When aggregation occurs, these columns are preserved from the **first row** of the group:

| Column | Aggregation Method | Notes |
|--------|-------------------|-------|
| Page Number | `'first'` | Keep first row's value |
| TO | `'first'` | Keep first row's value |
| TO item | `'first'` | Keep first row's value |
| OB | `'first'` | Keep first row's value |
| **Item** | `'first'` | ✅ **Preserved - never changed!** |
| Ship To | `'first'` | Keep first row's value |
| Article | `'first'` | Keep first row's value |
| UOM | `'first'` | Keep first row's value |
| Ordered | `'sum'` | ⚠️ Summed across group |
| **Picked** | `'sum'` | ⚠️ Summed across group |
| Operation | Custom | TORECREATE if any, else first |
| Dif | `'sum'` | ⚠️ Summed across group |
| **Transfer Order Number** | `'first'` | ✅ **Preserved - never changed!** |
| **Transfer order item** | `'first'` | ✅ **Preserved - never changed!** |

---

## Implementation

### 1. `main.py` (Loop2 Aggregation)

```python
# Lines 687-702
def create_agg_key(row):
    ob = str(row[COL_OB]).strip()
    item = str(row[COL_ITEM]).strip()
    article = str(row.get("Article", "")).strip()
    
    if not item:  # Item is empty - DON'T aggregate
        return f"{ob}_ARTICLE_{article}"
    else:  # Item has value - aggregate normally
        return f"{ob}_ITEM_{item}"

df["OBItemKey"] = df.apply(create_agg_key, axis=1)
```

### 2. `src/orchestrator_legacy/postprocess_csv.py` (Summary)

```python
# Lines 155-165
def create_agg_key(row):
    ob = str(row['OB']).strip()
    item = str(row['Item']).strip()
    article = str(row.get('Article', '')).strip()
    
    if not item:  # Item is empty - use Article to keep rows separate
        return f"{ob}_ARTICLE_{article}"
    else:  # Item has value - use Item for aggregation
        return f"{ob}_ITEM_{item}"

df['AggKey'] = df.apply(create_agg_key, axis=1)

# Lines 180-195 - Preserve Transfer Order columns
summary = df.groupby(['AggKey'], as_index=False).agg({
    'Item': 'first',  # ✅ Preserved
    'Transfer Order Number': 'first',  # ✅ Preserved
    'Transfer order item': 'first',  # ✅ Preserved
    ...
})
```

### 3. `notebooks/tawa_orchestrator_debug copy.ipynb` (Cell 12)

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

---

## Why This Matters

### Scenario: Loop1 Fills Item Column

After Loop1, some rows have Item filled (from LT21), some don't:

```
Before Loop1:
OB        | Item | Article | Operation
----------|------|---------|----------
801313038 |      | 1320070 | POST
801313038 |      | 1320071 | TORECREATE

After Loop1:
OB        | Item | Article | Operation
----------|------|---------|----------
801313038 | 10   | 1320070 | POST       ← Item filled by LT21
801313038 |      | 1320071 | TORECREATE ← Item still empty (NO_STOCK)
```

**Without Smart Aggregation** (❌ WRONG):
```
After Loop2 Aggregation (WRONG):
OB        | Item | Article | Picked
----------|------|---------|--------
801313038 | 10   | 1320070 | 189.3  ❌ Merged everything!
```

**With Smart Aggregation** (✅ CORRECT):
```
After Loop2 Aggregation (CORRECT):
OB        | Item | Article | Picked
----------|------|---------|--------
801313038 | 10   | 1320070 | 69.3   ✅ Separate (has Item)
801313038 |      | 1320071 | 120.0  ✅ Separate (empty Item)
```

---

## Testing

### Verify Correct Behavior

```python
import pandas as pd

df = pd.read_csv("data/inbox/OCR_for_Picking_New.csv")

# Check 1: Count rows with empty Item
empty_items = (df['Item'].str.strip() == '').sum()
print(f"Rows with empty Item: {empty_items}")

# Check 2: These rows should have different Articles
empty_item_rows = df[df['Item'].str.strip() == '']
print("\nRows with empty Item:")
print(empty_item_rows[['OB', 'Item', 'Article', 'Picked']])

# Check 3: Verify they weren't aggregated
print(f"\nTotal unique Articles with empty Item: {empty_item_rows['Article'].nunique()}")
print(f"Total rows with empty Item: {len(empty_item_rows)}")
print("These should be equal (no aggregation occurred)")
```

---

## Summary

### ✅ DO:
1. ✅ Use Article to create unique keys when Item is empty
2. ✅ Keep rows with empty Item separate (no aggregation)
3. ✅ Preserve Item column value during aggregation
4. ✅ Preserve Transfer Order Number and Transfer order item columns

### ❌ DON'T:
1. ❌ Aggregate rows with empty Item together
2. ❌ Change Item column value during aggregation
3. ❌ Use only OB for aggregation key
4. ❌ Modify Transfer Order columns during aggregation

---

## Files Implementing This Rule

1. `main.py` (Lines 687-702) - Loop2 aggregation
2. `src/orchestrator_legacy/postprocess_csv.py` (Lines 152-198) - Summary aggregation
3. `notebooks/tawa_orchestrator_debug copy.ipynb` (Cell 12) - Notebook aggregation
4. `AGGREGATION_RULES.md` (This file) - Documentation

---

## Related Documentation

- `BUGFIX_EMPTY_ITEM_AGGREGATION.md` - Original bug fix details
- `FINAL_FIX_SUMMARY_20251016.md` - Complete fix summary

