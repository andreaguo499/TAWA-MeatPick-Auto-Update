# services/lt11.py
from typing import Dict, Any
import time
import traceback
from .sap_session import get_session, status_text, wait_ready, enter_tcode, find_safe, dismiss_popup_if_any, finalize_and_read_status
from src.utils.types import Result

def _open_lt11_item(session, to_number: str, to_item: str, lgnum: str, to_item_width: int = None):
    """
    Unified function to navigate from LT11 initial screen to detail screen.
    This ensures the detail screen is loaded before attempting to access fields like NISTA.
    """
    # Get TO item width from config if not provided
    if to_item_width is None:
        try:
            import yaml
            from pathlib import Path
            cfg = yaml.safe_load(Path("config/config.yml").read_text(encoding="utf-8"))
            to_item_width = cfg.get("lt11_to_item_width", 4)
        except Exception:
            to_item_width = 4
    
    # Clear screen and enter LT11 (to avoid leftover data from the previous run)
    enter_tcode(session, "LT11")

    # Normalize: The TO Item in many systems is a 4-digit number with left-padded zeros
    to_item = str(to_item).strip()
    if to_item_width and to_item.isdigit():
        to_item = to_item.zfill(to_item_width)

    # Fill in the required fields on the initial screen
    find_safe(session, "wnd[0]/usr/txtLTAK-TANUM").text = str(to_number).strip()
    find_safe(session, "wnd[0]/usr/txtRL03T-TAPOS").text = to_item
    find_safe(session, "wnd[0]/usr/ctxtLTAK-LGNUM").text = str(lgnum).strip()

    # Optional: Ensure "Pick + transfer" is selected
    try:
        find_safe(session, "wnd[0]/usr/radRL03T-QENTR").select()
    except Exception:
        pass

    # Execute to navigate to the detail screen
    session.findById("wnd[0]").sendVKey(0)  # Enter/F8

    # Guard: Wait until the quantity field on the detail screen appears
    try:
        _ = find_safe(session, "wnd[0]/usr/txtLTAP-NISTA", timeout=2.0)
    except Exception:
        msg = session.findById("wnd[0]/sbar").Text
        raise RuntimeError(f"LT11 did not open item screen. "
                           f"to_number='{to_number}', to_item='{to_item}', lgnum='{lgnum}', status='{msg}'")

def check_already_confirmed(session) -> Dict[str, Any]:
    """
    Check if transfer order is already confirmed
    
    Returns:
        dict: If confirmed, returns status information, otherwise returns None
    """
    try:
        current_status = status_text(session)
        if "already confirmed" in current_status.lower():
            return {
                "success": True,
                "code": "TO_ALREADY_CONFIRMED",
                "message": current_status,
                "severity": "INFO"
            }
    except Exception:
        pass
    return None

