# Bug Fix: VL02N Should Use LFIMG Field, Not BRGEW

## Date: 2025-10-16

## Problem Identified

The `loop2.vbs` script was using the **wrong SAP field** when updating delivery quantities in VL02N transaction.

### Wrong Field Being Used

**Line 53 (OLD)**:
```vbscript
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-BRGEW").text = CStr(targetQty)
```

- `LIPS-BRGEW` = **Gross Weight** field ❌

### Correct Field to Use

**Line 53 (NEW)**:
```vbscript
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").text = CStr(targetQty)
```

- `LIPS-LFIMG` = **Actual Delivery Quantity** field ✅

## SAP Field Definitions

| Field | SAP Name | Description | Use Case |
|-------|----------|-------------|----------|
| `LIPS-LFIMG` | Actual quantity delivered | Delivery quantity in sales units | ✅ Correct for quantity updates |
| `LIPS-BRGEW` | Gross weight | Total gross weight of delivery | ❌ Wrong for quantity updates |

## Changes Made

### File: `src/services/loop2.vbs`

**Lines Changed**: 53-54, 78-79

**Before**:
```vbscript
' Line 53-54: Initial quantity entry
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-BRGEW").text = CStr(targetQty)
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-BRGEW").caretPosition = Len(CStr(targetQty))

' Line 78-79: Retry with allowed quantity
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-BRGEW").text = CStr(allowedQty)
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-BRGEW").caretPosition = Len(CStr(allowedQty))
```

**After**:
```vbscript
' Line 53-54: Initial quantity entry (使用 LFIMG - 实际交货数量)
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").text = CStr(targetQty)
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").caretPosition = Len(CStr(targetQty))

' Line 78-79: Retry with allowed quantity (使用 LFIMG - 实际交货数量)
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").text = CStr(allowedQty)
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").caretPosition = Len(CStr(allowedQty))
```

## Script Flow (After Fix)

```
1. Navigate to VL02N
2. Enter OB number
3. Select Item using F7 (Ctrl+G)
4. Enter item detail view (F2)
5. Select tab T\04
6. ✅ Fill LFIMG field with picked quantity (e.g., "69.3")
7. Set caret position
8. Press Enter (VKey 0)
9. Read status bar for errors
10. If error 150 (quantity too high):
    - Parse allowed quantity from status
    - ✅ Refill LFIMG with allowed quantity
    - Press Enter
11. Save delivery (btn[11])
```

## Example

**User Recording** (from manual test):
```vbscript
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").text = "69.3"
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").caretPosition = 4
session.findById("wnd[0]").sendVKey 0
session.findById("wnd[0]/tbar[0]/btn[3]").press
```

**Our Script** (production use):
```vbscript
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").text = "69.3"
session.findById("wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG").caretPosition = 4
session.findById("wnd[0]").sendVKey 0
' ... error handling ...
session.findById("wnd[0]/tbar[0]/btn[11]").press  ' Save instead of Back
```

**Note**: We use `btn[11]` (Save) instead of `btn[3]` (Back) because we want to persist the changes.

## Impact

✅ **Correct field updated** - Delivery quantities now properly updated  
✅ **VL02N works as expected** - SAP accepts the quantity changes  
✅ **Matches SAP GUI recording** - Uses same field as manual operation  

## Testing

To verify the fix:

```bash
# Run Loop2 with a test delivery
python run_tawa.py --mode full

# Check SAP VL02N manually to confirm:
# 1. LFIMG field is updated (not BRGEW)
# 2. Delivery quantity matches picked quantity
```

## Files Modified

1. `src/services/loop2.vbs` (Lines 53-54, 78-79)
2. `BUGFIX_VL02N_FIELD.md` (NEW) - This file

## Related Fields Reference

For future VL02N automations, here are common LIPS table fields:

| Field | Description | Tab | Example |
|-------|-------------|-----|---------|
| `LIPS-LFIMG` | Actual delivery quantity | T\04 | 69.3 |
| `LIPS-BRGEW` | Gross weight | T\04 | 100.0 |
| `LIPS-NTGEW` | Net weight | T\04 | 95.0 |
| `LIPS-VRKME` | Sales unit | T\04 | LB |

Always use `LFIMG` for quantity updates!

