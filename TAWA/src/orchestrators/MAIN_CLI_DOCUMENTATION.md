# TAWA Orchestrator Main CLI Interface

This document describes the rewritten `orchestrators/main.py` file, which provides a comprehensive CLI interface for running the three orchestrator loops.

## Overview

The main.py file has been completely rewritten to provide:

- **Command-line argument parsing** with argparse
- **Configuration merging** from CLI overrides
- **Orchestrator execution** based on --run parameter
- **Report generation** (HTML plan and auth request)
- **Environment isolation** for ECQ/PRD
- **Comprehensive error handling and logging**

## CLI Arguments

### Required Arguments
None - all arguments have defaults

### Optional Arguments

#### `--env ECQ|PRD`
- **Default**: ECQ
- **Description**: Environment selection
- **Effect**: 
  - Sets environment-specific paths (logs/ecq_*, logs/prd_*)
  - Isolates checkpoints and reports by environment
  - Overrides config.yml env setting

#### `--dry-run`
- **Type**: Flag (no value needed)
- **Default**: False (uses config.yml guards.dry_run)
- **Description**: Enable dry run mode
- **Effect**: 
  - Prevents actual SAP calls
  - Uses simulated responses
  - Overrides config.yml guards.dry_run setting

#### `--input <path>`
- **Default**: From config.excel.input_path
- **Description**: Input Excel file path
- **Effect**: 
  - Overrides config.yml excel.input_path setting
  - Used for loop1 and all modes

#### `--run loop1|loop2|loop3|all`
- **Default**: all
- **Description**: Which orchestrator loop(s) to run
- **Effect**:
  - `loop1`: Run only LT11 逐行确认
  - `loop2`: Run only LT21→VL02N 改 DN 数量
  - `loop3`: Run only LT03→LT23→LT11 批确认
  - `all`: Run all three loops in sequence

## Usage Examples

### Basic Usage
```bash
# Use default configuration
python -m orchestrators.main

# Run in dry-run mode
python -m orchestrators.main --dry-run

# Run only loop1
python -m orchestrators.main --run loop1

# Use specific input file
python -m orchestrators.main --input data/test.xlsx
```

### Environment-Specific Usage
```bash
# Production environment
python -m orchestrators.main --env PRD

# Production with dry-run
python -m orchestrators.main --env PRD --dry-run

# Production with specific input
python -m orchestrators.main --env PRD --input data/prod_data.xlsx
```

### Advanced Usage
```bash
# Run all loops in dry-run mode
python -m orchestrators.main --run all --dry-run

# Run only loop2 in production
python -m orchestrators.main --env PRD --run loop2

# Run loop1 with custom input in dry-run
python -m orchestrators.main --run loop1 --input data/custom.xlsx --dry-run
```

## Configuration Merging

The system loads configuration in the following order:

1. **Base Configuration**: `config/config.yml` + `config/column_map.yml`
2. **CLI Overrides**: Command-line arguments override config values
3. **Environment Isolation**: Environment-specific paths are applied

### Environment-Specific Paths

| Environment | Log File | Checkpoint File | Reports Directory |
|-------------|----------|-----------------|-------------------|
| ECQ | `D:/File/AI/TAWA/logs/ecq_run_log_backup.csv` | `state/ecq_checkpoints.json` | `reports/ecq/` |
| PRD | `logs/prd_run_log.csv` | `state/prd_checkpoints.json` | `reports/prd/` |

## Execution Flow

### 1. Configuration Loading
- Load `config/config.yml` and `config/column_map.yml`
- Apply CLI argument overrides
- Apply environment-specific path isolation
- Print effective configuration to console

### 2. Data Loading (if needed)
- Only loads data for `--run loop1` or `--run all`
- Uses `utils.io.read_input_df()` and `utils.io.rename_columns()`
- Validates data exists and is not empty

### 3. Orchestrator Execution
- Runs orchestrators based on `--run` parameter
- Each orchestrator returns a summary dict
- Prints individual loop summaries to console

