import json
import time
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List, Tuple
import pandas as pd

from utils.io import load_yaml, read_input_df, rename_columns, append_run_log, _coerce_ids
from services import lt03, lt23, lt11
from services.helpers import execute_with_retry
from utils.types import Row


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


def run_loop3_create_confirm_to(dataframe: Optional[pd.DataFrame] = None, config: Optional[dict] = None) -> Dict[str, Any]:
    """
    Loop3: LT03→LT23→LT11 batch confirmation
    
    Args:
        dataframe: Input data DataFrame, if None then read rows with to_recreate=true from run_log.csv
        config: Configuration dictionary, if None then read from config.yml
        
    Returns:
        dict: Summary information {total, success, failed, exceptions_by_code}
    """
    print("\n" + "=" * 60)
    print("Loop3: LT03→LT23→LT11 batch confirmation")
    print("=" * 60)
    
    # Read configuration
    if config is None:
        config = load_yaml("config/config.yml")
    
    # Set paths
    checkpoint_file = Path(config.get("paths", {}).get("state_dir", "state")) / "checkpoints.json"
    run_log_path = config.get("logging", {}).get("run_log", "logs/run_log.csv")
    whs_default = config.get("warehouse_default", "SC1")
    dry_run = config.get("guards", {}).get("dry_run", False)
    
    # Load checkpoints
    checkpoints = load_checkpoints(str(checkpoint_file))
    
    # Read data
    if dataframe is None:
        # Read rows with to_recreate=true from run_log.csv
        if not Path(run_log_path).exists():
            print(f"[INFO] Run log not found: {run_log_path}")
            return {"total": 0, "success": 0, "failed": 0, "skipped": 0, "exceptions_by_code": {}}
        
        # Specify TO and Item columns as string type when reading CSV to prevent pandas from auto-converting to float
        dtype_dict = {
            'to': str, 'item': str, 'article': str, 'uom': str, 'action': str, 
            'reason': str, 'statusbar': str, 'code': str, 'severity': str,
            'signal': str, 'exception_message': str
        }
        
        # Use robust CSV parsing to handle malformed rows with extra fields
        df = pd.read_csv(
            run_log_path,
            dtype=dtype_dict,
            engine="python",            # More flexible parser
            sep=",",
            quoting=3,                  # csv.QUOTE_NONE, prevents incorrect quotes from interfering
            escapechar="\\",            # Allows backslashes to escape commas/quotes
            on_bad_lines="skip",        # Skip lines that are truly unparseable (temporary fallback)
            keep_default_na=False,
            na_filter=False,
        )
        
        # Force convert TO and Item IDs to pure string format, remove float suffixes
        df = _coerce_ids(df)
        
        # Filter rows with to_recreate=true
        dataframe = df[df.get('to_recreate', False) == True].copy()
        
        if dataframe.empty:
            print("[INFO] No rows marked for to_recreate, skipping Loop3")
            return {"total": 0, "success": 0, "failed": 0, "skipped": 0, "exceptions_by_code": {}}
    
    # Group by DN: create TO only once per ob
    # Corresponds to VBA script: process each OB (ws.Cells(i,4)) with signal="TORECREATE" only once
    dn_column = 'ob_number' if 'ob_number' in dataframe.columns else 'ob'
    dn_groups = dataframe.groupby(dn_column)
    
    # Statistics
    total_dns = len(dn_groups)
    success_count = 0
    failed_count = 0
    skipped_count = 0
    exceptions_by_code = {}
    
    print(f"Processing {total_dns} unique DNs (dry_run={dry_run})")
    
    # Process by DN group
    for ob_number, group_df in dn_groups:
        checkpoint_key = f"dn_{ob_number}_loop3"
        
        # Check idempotency - only skip truly successful records
        if checkpoint_key in checkpoints:
            checkpoint = checkpoints[checkpoint_key]
            # Only skip truly successful records, failed records need retry
            if checkpoint.get("success", False) and checkpoint.get("status") in ["SUCCESS", "TO_CREATED", "TO_CONFIRMED"]:
                print(f"[SKIPPED] DN {ob_number} already processed successfully in Loop3")
                skipped_count += 1
                continue
            else:
                print(f"[RETRY] DN {ob_number} previous Loop3 attempt failed, retrying...")
                # Delete failed checkpoint to allow retry
                del checkpoints[checkpoint_key]
        
        print(f"[PROCESSING] DN {ob_number} with {len(group_df)} items")
        
        try:
            # Step 1: LT03 create TO by DN
            if dry_run:
                print(f"[DRY RUN] LT03 create_to_by_dn: OB={ob_number}, Warehouse={whs_default}")
                create_result = {
                    "success": True,
                    "code": "SUCCESS",
                    "message": "Simulated TO creation success - DRY RUN",
                    "retry_count": 0
                }
            else:
                create_result = execute_with_retry(
                    lt03.create_to_by_dn,
                    ob=ob_number,
                    warehouse=whs_default
                )
            
            if not create_result.get("success", False):
                print(f"[ERROR] Failed to create TO for DN {ob_number}")
                failed_count += 1
                code = create_result.get("code", "TO_CREATE_FAILED")
                exceptions_by_code[code] = exceptions_by_code.get(code, 0) + 1
                
                # Record failure log
                for idx, r in group_df.iterrows():
                    log_entry = {
                        "timestamp": format_timestamp(),
                        "to": r.get("to", ""),
                        "item": r.get("item", ""),
                        "material": r.get("material", ""),
                        "order": r.get("order", 0),
                        "picked": r.get("picked", 0),
                        "action": "CREATE_CONFIRM_TO",
                        "to_recreate": True,
                        "signal": "TORECREATE",
                        "signal2": "FAILED",
                        "code": code,
                        "severity": "HIGH",
                        "statusbar": create_result.get("message", "Failed to create TO"),
                        "retry_count": create_result.get("retry_count", 0),
                        "duration_ms": 0
                    }
                    append_run_log(run_log_path, log_entry)
                continue
            
            print(f"Created TOs for DN {ob_number}")
            
            # Step 2: LT23 list open TOs with Excel export
            if dry_run:
                print(f"[DRY RUN] LT23 list_open_to_by_dn: OB={ob_number}, Variant=DEFAULT")
                list_result = [
                    ["2612345", "001"],
                    ["2612346", "002"]
                ]
            else:
                # Get main Excel path for copying TO numbers
                main_excel_path = config.get("excel", {}).get("input_path")
                
                list_result = execute_with_retry(
                    lt23.list_open_to_by_dn,
                    ob=ob_number,
                    variant="DEFAULT",
                    main_excel_path=main_excel_path
                )
            
            if not isinstance(list_result, list) or not list_result:
                print(f"[ERROR] Failed to list open TOs for DN {ob_number}")
                failed_count += 1
                code = "TO_LIST_FAILED"
                exceptions_by_code[code] = exceptions_by_code.get(code, 0) + 1
                
                # Record failure log
                for idx, r in group_df.iterrows():
                    log_entry = {
                        "timestamp": format_timestamp(),
                        "to": r.get("to", ""),
                        "item": r.get("item", ""),
                        "material": r.get("material", ""),
                        "order": r.get("order", 0),
                        "picked": r.get("picked", 0),
                        "action": "CREATE_CONFIRM_TO",
                        "to_recreate": True,
                        "signal": "TORECREATE",
                        "signal2": "FAILED",
                        "code": code,
                        "severity": "HIGH",
                        "statusbar": "Failed to list open TOs",
                        "retry_count": 0,
                        "duration_ms": 0
                    }
                    append_run_log(run_log_path, log_entry)
                continue
            
            open_to_list: List[Tuple[str, str]] = list_result
            print(f"Found {len(open_to_list)} open TOs for DN {ob_number}")
            
            # Step 3: LT11 batch confirmation (NISTA=NSOLA scenario)
            confirm_results = []
            for to_number, to_item in open_to_list:
                # Use first picked quantity as confirmation quantity
                picked_qty = group_df.iloc[0].get("picked", 0)
                
                if dry_run:
                    print(f"[DRY RUN] LT11 confirm_post: TO={to_number}, Item={to_item}, Warehouse={whs_default}, Qty={picked_qty}")
                    confirm_result = {
                        "success": True,
                        "code": "TO_CONFIRMED",
                        "message": "Simulated TO confirmation success - DRY RUN",
                        "retry_count": 0
                    }
                else:
                    confirm_result = execute_with_retry(
                        lt11.confirm_post,
                        to_number=to_number,
                        to_item=to_item,
                        warehouse=whs_default,
                        qty=picked_qty
                    )
                confirm_results.append(confirm_result)
                
                print(f"Confirmed TO {to_number}-{to_item} with qty {picked_qty}")
            
            # Summarize confirmation results
            success_confirmations = sum(1 for r in confirm_results if r.get("success", False))
            total_confirmations = len(confirm_results)
            
            # Record log, corresponds to VBA script marking signal2="PROCESSED"
            for idx, r in group_df.iterrows():
                log_entry = {
                    "timestamp": format_timestamp(),
                    "to": r.get("to", ""),
                    "item": r.get("item", ""),
                    "material": r.get("material", ""),
                    "order": r.get("order", 0),
                    "picked": r.get("picked", 0),
                    "action": "CREATE_CONFIRM_TO",
                    "to_recreate": True,
                    "signal": "TORECREATE",
                    "signal2": "PROCESSED",  # Corresponds to VBA script marking this OB as processed
                    "code": "BATCH_CONFIRMED" if success_confirmations > 0 else "BATCH_FAILED",
                    "severity": "INFO" if success_confirmations > 0 else "HIGH",
                    "statusbar": f"Batch confirmed {success_confirmations}/{total_confirmations} TOs",
                    "retry_count": 0,
                    "duration_ms": sum(r.get("duration_ms", 0) for r in confirm_results),
                    "confirmed_tos": success_confirmations,
                    "total_tos": total_confirmations
                }
                append_run_log(run_log_path, log_entry)
            
            # Update statistics
            if success_confirmations > 0:
                success_count += 1
                # Write checkpoint
                checkpoints[checkpoint_key] = {
                    "timestamp": time.time(),
                    "status": "BATCH_CONFIRMED",
                    "success": True,
                    "message": f"Batch confirmed {success_confirmations}/{total_confirmations} TOs",
                    "ob": ob_number,
                    "confirmed_count": success_confirmations,
                    "total_count": total_confirmations
                }
            else:
                failed_count += 1
                code = "BATCH_FAILED"
                exceptions_by_code[code] = exceptions_by_code.get(code, 0) + 1
            
            print(f"Result: {success_confirmations}/{total_confirmations} TOs confirmed")
            
        except Exception as e:
            failed_count += 1
            error_msg = f"Exception in Loop3 processing DN {ob_number}: {str(e)}"
            print(f"[ERROR] {error_msg}")
            
            # Record exception log
            for idx, r in group_df.iterrows():
                log_entry = {
                    "timestamp": format_timestamp(),
                    "to": r.get("to", ""),
                    "item": r.get("item", ""),
                    "material": r.get("material", ""),
                    "order": r.get("order", 0),
                    "picked": r.get("picked", 0),
                    "action": "CREATE_CONFIRM_TO",
                    "to_recreate": True,
                    "signal": "TORECREATE",
                    "signal2": "ERROR",
                    "code": "SYSTEM_ERROR",
                    "severity": "HIGH",
                    "statusbar": error_msg,
                    "retry_count": 0,
                    "duration_ms": 0
                }
                append_run_log(run_log_path, log_entry)
            
            exceptions_by_code["SYSTEM_ERROR"] = exceptions_by_code.get("SYSTEM_ERROR", 0) + 1
    
    # Save checkpoints
    save_checkpoints(str(checkpoint_file), checkpoints)
    
    # Return summary
    summary = {
        "total": total_dns,
        "success": success_count,
        "failed": failed_count,
        "skipped": skipped_count,
        "exceptions_by_code": exceptions_by_code
    }
    
    print(f"\n[LOOP3 SUMMARY] Processing completed:")
    print(f"  - Total DNs: {total_dns}")
    print(f"  - Success: {success_count}")
    print(f"  - Failed: {failed_count}")
    print(f"  - Skipped: {skipped_count}")
    print(f"  - Exceptions: {exceptions_by_code}")
    
    return summary
