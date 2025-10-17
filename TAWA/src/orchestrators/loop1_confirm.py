import json
import time
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
import pandas as pd

from utils.io import load_yaml, read_input_df, rename_columns, append_run_log
from rules.decision_model import decide_initial_to_confirmation
from services import lt11
from services.helpers import execute_with_retry, simulate_dry_run_with_retry, generate_auth_request_report
from utils.helpers import norm_num
from utils.types import Row, Decision


def load_checkpoints(checkpoint_file: str) -> dict:
    """Load checkpoints from JSON file"""
    checkpoint_path = Path(checkpoint_file)
    if checkpoint_path.exists():
        try:
            with open(checkpoint_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"[WARNING] Failed to load checkpoints: {e}")
            return {}
    return {}


def save_checkpoints(checkpoint_file: str, checkpoints: dict):
    """Save checkpoints to JSON file"""
    checkpoint_path = Path(checkpoint_file)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        with open(checkpoint_path, 'w', encoding='utf-8') as f:
            json.dump(checkpoints, f, ensure_ascii=False, indent=2)
    except IOError as e:
        print(f"[ERROR] Failed to save checkpoints: {e}")


def format_timestamp() -> str:
    """Format current timestamp for logging"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def run_loop1_confirm(dataframe: Optional[pd.DataFrame] = None, config: Optional[dict] = None) -> Dict[str, Any]:
    """
    Loop1: LT11 row-by-row confirmation (three branches)
    
    Args:
        dataframe: Input data DataFrame, if None then read from io_excel.py
        config: Configuration dictionary, if None then read from config.yml
        
    Returns:
        dict: Summary information {total, success, failed, exceptions_by_code}
    """
    print("\n" + "=" * 60)
    print("Loop1: LT11 row-by-row confirmation")
    print("=" * 60)
    
    # Read configuration and data
    if config is None:
        config = load_yaml("config/config.yml")
        colmap = load_yaml("config/column_map.yml")
        dataframe = read_input_df(config, colmap)
        dataframe = rename_columns(dataframe, colmap)
    else:
        # If config is provided but dataframe is also provided, ensure column mapping is applied
        if dataframe is not None:
            colmap = load_yaml("config/column_map.yml")
            dataframe = rename_columns(dataframe, colmap)
    
    if dataframe is None:
        raise ValueError("No dataframe provided and unable to read from config")
    
    # Set paths
    checkpoint_file = Path(config.get("paths", {}).get("state_dir", "state")) / "checkpoints.json"
    run_log_path = config.get("logging", {}).get("run_log", "logs/run_log.csv")
    whs_default = config.get("warehouse_default", "SC1")
    dry_run = config.get("guards", {}).get("dry_run", False)
    
    # Load checkpoints
    checkpoints = load_checkpoints(str(checkpoint_file))
    
    # Statistics
    total_count = len(dataframe)
    success_count = 0
    failed_count = 0
    skipped_count = 0
    exceptions_by_code = {}
    
    print(f"Processing {total_count} rows (dry_run={dry_run})")
    
    # Process row by row
    for idx, r in dataframe.iterrows():
        # Construct Row object, use norm_num to maintain original data format
        # Fix quantity parsing: ensure proper float conversion with comma/space handling
        def safe_float_convert(value):
            if value is None or value == "":
                return 0.0
            # Handle strings with commas, spaces, and other formatting
            if isinstance(value, str):
                value = value.replace(",", "").strip()
            try:
                return float(value)
            except (ValueError, TypeError):
                return 0.0
        
        row: Row = {
            "to_number": norm_num(r.get("to_number", "")),
            "to_item": norm_num(r.get("to_item", "")),
            "ob_number": str(r.get("delivery", "")),  # Updated to use delivery mapping
            "order_qty": safe_float_convert(r.get("order_qty", 0)),
            "picked_qty": safe_float_convert(r.get("picked_qty", 0)),
            "uom": str(r.get("uom", "")),
            "site": str(r.get("site", "")),
            "article": str(r.get("article", "")),  # Use article instead of material
            "posnr_hint": str(r.get("posnr_hint", "")),  # Add posnr_hint for Loop2
        }
        
        # Generate processing key
        line_id = f"{row['to_number']}-{row['to_item']}"
        
        # Check idempotency - only skip truly successful records
        if line_id in checkpoints:
            checkpoint = checkpoints[line_id]
            # Only skip truly successful records, failed records need retry
            if checkpoint.get("success", False) and checkpoint.get("status") in ["TO_CONFIRMED", "TO_ALREADY_CONFIRMED"]:
                print(f"[SKIPPED] Line {line_id} already processed successfully")
                skipped_count += 1
                continue
            else:
                print(f"[RETRY] Line {line_id} previous attempt failed, retrying...")
                # Delete failed checkpoint to allow retry
                del checkpoints[line_id]
        
        print(f"[PROCESSING] Row {idx} (Line ID: {line_id})")
        
        # Log exact values being passed to LT11 for debugging
        print(f"[DEBUG] LT11 open: TO={row['to_number']!r}, TO_ITEM={row['to_item']!r}, WH={whs_default}")
        print(f"[DEBUG] Quantities: order_qty={row['order_qty']}, picked_qty={row['picked_qty']}")
        
        try:
            # Call rule decision
            decision: Decision = decide_initial_to_confirmation(row)
            print(f"Decision: {decision}")
            
            # Choose execution method based on dry_run mode
            if dry_run:
                # Dry run mode - simulate SAP calls with retry mechanism
                result = simulate_dry_run_with_retry(row, decision, whs_default)
            else:
                # Real SAP calls with retry logic
                if decision["action"] == "CONFIRM_POST":
                    result = execute_with_retry(
                        lt11.confirm_post,
                        to_number=row["to_number"],
                        to_item=row["to_item"],
                        warehouse=whs_default,
                        qty=decision["actual_qty"]
                    )
                elif decision["action"] == "CONFIRM_POSTWITHDIF":
                    result = execute_with_retry(
                        lt11.confirm_with_diff,
                        to_number=row["to_number"],
                        to_item=row["to_item"],
                        warehouse=whs_default,
                        picked_qty=decision["actual_qty"]
                    )
                elif decision["action"] == "CONFIRM_TORECREATE":
                    # TORECREATE: Confirm with actual picked quantity (not zero)
                    # This properly records what was picked before Loop2/Loop3 adjustments
                    result = execute_with_retry(
                        lt11.confirm_with_diff,
                        to_number=row["to_number"],
                        to_item=row["to_item"],
                        warehouse=whs_default,
                        picked_qty=decision["actual_qty"]
                    )
                else:
                    raise ValueError(f"Unknown action: {decision['action']}")
            
            # Write log, add signal field to correspond to VBA script
            signal = "POST" if decision["action"] == "CONFIRM_POST" else \
                    "POSTWITHDIF" if decision["action"] == "CONFIRM_POSTWITHDIF" else \
                    "TORECREATE"
            
            log_entry = {
                "timestamp": format_timestamp(),
                "to": row["to_number"],
                "item": row["to_item"],
                "article": row.get("article", ""),  # Use article instead of material
                "posnr_hint": row.get("posnr_hint", ""),  # Add posnr_hint for Loop2
                "order": row["order_qty"],  # Use order instead of order_qty to match run_log format
                "picked": row["picked_qty"],  # Use picked instead of picked_qty to match run_log format
                "uom": row.get("uom", ""),  # Add UOM field for Loop2 validation
                "action": decision["action"],
                "reason": decision["reason"],
                "to_recreate": decision["to_recreate"],
                "signal": signal,  # Add signal field corresponding to VBA script
                "statusbar": result.get("message", ""),
                "code": result.get("code", "UNKNOWN"),
                "severity": result.get("severity", "INFO"),
                "retry_count": result.get("retry_count", 0),
                "exception_message": ""
            }
            append_run_log(run_log_path, log_entry)
            
            # If authorization exception detected, generate ticket template
            if result.get("code") == "AUTH_NOT_AUTHORIZED":
                generate_auth_request_report(row, result)
            
            # Update statistics
            if result.get("success", False):
                success_count += 1
                # Only write checkpoint for rows that actually call SAP
                should_checkpoint = (
                    (not dry_run) and 
                    result.get("success") is True and
                    decision["action"] in ["CONFIRM_POST", "CONFIRM_POSTWITHDIF", "CONFIRM_TORECREATE"]
                )
                if should_checkpoint:
                    checkpoints[line_id] = {
                        "timestamp": time.time(),
                        "status": result.get("code", "SUCCESS"),
                        "success": True,
                        "message": result.get("message", "")
                    }
            else:
                # Special handling: TO_ALREADY_CONFIRMED is not considered failure
                if result.get("code") == "TO_ALREADY_CONFIRMED":
                    success_count += 1  # Already confirmed status treated as success
                    print(f"[INFO] Transfer order {line_id} is already confirmed - treating as success")
                else:
                    failed_count += 1
                    code = result.get("code", "UNKNOWN")
                    exceptions_by_code[code] = exceptions_by_code.get(code, 0) + 1
            
            print(f"Result: {result.get('code', 'UNKNOWN')} - {result.get('message', '')}")
            
        except Exception as e:
            failed_count += 1
            error_msg = f"Exception in processing row {idx}: {str(e)}"
            print(f"[ERROR] {error_msg}")
            
            # Record exception log
            signal = "POST" if decision["action"] == "CONFIRM_POST" else \
                    "POSTWITHDIF" if decision["action"] == "CONFIRM_POSTWITHDIF" else \
                    "TORECREATE"
            
            log_entry = {
                "timestamp": format_timestamp(),
                "to": row["to_number"],
                "item": row["to_item"],
                "article": row.get("article", ""),  # Use article instead of material
                "order": row["order_qty"],
                "picked": row["picked_qty"],
                "uom": row.get("uom", ""),  # Add UOM field for Loop2 validation
                "action": decision["action"],
                "reason": decision["reason"],
                "to_recreate": decision["to_recreate"],
                "signal": signal,
                "statusbar": error_msg,
                "code": "SYSTEM_ERROR",
                "severity": "HIGH",
                "retry_count": 0,
                "exception_message": str(e)
            }
            append_run_log(run_log_path, log_entry)
            
            exceptions_by_code["SYSTEM_ERROR"] = exceptions_by_code.get("SYSTEM_ERROR", 0) + 1
    
    # Save checkpoints
    save_checkpoints(str(checkpoint_file), checkpoints)
    
    # Return summary
    summary = {
        "total": total_count,
        "success": success_count,
        "failed": failed_count,
        "skipped": skipped_count,
        "exceptions_by_code": exceptions_by_code
    }
    
    print(f"\n[LOOP1 SUMMARY] Processing completed:")
    print(f"  - Total: {total_count}")
    print(f"  - Success: {success_count}")
    print(f"  - Failed: {failed_count}")
    print(f"  - Skipped: {skipped_count}")
    print(f"  - Exceptions: {exceptions_by_code}")
    
    return summary