### 4. Report Generation
- **Plan Report**: `reports/plan_YYYYMMDD.html`
  - If `--run=loop1`: Includes decision analysis columns
  - If `--run=all`: Standard data analysis
- **Auth Request Report**: `reports/auth_request.txt`
  - Generated only if high-risk errors found
  - Appends to existing file if it exists

### 5. Final Summary
- Aggregates all loop summaries
- Prints total operations, success, failed, skipped counts
- Shows exception distribution

## Output Files

### Log Files
- **Run Log**: `logs/{env}_run_log.csv` - Detailed execution log
- **Status JSON**: `reports/{env}_sap_status.json` - SAP status information

### Checkpoint Files
- **Checkpoints**: `state/{env}_checkpoints.json` - Idempotency tracking

### Report Files
- **Plan HTML**: `reports/plan_YYYYMMDD.html` - Execution plan visualization
- **Auth Request**: `reports/auth_request.txt` - Permission request template

## Error Handling

### High-Risk Error Codes
The system monitors for these error codes:
- `AUTH_NOT_AUTHORIZED`: SAP permission errors
- `UI_CONTROL_NOT_FOUND`: SAP UI control errors
- `SYSTEM_ERROR`: General system errors

### Error Response
- High-risk errors trigger auth request report generation
- All errors are logged to run_log.csv
- Error counts are included in summaries

## Console Output

### Configuration Display
```
============================================================
TAWA Orchestrator Effective Configuration
============================================================
Environment: ECQ
Dry Run Mode: True
Input File: data/test.xlsx
Warehouse Default: SC1
T-Code Confirm: LT11
Run Mode: all
Run Log: D:/File/AI/TAWA/logs/ecq_run_log_backup.csv
Status JSON: reports/ecq_sap_status.json
Checkpoint File: state/ecq_checkpoints.json
Reports Directory: reports/ecq/
Command Line Overrides: dry_run=true
============================================================
```

### Loop Summaries
```
[LOOP1 SUMMARY]
  Total: 10
  Success: 8
  Failed: 1
  Skipped: 1
  Exceptions: {'AUTH_NOT_AUTHORIZED': 1}
```

### Final Summary
```
============================================================
FINAL SUMMARY
============================================================
Total Operations: 25
Successful: 20
Failed: 3
Skipped: 2
Exceptions: {'AUTH_NOT_AUTHORIZED': 2, 'UI_CONTROL_NOT_FOUND': 1}
```

## Integration with Orchestrators

The main.py file integrates with the three orchestrator modules:

- `orchestrators.loop1_confirm.run_loop1_confirm()`
- `orchestrators.loop2_adjust_dn.run_loop2_adjust_dn()`
- `orchestrators.loop3_create_confirm_to.run_loop3_create_confirm_to()`

Each orchestrator:
- Accepts optional `dataframe` and `config` parameters
- Returns a summary dict with `{total, success, failed, skipped, exceptions_by_code}`
- Handles its own checkpoint management
- Writes to the appropriate log files

## Testing

A test script `test_main.py` is provided to verify CLI functionality:

```bash
python orchestrators/test_main.py
```

This will test various CLI argument combinations and verify the interface works correctly.

## Dependencies

- `argparse` - Command-line argument parsing
- `pathlib` - File path handling
- `datetime` - Timestamp generation
- `utils.io` - Configuration and data loading
- `reports.build_plan` - HTML report generation
- `orchestrators.loop*` - Individual orchestrator modules

## Notes

1. **No SAP Details**: As requested, no SAP-specific implementation details are in main.py
2. **No Excel Operations**: All Excel operations are delegated to `utils.io`
3. **Environment Isolation**: Complete separation between ECQ and PRD environments
4. **Idempotency**: All orchestrators support checkpoint-based idempotency
5. **Error Recovery**: Comprehensive error handling and reporting
6. **Extensibility**: Easy to add new loops or modify existing ones
