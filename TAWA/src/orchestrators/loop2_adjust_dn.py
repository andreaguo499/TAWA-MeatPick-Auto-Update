from __future__ import annotations
import pandas as pd
from pathlib import Path
from collections import defaultdict
from typing import Dict, Any, Optional, Tuple, List
import re
import logging
from src.utils.io import read_run_log, append_loop2_results
from src.services.sap_session import get_session
from src.services.lt21 import get_delivery
from src.services.vl02n import (
    open_dn, ensure_item_overview, select_item_by_posnr_or_article,
    open_item_detail, set_lfimg, press_enter_get_status, save_if_possible, back_to_overview
)

log = logging.getLogger(__name__)


def _is_organic_chicken(material: str) -> bool:
    """Check if material is organic chicken"""
    organic_patterns = [
        r"ORGANIC.*CHICKEN",
        r"ORG.*CHK",
        r"CHICKEN.*ORG",
        r"ORGANIC.*CHK"
    ]
    material_upper = material.upper()
    return any(re.search(pattern, material_upper) for pattern in organic_patterns)


def _is_meat_material(material: str) -> bool:
    """Check if material is meat"""
    meat_patterns = [
        r"BEEF",
        r"PORK", 
        r"CHICKEN",
        r"LAMB",
        r"TURKEY",
        r"MEAT"
    ]
    material_upper = material.upper()
    return any(re.search(pattern, material_upper) for pattern in meat_patterns)


def apply_uom_rule(row: pd.Series) -> Dict[str, Any]:
    """
    Apply UOM rules according to FRD:
    - LB: Use handwritten weight
    - Non-LB (CV/EA etc): Only override when handwritten ≤ printed, otherwise skip & exception report
    """
    uom = str(row.get("uom", "") or "").strip().upper()
    handwritten_qty = float(row.get("picked_qty", 0) or 0)
    printed_qty = float(row.get("order_qty", 0) or 0)
    material = str(row.get("article", "") or "").strip()
    
    if uom == "LB":
        return {
            "decision": "PROCEED",
            "final_qty": handwritten_qty,
            "reason": "LB_UOM_USE_HANDWRITTEN",
            "exception_type": None
        }
    else:
        # Non-LB: Only override when handwritten ≤ printed
        if handwritten_qty <= printed_qty:
            return {
                "decision": "PROCEED", 
                "final_qty": handwritten_qty,
                "reason": "NON_LB_HANDWRITTEN_LE_PRINTED",
                "exception_type": None
            }
        else:
            return {
                "decision": "SKIP",
                "final_qty": printed_qty,
                "reason": "NON_LB_HANDWRITTEN_GT_PRINTED",
                "exception_type": "HANDWRITTEN_EXCEEDS_PRINTED"
            }


def apply_organic_chicken_rule(row: pd.Series) -> Dict[str, Any]:
    """
    Handle Organic Chicken special case:
    When Picked < System (residual): Now unified TORECREATE back to zero + try to callback in VL02N.
    """
    handwritten_qty = float(row.get("picked_qty", 0) or 0)
    printed_qty = float(row.get("order_qty", 0) or 0)
    material = str(row.get("article", "") or "").strip()
    
    if handwritten_qty < printed_qty:
        residual_qty = printed_qty - handwritten_qty
        return {
            "decision": "PROCEED",
            "final_qty": handwritten_qty,
            "residual_qty": residual_qty,
            "reason": "ORGANIC_CHICKEN_RESIDUAL",
            "exception_type": "ORGANIC_CHICKEN_RESIDUAL",
            "needs_manual_merge": True
        }
    else:
        return {
            "decision": "PROCEED",
            "final_qty": handwritten_qty,
            "reason": "ORGANIC_CHICKEN_NORMAL",
            "exception_type": None
        }


