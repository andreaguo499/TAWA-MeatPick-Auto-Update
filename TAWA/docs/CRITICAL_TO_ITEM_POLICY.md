# 🚨 CRITICAL: TO Item Population Policy

## ⚠️ CRITICAL RULE

**TO Item MUST ONLY be populated through SAP LT12 query**

### ❌ NEVER DO THIS:
```python
# WRONG: Using sequence numbers as TO item
out["TO item"] = (df.groupby("TO", dropna=False).cumcount() + 1).astype("string")
```

### ✅ ALWAYS DO THIS:
```python
# CORRECT: Leave empty during conversion, fill from LT12 in preprocessing
out["TO item"] = ""  # Will be filled by LT12 query in preprocessing
```

---

## 📋 Why This Matters

### The Problem with Sequence Numbers

Using sequence numbers (1, 2, 3...) instead of actual SAP TO items causes:

1. **Incorrect SAP Operations**: 
   - LT11 operations fail because TO item numbers don't match SAP
   - VL02N updates target wrong items
   - LT21 operations reference incorrect items

2. **Data Integrity Issues**:
   - TO item 1 in your sequence ≠ TO item 1 in SAP
   - Articles may be associated with wrong TO items
   - Confirmation failures cascade through the system

3. **Unpredictable Behavior**:
   - SAP rejects operations with "Item not found" errors
   - Quantities get applied to wrong materials
   - Audit trail becomes unreliable

### Example of the Problem

**Scenario**: TO 2612000 has items in SAP:
```
SAP LT12 (Actual):
TO Item 2 → Article 1320070
TO Item 4 → Article 1320071
TO Item 6 → Article 1320072
```

**If you use sequence numbers** (WRONG):
```csv
TO,TO item,Article
2612000,1,1320070  ← WRONG! Should be 2
2612000,2,1320071  ← WRONG! Should be 4
2612000,3,1320072  ← WRONG! Should be 6
```

**Result**: All LT11/VL02N operations will fail or affect wrong items!

**Correct approach** (Using LT12):
```csv
TO,TO item,Article
2612000,2,1320070  ← Correct! Matches SAP
2612000,4,1320071  ← Correct! Matches SAP
2612000,6,1320072  ← Correct! Matches SAP
```

---

## ✅ Correct Implementation

### Step 1: Excel to CSV Conversion

**File**: `main.py::preprocess_excel_to_csv()`

```python
# CRITICAL: TO item must ONLY be filled by LT12 query in preprocessing
# NEVER use sequence numbers as TO item - this is incorrect!
out["TO item"] = ""  # Leave empty - will be filled by LT12 in preprocessing

# Optional: Generate row sequence for tracking purposes (separate from TO item)
out["Row Sequence"] = (df.groupby("TO", dropna=False).cumcount() + 1).astype("string")
```

**Key Points**:
- ✅ TO item is left **empty** (blank string)
- ✅ A separate `Row Sequence` column is added for tracking if needed
- ✅ Clear comments explain the policy

### Step 2: Preprocessing (LT12 Query)

**File**: `src/orchestrator_legacy/preprocess_csv.py`

**Function**: `fill_to_items_from_sap()`

```python
def fill_to_items_from_sap(csv_path: str, lgnum: str = "SC1") -> bool:
    """
    Fill TO items from SAP LT12 - THE ONLY VALID METHOD
    
    This function:
    1. Connects to SAP GUI
    2. For each unique TO number:
       - Opens LT12 (Display Transfer Order)
       - Queries the TO with warehouse number
       - Reads all items dynamically from the table
       - Extracts Article and TO item pairs
    3. Matches CSV rows by TO number and Article
    4. Fills TO item column with actual SAP values
    """
    # ... implementation ...
```

**Process**:
```
1. Load CSV with empty TO item column
   ↓
2. Connect to SAP GUI session
   ↓
3. For each unique TO:
   ├─ Open /nLT12
   ├─ Enter TO number (e.g., 2612000)
   ├─ Enter warehouse (e.g., SC1)
   ├─ Execute query
   ├─ Read table dynamically (rows: 0, 3, 6, 9...)
   ├─ For each row:
   │  ├─ Focus on material field
   │  ├─ Press F2 to enter detail
   │  ├─ Read TO item from LTAP-TAPOS field
   │  └─ Press Back to return to list
   └─ Collect (Article, TO item) pairs
   ↓
4. Match with CSV by TO and Article
   ↓
5. Fill TO item column with matched values
   ↓
6. Save updated CSV
```

---

## 🔍 Verification

### How to Verify Correct Implementation

#### Check 1: Excel to CSV Output
```python
# After running Excel to CSV conversion
df = pd.read_csv("data/inbox/OCR_for_Picking_New.csv")

# TO item should be empty
assert df['TO item'].str.strip().eq('').all(), "TO item should be empty after conversion"
print("✓ TO item correctly left empty after conversion")
```

