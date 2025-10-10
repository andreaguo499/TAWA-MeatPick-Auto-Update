"""
Phase 3: Outbound Delivery Update with Catchweight Rules

Processes outbound delivery updates based on actual picks, applies catchweight rules,
and handles exceptions including organic chicken and meat shortages.

Features:
- UOM = LB: Use handwritten picked weight
- UOM ≠ LB: Compare handwritten vs printed quantities
- Material location by material number in OB
- Multi-TO to single OB aggregation
- Exception handling and reporting
"""

import pandas as pd
import json
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional
from utils.io import load_yaml, append_run_log, _coerce_ids
from services import vl02n
# from services.catchweight_rules import CatchweightProcessor, process_phase3_catchweight  # Module not found


def phase3_catchweight_processing(dry_run_override=None, ob_number=None, input_file=None):
    """
    Phase 3: Process outbound delivery updates with catchweight rules
    
    Args:
        dry_run_override: Override dry run setting
        ob_number: Specific OB number to process (optional)
        input_file: Input file with picked items (optional)
    """
    print("Starting Phase 3: Outbound Delivery Update with Catchweight Rules...")
    
    # Load configuration
    cfg = load_yaml("config/config.yml")
    dry_run = dry_run_override if dry_run_override is not None else cfg.get("guards", {}).get("dry_run", True)
    
    print(f"Dry run mode: {dry_run}")
    
    # Initialize catchweight processor
    processor = CatchweightProcessor()
    
    # Get input data
    picked_items = _get_picked_items(cfg, ob_number, input_file)
    
    if not picked_items:
        print("No picked items found to process")
        return
    
    print(f"Found {len(picked_items)} picked items to process")
    
    # Group by OB number
    ob_groups = _group_by_ob(picked_items)
    
    run_log_path = cfg.get("logging", {}).get("run_log", "D:/File/AI/TAWA/logs/ecq_run_log_backup.csv")
    
    # Process each OB
    for ob_num, items in ob_groups.items():
        print(f"\nProcessing OB: {ob_num}")
        print(f"Items in OB: {len(items)}")
        
        # Process catchweight rules for this OB
        results = process_phase3_catchweight(ob_num, items, "config/config.yml")
        
        # Log results
        _log_phase3_results(run_log_path, results, dry_run)
        
        # Process each item in the OB
        for item_result in results["processed_items"]:
            _process_single_item(item_result, ob_num, dry_run, run_log_path)
    
    print("\nPhase 3: Catchweight Processing completed successfully")


def _get_picked_items(cfg: dict, ob_number: Optional[str], input_file: Optional[str]) -> List[Dict[str, Any]]:
    """Get picked items from various sources"""
    
    if input_file and Path(input_file).exists():
        # Load from specified input file
        return _load_from_file(input_file)
    
    # Try to load from run log
    possible_paths = [
        cfg.get("logging", {}).get("run_log", "D:/File/AI/TAWA/logs/ecq_run_log_backup.csv"),
        "D:/File/AI/TAWA/logs/ecq_run_log_backup.csv",
        "logs/run_log.csv"
    ]
    
    for path in possible_paths:
        if Path(path).exists():
            return _load_from_run_log(path, ob_number)
    
    # Return sample data for testing
    return _get_sample_data()


def _load_from_file(file_path: str) -> List[Dict[str, Any]]:
    """Load picked items from input file"""
    try:
        df = pd.read_csv(file_path)
        
        # Convert DataFrame to list of dictionaries
        items = []
        for _, row in df.iterrows():
            item = {
                "material": str(row.get("material", "")),
                "uom": str(row.get("uom", "")),
                "handwritten_qty": float(row.get("handwritten_qty", 0)),
                "printed_qty": float(row.get("printed_qty", 0)),
                "to_number": str(row.get("to_number", "")),
                "to_item": str(row.get("to_item", "")),
                "ob_number": str(row.get("ob_number", ""))
            }
            items.append(item)
        
        return items
        
    except Exception as e:
        print(f"Error loading from file {file_path}: {e}")
        return []


def _load_from_run_log(run_log_path: str, ob_number: Optional[str]) -> List[Dict[str, Any]]:
    """Load picked items from run log"""
    try:
        # When reading CSV, specify TO and Item columns as string type to prevent pandas from auto-converting to float
        dtype_dict = {'to': str, 'item': str}
        df = pd.read_csv(run_log_path, dtype=dtype_dict)
        
        # Force convert TO and Item ID to pure string format, removing float suffixes
        df = _coerce_ids(df)
        
        # Filter for relevant records
        if ob_number:
            df = df[df['ob'] == ob_number]
        
        # Convert to picked items format
        items = []
        for _, row in df.iterrows():
            if pd.notna(row.get('material')) and pd.notna(row.get('picked_qty')):
                item = {
                    "material": str(row.get("material", "")),
                    "uom": str(row.get("uom", "LB")),  # Default to LB
                    "handwritten_qty": float(row.get("picked_qty", 0)),
                    "printed_qty": float(row.get("order_qty", 0)),
                    "to_number": str(row.get("to", "")),
                    "to_item": str(row.get("item", "")),
                    "ob_number": str(row.get("ob", ""))
                }
                items.append(item)
        
        return items
        
    except Exception as e:
        print(f"Error loading from run log {run_log_path}: {e}")
        return []