def parse_first_number(text: str) -> float:
    """Parse first number from text (for Message 150 handling)"""
    import re
    match = re.search(r'[\d,]+\.?\d*', text)
    if match:
        try:
            # Handle comma as decimal separator
            num_str = match.group().replace(',', '.')
            return float(num_str)
        except ValueError:
            pass
    return 0.0


def bump(counter: Dict[str, int], key: str):
    """Helper to increment exception counter"""
    counter[key] = counter.get(key, 0) + 1



def update_dif_column(df: pd.DataFrame, ob: str, item: str, diff_value: float):
    """更新Dif列的值"""
    mask = (df["OB"].astype(str).str.strip() == str(ob).strip()) & \
           (df["Item"].astype(str).str.strip() == str(item).strip())
    
    if mask.any():
        df.loc[mask, "Dif"] = f"{diff_value:.3f}"
        print(f"  ✓ 更新Dif列: OB={ob}, Item={item}, Dif={diff_value:.3f}")
        return True
    return False

def out_row(row: pd.Series, status: str, code: str = "", msg: str = "", **kwargs) -> Dict[str, Any]:
    """Create output row for logging"""
    result = {
        "to": str(row.get("to", "")),
        "item": str(row.get("item", "")),
        "article": str(row.get("article", "")),
        "picked_qty": float(row.get("picked_qty", 0)),
        "order_qty": float(row.get("order_qty", 0)),
        "status": status,
        "code": code,
        "message": msg,
        "timestamp": pd.Timestamp.now().isoformat()
    }
    result.update(kwargs)
    return result


