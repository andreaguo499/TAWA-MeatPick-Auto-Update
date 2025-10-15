# LT12 TO Item Query Integration

## Overview

This document describes the SAP LT12 TO item query functionality that has been integrated into the TAWA orchestrator main.py.

## Purpose

Before Loop1 executes, the system automatically queries SAP LT12 to fill in the "TO item" column in the CSV file. This ensures that all TO items have their correct item numbers from SAP before processing begins.

## Integration Points

### 1. Location in Code

The LT12 query functions are located in `src/orchestrators/main.py`:

- **`query_lt12_items(session, to_number, lgnum)`**: Queries SAP LT12 for a specific TO
- **`fill_to_items_from_sap(csv_path, config)`**: Main function that processes the CSV file

### 2. Execution Flow

```
Excel Conversion → CSV Generation → LT12 Query (PRE-LOOP1) → Loop1 → Loop2 → Loop3
                                    ↑
                                    Fill TO items from SAP
```

### 3. When It Runs

The LT12 query runs automatically when:
- You execute `python -m orchestrators.main` with `--run loop1` or `--run all`
- The input file is a CSV file (ends with `.csv`)
- Not in dry-run mode

## How It Works

### Dynamic Table Reading

The implementation uses **dynamic table reading** instead of fixed row coordinates:

- **Row increment**: SAP LT12 table rows increment by 3 (indices: 0, 3, 6, 9, ...)
- **Adaptive**: Works with any number of TO items (4, 10, 50+, etc.)
- **F2 navigation**: Enters each row with F2 to read TO item details
- **Error handling**: Continues on errors, stops after 3 consecutive failures

### Process Steps

1. **Load CSV**: Read the CSV file with TO and Article columns
2. **Connect to SAP**: Get active SAP GUI session
3. **Process each TO**:
   - Enter LT12 transaction
   - Fill TO number and warehouse (LGNUM)
   - Execute query
   - Loop through table rows dynamically
   - For each row: F2 → Read Article and TO item → Back
4. **Match and Update**: Match SAP results with CSV by TO and Article
5. **Save CSV**: Write updated TO items back to CSV

## Configuration

The function uses configuration from `config.yml`:

- **warehouse_default**: Warehouse number (default: "SC1")
- **guards.dry_run**: Skip LT12 query if true

## Usage Examples

### Standard Usage

```bash
python -m orchestrators.main --input data/inbox/OCR_for_Picking_New.csv
```

### With Specific Environment

```bash
python -m orchestrators.main --input data/inbox/OCR_for_Picking_New.csv --env ECQ
```

### Dry Run (Skip LT12 Query)

```bash
python -m orchestrators.main --input data/inbox/OCR_for_Picking_New.csv --dry-run
```

## Input/Output

### Input CSV Format

Required columns:
- **TO**: Transfer Order number (e.g., "2611988")
- **Article**: Material/Article number (e.g., "1330055")
- **TO item**: Can be empty (will be filled)

### Output

The same CSV file with "TO item" column populated:

```csv
TO,Article,TO item
2611988,1330055,1
2611988,1330056,2
2611988,1330354,3
```

## Error Handling

- **No SAP session**: Warning message, continues without filling
- **TO not found in SAP**: Warning for that TO, continues with others
- **Article mismatch**: Warning for unmatched articles
- **Dry-run mode**: Skips LT12 query entirely

## Benefits

1. ✅ **Automatic**: No manual TO item input needed
2. ✅ **Accurate**: Reads directly from SAP system
3. ✅ **Flexible**: Adapts to any number of TO items
4. ✅ **Reliable**: Uses F2 navigation as specified
5. ✅ **Maintainable**: Pure Python, no VBS changes needed

## Technical Notes

### SAP GUI Table Structure

LT12 uses a special table control where:
- Material field ID: `wnd[0]/usr/sub:SAPML03T:0113/ctxtLTAP-MATNR[row,5]`
- Row indices: 0, 3, 6, 9, 12, ... (increment by 3)
- Detail view TO item field: `wnd[0]/usr/txtLTAP-TAPOS`

### Dependencies

- `win32com.client`: For SAP GUI COM automation
- `pandas`: For CSV file manipulation
- `services.sap_session`: TAWA's SAP session management

## Troubleshooting

### Issue: No items found in SAP

**Cause**: TO might not exist or already processed
**Solution**: Verify TO exists in SAP LT12 manually

### Issue: Article mismatch

**Cause**: Article numbers in CSV don't match SAP
**Solution**: Check OCR quality or manual corrections

### Issue: SAP session error

**Cause**: SAP GUI not running or scripting disabled
**Solution**: Ensure SAP GUI is logged in and scripting is enabled

## Future Enhancements

Possible improvements:
- [ ] Batch mode for multiple TOs
- [ ] Parallel processing for large datasets
- [ ] Cache results to avoid duplicate queries
- [ ] Retry mechanism for transient errors

---

**Last Updated**: 2025-01-09
**Author**: TAWA Development Team