#### Check 2: After Preprocessing
```python
# After running preprocessing with LT12 query
df = pd.read_csv("data/inbox/OCR_for_Picking_New.csv")

# TO item should be filled
assert df['TO item'].str.strip().ne('').any(), "TO item should be filled after LT12"
print("✓ TO item correctly filled from LT12")

# Check if values are not sequential
to_items = pd.to_numeric(df['TO item'], errors='coerce')
if not to_items.isna().all():
    # TO items should have gaps (e.g., 2, 4, 6 not 1, 2, 3)
    diffs = to_items.diff().dropna()
    has_gaps = (diffs != 1).any()
    if has_gaps:
        print("✓ TO items have gaps (from SAP, not sequence)")
    else:
        print("⚠ Warning: TO items are sequential - check if LT12 was used")
```

#### Check 3: Manual Verification
```bash
# Run preprocessing in verbose mode
python run_tawa.py --mode preprocess

# Look for output like:
# [OK] LT12 query for TO 2612000 returned 3 items:
#   - Article: 1320070, TO item: 2
#   - Article: 1320071, TO item: 4
#   - Article: 1320072, TO item: 6
#
# ✓ Items are NOT 1, 2, 3 (sequence)
# ✓ Items are 2, 4, 6 (from SAP)
```

---

## 🐛 Troubleshooting

### Problem: TO item column has values 1, 2, 3, 4...

**Diagnosis**: Sequence numbers were used instead of LT12

**Solution**:
1. Check `main.py::preprocess_excel_to_csv()` - TO item should be set to `""`
2. Verify preprocessing step is running LT12 query
3. Re-run the complete workflow

```bash
# Clear the CSV and regenerate
rm data/inbox/OCR_for_Picking_New.csv

# Run full workflow (will automatically use LT12)
python run_tawa.py --mode full
```

### Problem: LT11 operations fail with "Item not found"

**Diagnosis**: TO item values don't match SAP

**Cause**: Either:
- Sequence numbers were used (wrong)
- LT12 query didn't run (preprocessing skipped)

**Solution**:
```bash
# Run preprocessing to fill TO items from LT12
python run_tawa.py --mode preprocess
```

### Problem: TO item is empty even after preprocessing

**Diagnosis**: LT12 query failed or couldn't find matches

**Check**:
1. Verify SAP connection is working
2. Check if TO numbers exist in SAP
3. Verify Article numbers match between CSV and SAP
4. Review preprocessing logs for errors

---

## 📝 Code Locations

### Where TO Item is Set (Main)

| File | Function | Line | Action |
|------|----------|------|--------|
| `main.py` | `preprocess_excel_to_csv()` | 346 | Set TO item = "" (empty) |
| `src/orchestrator_legacy/preprocess_csv.py` | `fill_to_items_from_sap()` | 166-242 | Fill from LT12 query |
| `src/orchestrator_legacy/preprocess_csv.py` | `query_lt12_items()` | 27-164 | Query SAP LT12 |

### Where TO Item is Used

| File | Function | Usage |
|------|----------|-------|
| `src/services/lt11.py` | `_open_lt11_item()` | Opens LT11 with specific TO item |
| `src/services/vl02n.py` | `locate_item()` | Locates item in VL02N |
| `main.py` | `run_loop1_confirm()` | LT11 confirmation |

---

## ⚙️ Configuration

### Preprocessing Configuration

In `run_tawa.py`:
```python
# Preprocessing includes LT12 query by default
preprocess_csv(
    csv_path=input_file,
    lgnum=lgnum,
    fill_to_items=True,  # ✓ Must be True to use LT12
    calc_dif=True
)
```

### Disabling LT12 (NOT RECOMMENDED)

If you need to skip LT12 query (e.g., for testing):
```python
# WARNING: This will leave TO item empty!
preprocess_csv(
    csv_path=input_file,
    lgnum=lgnum,
    fill_to_items=False,  # ✗ Skip LT12 - TO item will be empty
    calc_dif=True
)
```

**Note**: Only disable LT12 if:
- You're testing other features
- TO items are already correctly filled
- You understand the consequences

---

## 🔗 Related Documentation

- [LT12_INTEGRATION.md](LT12_INTEGRATION.md) - LT12 query implementation details
- [WORKFLOW_IMPROVEMENTS.md](WORKFLOW_IMPROVEMENTS.md) - Overall workflow
- [CRITICAL_TO_ITEM_POLICY.md](CRITICAL_TO_ITEM_POLICY.md) - This document

---

## ✅ Compliance Checklist

### For Developers

When modifying code:
- [ ] Never use sequence numbers as TO item
- [ ] Always set TO item = "" in conversion step
- [ ] Always use LT12 query in preprocessing
- [ ] Add comments explaining the policy
- [ ] Test with actual SAP data

### For Users

When running the system:
- [ ] Always run preprocessing before Loop1
- [ ] Verify TO item is filled before processing
- [ ] Check logs for LT12 query success
- [ ] Report any TO item = 1, 2, 3... patterns

---

## 📅 Version History

| Date | Version | Change |
|------|---------|--------|
| 2025-10-17 | 1.1 | Fixed main.py to use empty string instead of sequence |
| 2025-10-17 | 1.0 | Initial documentation of TO item policy |

---

## 🚨 REMEMBER

### The Golden Rule:
**TO Item = SAP Truth, NOT Sequence Numbers**

### The Only Valid Method:
**LT12 Query → Match by Article → Fill TO Item**

### Never, Ever:
**DO NOT use `groupby().cumcount()` for TO item**

---

**If in doubt, always use LT12!** 🎯