def run_loop2_adjust_dn(*, dataframe: Optional[pd.DataFrame] = None, config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Clean Loop2 - Adjust DN Quantities
    
    Core responsibilities:
    1. Read run_log data (filter to_recreate==True)
    2. Apply UOM rules (LB vs non-LB, Organic special cases)
    3. LT21 lookup for DN/POSNR
    4. VL02N: open_dn → locate_item → set_lfimg (handle Msg150) → save
    5. Log results to run_log
    
    Args:
        dataframe: Optional dataframe input (for testing)
        config: Configuration dict with env, warehouse, etc.
        
    Returns:
        Summary dict with counts and exceptions
    """
    env = config.get("env", "ECQ")
    dry_run = bool(config.get("guards", {}).get("dry_run", False))
    warehouse = config.get("warehouse_default", "SC1")
    
    log.info(f"Starting Loop2 - Adjust DN Quantities (env={env}, dry_run={dry_run})")
    
    # 1) Read input data
    if dataframe is not None:
        df = dataframe.copy()
        log.info("Using provided dataframe")
    else:
        df = read_run_log(env)
        if df is None or df.empty:
            log.warning("No data to process")
            return {"total": 0, "success": 0, "failed": 0, "skipped": 0, "exceptions_by_code": {}}
        log.info(f"Read {len(df)} records from run log")
    
    # Filter to only TORECREATE records and deduplicate
    if "to_recreate" not in df.columns:
        log.error("Missing 'to_recreate' column in input data")
        return {"total": 0, "success": 0, "failed": 0, "skipped": 0, "exceptions_by_code": {}}
    
    todo = df[df["to_recreate"] == True].copy()
    if todo.empty:
        log.info("No TORECREATE records to process")
        return {"total": 0, "success": 0, "failed": 0, "skipped": 0, "exceptions_by_code": {}}
    
    # Deduplicate by DN+POSNR+article
    todo = todo.drop_duplicates(subset=["ob", "posnr_hint", "article"], keep="last")
    total = len(todo)
    
    log.info(f"Processing {total} TORECREATE records")
    
    # Initialize counters
    success = failed = skipped = 0
    exceptions: Dict[str, int] = {}
    results: List[Dict[str, Any]] = []
    
    current_vbeln = None
    session = None
    
    try:
        for idx, row in todo.iterrows():
            try:
                to_number = str(row["to"])
                to_item = str(row["item"])
                article = str(row.get("article", "")).strip()
                posnr_hint = str(row.get("posnr_hint", "")).strip()
                
                log.debug(f"Processing TO={to_number}, Item={to_item}, Article={article}")
                
                # Apply business rules
                material = article
                if _is_organic_chicken(material):
                    verdict = apply_organic_chicken_rule(row)
                else:
                    verdict = apply_uom_rule(row)
                
                if verdict["decision"] == "SKIP":
                    skipped += 1
                    bump(exceptions, verdict["exception_type"])
                    results.append(out_row(row, "SKIP", verdict["exception_type"], verdict["reason"]))
                    continue
                
                final_qty = verdict["final_qty"]
                
                # LT21 lookup for DN/POSNR if not already available
                if not row.get("ob") or not row.get("posnr_hint"):
                    print(f"[DEBUG] Missing DN info, performing LT21 lookup for TO={to_number}, Item={to_item}")
                    lt21_result = get_delivery(to_number, to_item, warehouse)
                    if not lt21_result["success"]:
                        # Enhanced error handling: try alternative lookup methods
                        print(f"[WARNING] Primary LT21 lookup failed: {lt21_result['message']}")
                        
                        # Try alternative lookup with different field paths
                        try:
                            from src.services.lt21 import get_dn_item_by_to
                            alt_result = get_dn_item_by_to(to_number, to_item, warehouse)
                            if alt_result["success"]:
                                print(f"[INFO] Alternative LT21 lookup successful")
                                vbeln = alt_result["ob"]
                                posnr = alt_result["posnr"]
                            else:
                                raise Exception(f"Alternative lookup also failed: {alt_result['message']}")
                        except Exception as alt_e:
                            print(f"[ERROR] All LT21 lookup methods failed: {alt_e}")
                            failed += 1
                            bump(exceptions, "LT21_LOOKUP_FAILED")
                            results.append(out_row(row, "FAIL", "LT21_LOOKUP_FAILED", 
                                                 f"Primary: {lt21_result['message']}, Alternative: {str(alt_e)}"))
                            continue
                    else:
                        vbeln = lt21_result["vbeln"]
                        posnr = lt21_result["posnr"]
                else:
                    vbeln = str(row["ob"])
                    posnr = str(row["posnr_hint"]).zfill(6)
                    print(f"[DEBUG] Using existing DN info: VBELN={vbeln}, POSNR={posnr}")
                
                # VL02N processing
                if dry_run:
                    log.info(f"[DRY RUN] Would process DN={vbeln}, POSNR={posnr}, Qty={final_qty}")
                    success += 1
                    results.append(out_row(row, "DRY_RUN", "SUCCESS", f"Would set {final_qty}", final_qty=final_qty))
                    continue
                
                # Get session if needed
                if session is None:
                    session = get_session()
                
                # Switch DN if needed
                if current_vbeln != vbeln:
                    if current_vbeln:
                        save_if_possible(session)
                    open_dn(session, vbeln)
                    ensure_item_overview(session)
                    current_vbeln = vbeln
                
                # Locate item with enhanced error handling and Ctrl+F search
                try:
                    # Get item number from Excel data for Ctrl+F search
                    item_number = str(row.get("posnr_hint", "")).strip()
                    if not item_number:
                        # Fallback to posnr if posnr_hint is not available
                        item_number = posnr
                    
                    print(f"[DEBUG] Using item_number={item_number} for Ctrl+F search")
                    
                    positioned = select_item_by_posnr_or_article(session, posnr, article)
                    if not positioned:
                        # Enhanced error handling: try alternative positioning methods with Ctrl+F
                        print(f"[WARNING] Primary item positioning failed for POSNR={posnr}, Article={article}")
                        
                        # Try alternative positioning methods with Ctrl+F search
                        try:
                            from src.services.vl02n import locate_item
                            method = locate_item(session, article, item_number)
                            if method:
                                print(f"[INFO] Alternative positioning successful using method: {method}")
                                positioned = True
                            else:
                                raise Exception("Alternative positioning also failed")
                        except Exception as pos_e:
                            print(f"[ERROR] All positioning methods failed: {pos_e}")
                            failed += 1
                            bump(exceptions, "CANNOT_LOCATE_LINE")
                            results.append(out_row(row, "FAIL", "CANNOT_LOCATE_LINE", 
                                                 f"Could not locate item {posnr}/{article}. Primary failed, Alternative: {str(pos_e)}"))
                            continue
                except Exception as e:
                    print(f"[ERROR] Item positioning error: {e}")
                    failed += 1
                    bump(exceptions, "POSITIONING_ERROR")
                    results.append(out_row(row, "FAIL", "POSITIONING_ERROR", f"Positioning error: {str(e)}"))
                    continue
                
                # Enter detail and set quantity with enhanced error handling
                try:
                    open_item_detail(session)
                    set_lfimg(session, final_qty)
                    
                    # Handle Message 150 with enhanced parsing
                    msg = press_enter_get_status(session)
                    if msg.get("number") == "150":
                        allow_qty = parse_first_number(msg.get("text", ""))
                        if allow_qty > 0:
                            set_lfimg(session, allow_qty)
                            msg = press_enter_get_status(session)
                            delta_qty = final_qty - allow_qty
                            results.append(out_row(row, "PARTIAL", "150", msg.get("text", ""), 
                                                 final_qty=allow_qty, delta_qty=delta_qty))
                        else:
                            results.append(out_row(row, "FAIL", "150_PARSE_ERROR", msg.get("text", ""), final_qty=final_qty))
                            failed += 1
                            bump(exceptions, "MSG150_PARSE_ERROR")
                            back_to_overview(session)
                            continue
                    else:
                        results.append(out_row(row, "OK", "SUCCESS", msg.get("text", ""), final_qty=final_qty))
                    
                    back_to_overview(session)
                    success += 1
                    
                except Exception as qty_e:
                    print(f"[ERROR] Quantity setting error: {qty_e}")
                    failed += 1
                    bump(exceptions, "QUANTITY_SETTING_ERROR")
                    results.append(out_row(row, "FAIL", "QUANTITY_SETTING_ERROR", f"Quantity setting error: {str(qty_e)}"))
                    
                    # Try to recover by going back to overview
                    try:
                        back_to_overview(session)
                    except:
                        pass
                    continue
                
                # Log exception details if applicable
                if verdict.get("exception_type"):
                    results[-1].update({
                        "exception_type": verdict["exception_type"],
                        "residual_qty": verdict.get("residual_qty"),
                        "needs_manual_merge": verdict.get("needs_manual_merge", False)
                    })
                
            except Exception as e:
                failed += 1
                bump(exceptions, "SYSTEM_ERROR")
                results.append(out_row(row, "FAIL", "SYSTEM_ERROR", str(e)))
                log.error(f"Error processing TO={to_number}, Item={to_item}: {e}")
                
                # Ensure we're back to overview for next iteration
                try:
                    if session:
                        back_to_overview(session)
                except:
                    pass
        
        # Save final DN if any
        if current_vbeln and session:
            save_if_possible(session)
        
        # Write results to run log
        if results:
            append_loop2_results(results, env)
        
        summary = {
            "total": total,
            "success": success,
            "failed": failed,
            "skipped": skipped,
            "exceptions_by_code": exceptions
        }
        
        log.info(f"Loop2 completed: {summary}")
        return summary
        
    except Exception as e:
        log.error(f"Loop2 failed with system error: {e}")
        return {
            "total": total,
            "success": success,
            "failed": failed + 1,  # Count this as a failure
            "skipped": skipped,
            "exceptions_by_code": {**exceptions, "SYSTEM_ERROR": exceptions.get("SYSTEM_ERROR", 0) + 1}
        }