def confirm_post(to_number: str, to_item: str, warehouse: str, qty: float) -> dict:
    """
    POST: "Normal confirmation" when ordered = picked
    According to VBA script: No difference indicator set, Actual Qty = ordered quantity
    """
    # Check if in dry-run mode
    try:
        import yaml
        from pathlib import Path
        cfg = yaml.safe_load(Path("config/config.yml").read_text(encoding="utf-8"))
        if cfg.get("guards", {}).get("dry_run", False):
            from .sap_fake import simulate_dry_run_result
            print(f"[DRY RUN] LT11 confirm_post: TO={to_number}, Item={to_item}, Warehouse={warehouse}, Qty={qty}")
            return {
                "success": True,
                "code": "TO_CONFIRMED",
                "message": "Simulated confirmation success - DRY RUN",
                "severity": "INFO"
            }
    except Exception:
        pass  # Continue with real SAP call
    
    try:
        session = get_session()
        enter_tcode(session, "LT11")
        
        # Fill TO information
        find_safe(session, 'wnd[0]/usr/txtLTAK-TANUM').text = str(to_number)
        find_safe(session, 'wnd[0]/usr/txtRL03T-TAPOS').text = str(to_item)
        find_safe(session, 'wnd[0]/usr/ctxtLTAK-LGNUM').text = warehouse
        find_safe(session, 'wnd[0]/usr/cmbRL03T-DUNKL').key = "H"
        find_safe(session, 'wnd[0]/usr/ctxtRL03T-EINLM').text = "1"
        find_safe(session, 'wnd[0]/usr/radRL03T-QENTR').setFocus()
        find_safe(session, 'wnd[0]/tbar[0]/btn[0]').press()  # Execute

        # Check if already confirmed
        already_confirmed = check_already_confirmed(session)
        if already_confirmed:
            return already_confirmed

        # POST mode: no difference indicator set, directly fill quantity
        fld = find_safe(session, 'wnd[0]/usr/txtLTAP-NISTA')
        fld.setFocus()
        fld.text = str(qty)
        fld.caretPosition = 1
        session.FindById('wnd[0]').sendVKey(0)  # Enter
        dismiss_popup_if_any(session)

        # Multiple confirmations and returns
        for _ in range(3):
            session.FindById('wnd[0]').sendVKey(0)

        # Return and read status
        try:
            session.FindById('wnd[0]/tbar[0]/btn[3]').press()  # Back
        except Exception:
            pass

        result = finalize_and_read_status(session)
        return {
            "success": result.get("success", False),
            "code": result.get("code", "UNKNOWN"),
            "message": result.get("message", "Unknown error"),
            "severity": result.get("severity", "ERROR")
        }
    except Exception as e:
        return {
            "success": False,
            "code": "UI_OR_RUNTIME",
            "message": str(e),
            "severity": "ERROR"
        }

def confirm_with_diff(to_number: str, to_item: str, warehouse: str, picked_qty: float) -> dict:
    """
    POSTWITHDIF/TORECREATE: Difference confirmation for any quantity mismatch
    - Used when picked < ordered (POSTWITHDIF)
    - Used when picked > ordered (TORECREATE)
    Following VBA script: Set difference indicator, Actual Qty = picked quantity
    """
    # Check if in dry-run mode
    try:
        import yaml
        from pathlib import Path
        cfg = yaml.safe_load(Path("config/config.yml").read_text(encoding="utf-8"))
        if cfg.get("guards", {}).get("dry_run", False):
            print(f"[DRY RUN] LT11 confirm_with_diff: TO={to_number}, Item={to_item}, Warehouse={warehouse}, Qty={picked_qty}")
            return {
                "success": True,
                "code": "TO_CONFIRMED",
                "message": "Simulated difference confirmation success - DRY RUN",
                "severity": "INFO"
            }
    except Exception:
        pass  # Continue with real SAP call
    
    try:
        session = get_session()
        enter_tcode(session, "LT11")
        
        # Fill TO information
        find_safe(session, 'wnd[0]/usr/txtLTAK-TANUM').text = str(to_number)
        find_safe(session, 'wnd[0]/usr/txtRL03T-TAPOS').text = str(to_item)
        find_safe(session, 'wnd[0]/usr/ctxtLTAK-LGNUM').text = warehouse
        find_safe(session, 'wnd[0]/usr/cmbRL03T-DUNKL').key = "H"
        find_safe(session, 'wnd[0]/usr/ctxtRL03T-EINLM').text = "1"
        find_safe(session, 'wnd[0]/usr/radRL03T-QENTR').setFocus()
        find_safe(session, 'wnd[0]/tbar[0]/btn[0]').press()  # Execute

        # Check if already confirmed
        already_confirmed = check_already_confirmed(session)
        if already_confirmed:
            return already_confirmed

        # Set difference indicator & posting type
        find_safe(session, 'wnd[0]/usr/ctxtLTAP-KZDIF').text = "2"
        find_safe(session, 'wnd[0]/usr/ctxtRL03T-NQUIT').text = "S"

        # Actual quantity = picked quantity
        fld = find_safe(session, 'wnd[0]/usr/txtLTAP-NISTA')
        fld.setFocus()
        fld.text = str(picked_qty)
        fld.caretPosition = 3
        session.FindById('wnd[0]').sendVKey(0)

        # Handle difference confirmation popup
        dismiss_popup_if_any(session)

        for _ in range(2):
            session.FindById('wnd[0]').sendVKey(0)

        result = finalize_and_read_status(session)
        return {
            "success": result.get("success", False),
            "code": result.get("code", "UNKNOWN"),
            "message": result.get("message", "Unknown error"),
            "severity": result.get("severity", "ERROR")
        }
    except Exception as e:
        return {
            "success": False,
            "code": "UI_OR_RUNTIME",
            "message": str(e),
            "severity": "ERROR"
        }