def _get_sample_data() -> List[Dict[str, Any]]:
    """Get sample data for testing"""
    return [
        {
            "material": "CHICKEN_001",
            "uom": "LB",
            "handwritten_qty": 25.5,
            "printed_qty": 25.0,
            "to_number": "2610749",
            "to_item": "001",
            "ob_number": "1234567890"
        },
        {
            "material": "BEEF_002",
            "uom": "LB", 
            "handwritten_qty": 15.0,
            "printed_qty": 15.0,
            "to_number": "2610750",
            "to_item": "002",
            "ob_number": "1234567890"
        },
        {
            "material": "PACKAGING_001",
            "uom": "EA",
            "handwritten_qty": 95.0,
            "printed_qty": 100.0,
            "to_number": "2610751",
            "to_item": "003",
            "ob_number": "1234567890"
        },
        {
            "material": "ORGANIC_CHICKEN_001",
            "uom": "LB",
            "handwritten_qty": 20.0,
            "printed_qty": 25.0,
            "to_number": "2610752",
            "to_item": "004",
            "ob_number": "1234567890"
        }
    ]


def _group_by_ob(items: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """Group items by OB number"""
    ob_groups = {}
    
    for item in items:
        ob_num = item.get("ob_number", "UNKNOWN")
        if ob_num not in ob_groups:
            ob_groups[ob_num] = []
        ob_groups[ob_num].append(item)
    
    return ob_groups


def _log_phase3_results(run_log_path: str, results: Dict[str, Any], dry_run: bool):
    """Log Phase 3 processing results"""
    
    # Log summary
    append_run_log(run_log_path, {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "phase": "3",
        "ob": results["ob_number"],
        "to": "",
        "item": "",
        "material": "",
        "order_qty": "",
        "picked_qty": "",
        "action": "phase3_summary",
        "reason": "",
        "to_recreate": "",
        "statusbar": f"Processed {len(results['processed_items'])} items, {len(results['exceptions'])} exceptions",
        "code": "PHASE3_COMPLETE",
        "severity": "INFO",
        "success": results["success"],
        "message": f"TO count: {results['to_count']}, Updated: {len(results['updated_items'])}, Skipped: {len(results['skipped_items'])}",
        "artifacts": json.dumps({
            "to_count": results["to_count"],
            "updated_count": len(results["updated_items"]),
            "skipped_count": len(results["skipped_items"]),
            "exception_count": len(results["exceptions"])
        })
    })


def _process_single_item(item_result: Dict[str, Any], ob_number: str, dry_run: bool, run_log_path: str):
    """Process a single item with catchweight rules"""
    
    material = item_result["material"]
    uom = item_result["uom"]
    handwritten_qty = item_result["handwritten_qty"]
    printed_qty = item_result["printed_qty"]
    to_number = item_result["to_number"]
    
    location_result = item_result["location_result"]
    catchweight_result = item_result["catchweight_result"]
    
    # Log material location
    append_run_log(run_log_path, {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "phase": "3",
        "ob": ob_number,
        "to": to_number,
        "item": "",
        "material": material,
        "order_qty": printed_qty,
        "picked_qty": handwritten_qty,
        "action": "locate_material",
        "reason": "",
        "to_recreate": "",
        "statusbar": location_result["message"],
        "code": location_result["code"],
        "severity": "INFO" if location_result["success"] else "ERROR",
        "success": location_result["success"],
        "message": location_result["message"],
        "artifacts": json.dumps(location_result)
    })
    
    # Log catchweight processing
    append_run_log(run_log_path, {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "phase": "3",
        "ob": ob_number,
        "to": to_number,
        "item": "",
        "material": material,
        "order_qty": printed_qty,
        "picked_qty": handwritten_qty,
        "action": "catchweight_rule",
        "reason": catchweight_result.get("skip_reason", ""),
        "to_recreate": "",
        "statusbar": catchweight_result["message"],
        "code": catchweight_result.get("exception_type", "SUCCESS"),
        "severity": "ERROR" if catchweight_result["action"] == "SKIP" else "INFO",
        "success": catchweight_result["success"],
        "message": catchweight_result["message"],
        "artifacts": json.dumps(catchweight_result)
    })
    
    # If item should be updated, use improved VL02N logic with LT21 lookup
    if catchweight_result["action"] in ["UPDATE", "UPDATE_WITH_EXCEPTION"]:
        final_qty = catchweight_result["final_qty"]
        
        print(f"  Updating delivery using improved VL02N logic: TO={to_number}, Item={to_item}, Qty={final_qty}")
        
        if dry_run:
            print(f"    [DRY RUN] VL02N Improved: TO={to_number}, Item={to_item}, PickedQty={final_qty}")
            update_result = {
                "success": True,
                "available": final_qty,
                "code": "DELIVERY_UPDATED",
                "message": "Simulated delivery order update success - DRY RUN"
            }
        else:
            # Use improved VL02N logic: LT21 lookup -> VL02N update
            # from services.vl02n_improved import process_delivery_item  # Module not found
            update_result = process_delivery_item(to_number, to_item, final_qty, "SC1")
        
        # Log delivery update
        append_run_log(run_log_path, {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "phase": "3",
            "ob": ob_number,
            "to": to_number,
            "item": to_item,
            "material": material,
            "order_qty": printed_qty,
            "picked_qty": handwritten_qty,
            "action": "update_delivery_improved",
            "reason": "",
            "to_recreate": "",
            "statusbar": update_result["message"],
            "code": update_result["code"],
            "severity": "INFO" if update_result["success"] else "ERROR",
            "success": update_result["success"],
            "message": update_result["message"],
            "artifacts": json.dumps({
                "available": update_result.get("available"),
                "difference": update_result.get("difference"),
                "method": "improved_vl02n"
            })
        })
        
        # Handle stock weight update for LB items
        if uom.upper() == "LB" and update_result["success"]:
            _handle_stock_weight_update(material, final_qty, dry_run, run_log_path, ob_number, to_number)
    
    # Handle exceptions
    if catchweight_result.get("exception_type"):
        _handle_exception(catchweight_result, material, ob_number, to_number, run_log_path)


def _handle_stock_weight_update(material: str, weight: float, dry_run: bool, run_log_path: str, ob_number: str, to_number: str):
    """Handle stock weight update for LB items"""
    
    print(f"    Updating stock weight: Material={material}, Weight={weight}")
    
    if dry_run:
        print(f"      [DRY RUN] Stock weight update: Material={material}, Deduct={weight}")
        stock_result = {
            "success": True,
            "message": f"Simulated stock weight update success - DRY RUN: {material} reduced by {weight}",
            "new_stock_weight": 1000.0 - weight
        }
    else:
        # This would call the actual stock update service
        stock_result = {
            "success": False,
            "message": "Stock weight update not yet implemented"
        }
    
    # Log stock weight update
    append_run_log(run_log_path, {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "phase": "3",
        "ob": ob_number,
        "to": to_number,
        "item": "",
        "material": material,
        "order_qty": "",
        "picked_qty": weight,
        "action": "update_stock_weight",
        "reason": "",
        "to_recreate": "",
        "statusbar": stock_result["message"],
        "code": "STOCK_WEIGHT_UPDATED" if stock_result["success"] else "STOCK_UPDATE_FAILED",
        "severity": "INFO" if stock_result["success"] else "ERROR",
        "success": stock_result["success"],
        "message": stock_result["message"],
        "artifacts": json.dumps(stock_result)
    })


def _handle_exception(exception_result: Dict[str, Any], material: str, ob_number: str, to_number: str, run_log_path: str):
    """Handle various types of exceptions"""
    
    exception_type = exception_result.get("exception_type")
    
    if exception_type == "HANDWRITTEN_EXCEEDS_PRINTED":
        print(f"    Exception: Handwritten exceeds printed for {material}")
        
    elif exception_type == "ORGANIC_CHICKEN_RESIDUAL":
        residual_qty = exception_result.get("residual_qty", 0)
        print(f"    Exception: Organic chicken residual {residual_qty} for {material}")
        
    elif exception_type == "MEAT_SHORTAGE":
        print(f"    Exception: Meat shortage for {material}")
        
    # Log exception
    append_run_log(run_log_path, {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "phase": "3",
        "ob": ob_number,
        "to": to_number,
        "item": "",
        "material": material,
        "order_qty": "",
        "picked_qty": "",
        "action": "handle_exception",
        "reason": exception_result.get("skip_reason", ""),
        "to_recreate": "",
        "statusbar": exception_result["message"],
        "code": exception_type,
        "severity": "HIGH",
        "success": False,
        "message": exception_result["message"],
        "artifacts": json.dumps(exception_result)
    })


def main():
    """Main function with command line argument parsing"""
    parser = argparse.ArgumentParser(description="Phase 3: Outbound Delivery Update with Catchweight Rules")
    parser.add_argument(
        "--dry-run",
        type=str,
        choices=["true", "false"],
        help="Set dry run mode (true/false). Overrides config.yml guards.dry_run setting"
    )
    parser.add_argument(
        "--ob-number",
        type=str,
        help="Specific OB number to process"
    )
    parser.add_argument(
        "--input-file",
        type=str,
        help="Input file with picked items data"
    )
    
    args = parser.parse_args()
    
    # Convert string argument to boolean
    dry_run_override = None
    if args.dry_run is not None:
        dry_run_override = args.dry_run.lower() == "true"
    
    phase3_catchweight_processing(
        dry_run_override=dry_run_override,
        ob_number=args.ob_number,
        input_file=args.input_file
    )


if __name__ == "__main__":
    main()
