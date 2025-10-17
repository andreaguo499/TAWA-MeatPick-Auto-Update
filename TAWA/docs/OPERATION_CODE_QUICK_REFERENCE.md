# Operation Code Quick Reference Guide

## 🚀 Quick Decision Table

| Picked vs Ordered | Operation Code | VL02N Required? | Next Step |
|------------------|----------------|-----------------|-----------|
| Picked = Ordered | `POST` | ❌ No | LT11 normal confirmation |
| Picked < Ordered | `POSTWITHDIF` | ❌ No | LT11 with difference indicator |
| Picked > Ordered | `TORECREATE` | ✅ **YES** | VL02N → Update Diff → LT11 zero → LT21 recreate |

---

## 📋 TORECREATE Step-by-Step Workflow

### When to Use
- **Condition**: `Picked > Ordered`
- **Common Scenario**: Order in boxes but picked in pounds
- **Example**: Ordered 100, Picked 10000

### VL02N Processing Steps

```
1. Open VL02N with OB number
   ↓
2. Navigate to item (using Item or Article)
   ↓
3. Enter LARGE quantity (e.g., 100000)
   ↓ [SAP will show popup with available inventory]
   ↓
4. Read available inventory from popup
   Example: "Only 7,184.200 available"
   ↓
5. Copy available inventory (7184.200)
   ↓
6. Paste into Picked Quantity field
   ↓
7. Press Enter to confirm
   ↓
8. Save VL02N
   ↓
9. Update Excel/CSV:
   - Picked: 7184.200 (available)
   - Diff: 2815.8 (10000 - 7184.200)
```

### After VL02N
- Proceed to **LT11** for zero confirmation
- Then use **LT21** to recreate Transfer Order

---

## 💡 Key Points to Remember

### POST (Normal)
- ✅ No VL02N required
- ✅ No difference to track
- ✅ Straight to LT11
- **Diff = 0**

### POSTWITHDIF (Short Pick)
- ✅ No VL02N required
- ✅ Difference is automatically tracked
- ✅ Straight to LT11 with difference
- **Diff = Ordered - Picked** (positive value)

### TORECREATE (Over Pick)
- ⚠️ **VL02N required first**
- ⚠️ Must check available inventory
- ⚠️ Must update Diff column manually
- **Diff = Picked - Available** (difference to adjust)
- ⚠️ Requires TO recreation after confirmation

---

## 📊 Diff Column Meaning

| Operation | Diff Value | Meaning |
|-----------|-----------|---------|
| `POST` | `0` | Exact match, no difference |
| `POSTWITHDIF` | `Positive` | Short picked: Ordered 100, Picked 75 → Diff = 25 |
| `TORECREATE` | **Special** | Initially negative, then updated to show adjustment needed |

### TORECREATE Diff Calculation

```python
# Initial (from Excel/CSV conversion)
Dif = Ordered - Picked
# Example: 100 - 10000 = -9900 (negative, indicates over-pick)

# After VL02N (updated)
Dif = Picked (original) - Available Inventory
# Example: 10000 - 7184.200 = 2815.8 (quantity to adjust)
```

---

## 🎯 Common Scenarios

### Scenario 1: Perfect Pick ✅
```
Input:  Ordered = 100, Picked = 100
Result: Operation = POST, Diff = 0
Action: LT11 normal confirmation
```

### Scenario 2: Short Pick ⚠️
```
Input:  Ordered = 100, Picked = 75
Result: Operation = POSTWITHDIF, Diff = 25
Action: LT11 with difference indicator
```

### Scenario 3: Over Pick (Unit Mismatch) 🔄
```
Input:  Ordered = 100 (boxes), Picked = 10000 (pounds)
Result: Operation = TORECREATE, Diff = -9900 (initial)

VL02N Process:
1. Enter 100000 → SAP shows "7184.200 available"
2. Update Picked to 7184.200
3. Calculate Diff = 10000 - 7184.200 = 2815.8

Final:  Operation = TORECREATE, Picked = 7184.200, Diff = 2815.8
Action: VL02N → LT11 zero confirmation → LT21 recreate TO
```

---

## 🔧 Implementation Files

| Component | File | Function |
|-----------|------|----------|
| Excel → CSV | `main.py` | `preprocess_excel_to_csv()` |
| Preprocessing | `src/orchestrator_legacy/preprocess_csv.py` | `calculate_operation_code()`, `calculate_dif_column()` |
| VL02N Logic | `src/services/vl02n.py` | `set_lfimg_and_handle_msg150()`, `update_delivery_quantity()` |

---

## ⚡ Command Reference

```bash
# Run complete workflow with operation code support
python run_tawa.py --mode full

# Run preprocessing only (includes operation code calculation)
python run_tawa.py --mode preprocess

# Run postprocessing only
python run_tawa.py --mode postprocess
```

---

## 🐛 Troubleshooting

### Issue: Operation Code is empty
**Solution**: Run preprocessing step to calculate operation codes
```bash
python run_tawa.py --mode preprocess
```

### Issue: Diff column not updated for TORECREATE
**Solution**: Ensure VL02N processing is run before LT11 confirmation

### Issue: VL02N doesn't show inventory popup
**Possible Causes**:
1. Quantity entered is not large enough
2. No inventory constraint in SAP
3. Network delay - increase wait time

---

## 📚 Full Documentation

For detailed information, see:
- [OPERATION_CODE_AND_DIFF_LOGIC.md](OPERATION_CODE_AND_DIFF_LOGIC.md) - Complete implementation guide
- [AGGREGATION_RULES.md](../AGGREGATION_RULES.md) - Data aggregation rules
- [WORKFLOW_IMPROVEMENTS.md](WORKFLOW_IMPROVEMENTS.md) - Overall workflow

---

## 📞 Quick Help

| Need Help With | See Section |
|----------------|-------------|
| Understanding operation codes | [Quick Decision Table](#-quick-decision-table) |
| TORECREATE workflow | [TORECREATE Step-by-Step](#-torecreate-step-by-step-workflow) |
| Diff calculation | [Diff Column Meaning](#-diff-column-meaning) |
| Common scenarios | [Common Scenarios](#-common-scenarios) |
| Running the system | [Command Reference](#-command-reference) |