def confirm_zero(to_number: str, to_item: str, warehouse: str) -> dict:
    """
    DEPRECATED: Previously used for TORECREATE cases
    Now TORECREATE uses confirm_with_diff with actual picked quantity
    This function kept for backward compatibility only
    """
    # Check if in dry-run mode
    try:
        import yaml
        from pathlib import Path
        cfg = yaml.safe_load(Path("config/config.yml").read_text(encoding="utf-8"))
        if cfg.get("guards", {}).get("dry_run", False):
            print(f"[DRY RUN] LT11 confirm_zero: TO={to_number}, Item={to_item}, Warehouse={warehouse}")
            return {
                "success": True,
                "code": "TO_CONFIRMED",
                "message": "Simulated zero confirmation success - DRY RUN",
                "severity": "INFO"
            }
    except Exception:
        pass  # Continue with real SAP call
    
    try:
        session = get_session()
        enter_tcode(session, "LT11")
        
        # Fill TO information
        find_safe(session, 'wnd[0]/usr/txtLTAK-TANUM').text = str(to_number)
        find_safe(session, 'wnd[0]/usr/txtRL03T-TAPOS').text = str(to_item)
        find_safe(session, 'wnd[0]/usr/ctxtLTAK-LGNUM').text = warehouse
        find_safe(session, 'wnd[0]/usr/cmbRL03T-DUNKL').key = "H"
        find_safe(session, 'wnd[0]/usr/ctxtRL03T-EINLM').text = "1"
        find_safe(session, 'wnd[0]/usr/radRL03T-QENTR').setFocus()
        find_safe(session, 'wnd[0]/tbar[0]/btn[0]').press()  # Execute
        
        # Check if already confirmed
        already_confirmed = check_already_confirmed(session)
        if already_confirmed:
            return already_confirmed
        
        # Set difference indicator & posting type
        find_safe(session, 'wnd[0]/usr/ctxtLTAP-KZDIF').text = "2"
        find_safe(session, 'wnd[0]/usr/ctxtRL03T-NQUIT').text = "S"
        
        # Actual Qty = 0
        fld = find_safe(session, 'wnd[0]/usr/txtLTAP-NISTA')
        fld.setFocus()
        fld.text = "0"
        fld.caretPosition = 3
        session.FindById('wnd[0]').sendVKey(0)
        
        # Handle difference confirmation popup
        dismiss_popup_if_any(session)
        
        for _ in range(2):
            session.FindById('wnd[0]').sendVKey(0)

        result = finalize_and_read_status(session)
        return {
            "success": result.get("success", False),
            "code": result.get("code", "UNKNOWN"),
            "message": result.get("message", "Unknown error"),
            "severity": result.get("severity", "ERROR")
        }
    except Exception as e:
        return {
            "success": False,
            "code": "UI_OR_RUNTIME",
            "message": str(e),
            "severity": "ERROR"
        }

# Alias functions to match orchestrator expectations
def confirm_postwithdif(to_number: str, to_item: str, warehouse: str, picked_qty: float) -> dict:
    """
    POSTWITHDIF: Alias for confirm_with_diff to match orchestrator expectations
    """
    return confirm_with_diff(to_number, to_item, warehouse, picked_qty)

def confirm_torecreate(to_number: str, to_item: str, warehouse: str) -> dict:
    """
    TORECREATE: Alias for confirm_zero to match orchestrator expectations
    """
    return confirm_zero(to_number, to_item, warehouse)