from typing import Dict, Any, List, Tuple
import traceback
import time
from decimal import Decimal
from .sap_session import get_session, enter_tcode, find_safe, finalize_and_read_status
from src.utils.types import Result

def get_delivery(to_number: str, to_item: str | int, warehouse: str = "SC1") -> Dict[str, Any]:
    """
    Get delivery number and position from TO using LT21.
    
    Args:
        to_number: Transfer order number
        to_item: TO item number  
        warehouse: Warehouse code (default: SC1)
        
    Returns:
        Dict with success, vbeln, posnr, message
    """
    try:
        vbeln, posnr = get_delivery_by_to(to_number, to_item)
        return {
            "success": True,
            "vbeln": vbeln,
            "posnr": posnr,
            "message": f"Found DN: {vbeln}, Item: {posnr}"
        }
    except Exception as e:
        return {
            "success": False,
            "vbeln": "",
            "posnr": "",
            "message": str(e)
        }


def get_delivery_by_to(to_number: str, to_item: str | int) -> Tuple[str, str]:
    """
    Looks up the Outbound Delivery (VBELN) and POSNR from a TO+Item using LT21.
    Returns (vbeln, posnr_6digits); throws an exception on failure.
    """
    session = get_session()
    
    # Accept any popups before switching transactions
    _accept_popup_if_any(session)
    
    enter_tcode(session, "LT21")
    
    # Wait for transaction to switch to LT21
    _wait_tcode(session, "LT21")
    
    # Accept any popups after transaction switch
    _accept_popup_if_any(session)
    
    # Focus and maximize the main window to ensure we're in the right context
    try:
        wnd0 = session.findById("wnd[0]", False)
        if wnd0:
            wnd0.setFocus()
            wnd0.maximize()
    except:
        pass

    # Try different field paths for TO number
    to_field_found = False
    for to_path in ("wnd[0]/usr/ctxtLTAK-TANUM", "wnd[0]/usr/txtLTAK-TANUM"):
        try:
            find_safe(session, to_path).text = str(to_number)
            to_field_found = True
            break
        except:
            continue
    
    if not to_field_found:
        raise RuntimeError(f"Could not find TO number field in LT21")
    
    # Try different field paths for TO item
    item_field_found = False
    for item_path in ("wnd[0]/usr/txtRL03T-TAPOS", "wnd[0]/usr/ctxtRL03T-TAPOS"):
        try:
            find_safe(session, item_path).text = str(int(to_item))
            item_field_found = True
            break
        except:
            continue
    
    if not item_field_found:
        raise RuntimeError(f"Could not find TO item field in LT21")
    find_safe(session, "wnd[0]").sendVKey(0)  # Enter
    
    # Wait for the query to complete
    time.sleep(1)

    # Method 1: Direct field (may exist under different themes/languages)
    vbeln = ""
    for pid in ("wnd[0]/usr/txtLIKP-VBELN", "wnd[0]/usr/ctxtLIKP-VBELN"):
        try:
            fld = session.FindById(pid, False)
            if fld and fld.text.strip():
                vbeln = fld.text.strip()
                break
        except:
            continue

    # Method 2 (Fallback): Read VBELN/VBELP from the first row of the on-screen table
    if not vbeln:
        grid = None
        try:
            grid = session.FindById("wnd[0]/usr", False)
        except:
            pass

        # Search for a GuiGridView/GuiTableControl
        def _find_tbl(node):
            if not node: return None
            try:
                tid = node.Id.lower()
                ttp = getattr(node, "Type", "")
                if "tbl" in tid or ttp.endswith("GuiGridView") or ttp.endswith("GuiTableControl"):
                    return node
            except:
                pass
            try:
                children_count = getattr(node.Children, "Count", 0)
                for i in range(children_count):
                    try:
                        child = node.Children(i)
                        got = _find_tbl(child)
                        if got: return got
                    except:
                        continue
            except:
                pass
            return None

        tbl = _find_tbl(grid)
        if tbl:
            def _getc(r, name):
                try:
                    return str(tbl.GetCellValue(r, name)).strip()
                except:
                    return ""
            rows = getattr(tbl, "RowCount", 0)
            for r in range(rows):
                vb = _getc(r, "VBELN") or _getc(r, "DELIV_NUMB")
                vp = _getc(r, "VBELP") or _getc(r, "POSNR")
                if vb:
                    vbeln = vb
                    posnr = vp
                    break

    if not vbeln:
        raise RuntimeError(f"LT21 no VBELN for TO {to_number}-{to_item}")

    posnr = (str(int(to_item)).rjust(6, "0")) if 'posnr' not in locals() or not posnr else str(posnr).rjust(6, "0")
    
    # Clean up: Accept any popups and ensure we're back to main window
    _accept_popup_if_any(session)
    
    return vbeln, posnr

def _accept_popup_if_any(session):
    """Accept any popup windows that might be blocking the session"""
    try:
        w1 = session.findById("wnd[1]", False)
        if w1:
            for bid in ("wnd[1]/usr/btnSPOP-OPTION1", "wnd[1]/tbar[0]/btn[0]"):
                b = session.findById(bid, False)
                if b:
                    try: 
                        b.press()
                        time.sleep(0.5)  # Wait for popup to close
                        return
                    except: 
                        pass
    except:
        pass

def _wait_tcode(session, tcode: str, timeout: float = 8.0):
    """Wait for transaction code to switch"""
    end = time.time() + timeout
    while time.time() < end:
        if session.Info.Transaction.upper() == tcode.upper():
            return
        time.sleep(0.2)
    raise RuntimeError(f"Timeout waiting for {tcode}, current={session.Info.Transaction}")

def clean_number_format(value: str) -> str:
    """
    Clean number format, handling decimal points, commas, spaces, scientific notation, etc. in Excel
    
    Args:
        value: Original number string
        
    Returns:
        Cleaned number string
    """
    if not value or str(value).strip() == '':
        return ''
    
    try:
        # Convert to string and remove spaces
        clean_value = str(value).strip()
        
        # Preprocessing: remove thousands separator (comma)
        clean_value = clean_value.replace(',', '')
        
        # Use Decimal to handle various number formats
        decimal_value = Decimal(clean_value)
        
        # Convert to integer (remove decimal part)
        int_value = int(decimal_value)
        
        return str(int_value)
    except Exception as e:
        # If conversion fails, return original value
        print(f"[WARNING] Failed to clean number format '{value}': {e}")
        return str(value).strip()

def wait_for_element_exists(session, element_path: str, max_wait_seconds: int = 5, check_interval: float = 0.5) -> bool:
    """
    Wait for specified control element to exist
    
    Args:
        session: SAP session
        element_path: Control element path
        max_wait_seconds: Maximum wait time (seconds)
        check_interval: Check interval (seconds)
        
    Returns:
        True if element exists, False if timeout
    """
    start_time = time.time()
    
    while time.time() - start_time < max_wait_seconds:
        try:
            element = session.FindById(element_path)
            # If control found, check if it's visible and has content
            if hasattr(element, 'text') and element.text.strip():
                return True
        except Exception:
            pass
        
        time.sleep(check_interval)
    
    return False

def wait_for_field_content(session, field_path: str, max_attempts: int = 10, interval: float = 0.5) -> bool:
    """
    Poll and wait for field to have content (as suggested by user)
    
    Args:
        session: SAP session
        field_path: Field path
        max_attempts: Maximum polling attempts
        interval: Polling interval (seconds)
        
    Returns:
        True if field has content, False if timeout
    """
    for attempt in range(max_attempts):
        try:
            element = session.FindById(field_path)
            if element.Text.strip():
                return True
        except Exception:
            pass
        
        if attempt < max_attempts - 1:  # Not the last attempt
            time.sleep(interval)
    
    return False

def check_alternative_field_ids(session, base_path: str) -> str:
    """
    Check alternative field IDs (for debugging control path issues)
    
    Args:
        session: SAP session
        base_path: Base path (e.g., 'wnd[0]/usr/txtLTAP-VBELN')
        
    Returns:
        Actually available field path
    """
    # Possible alternative paths
    alternative_paths = [
        base_path,
        base_path.replace('LTAP-VBELN', 'RL03T-VBELN'),
        base_path.replace('LTAP-POSNR', 'RL03T-POSNR'),
        base_path.replace('txt', 'ctxt'),
        base_path.replace('usr/', 'usr/subSUB_AREA:SAPLTOAS:0100/'),
    ]
    
    for path in alternative_paths:
        try:
            element = session.FindById(path)
            if hasattr(element, 'Text'):
                return path
        except Exception:
            continue
    
    return base_path  # Return original path

def jump_to_vl02n_from_lt21(session, vbeln: str, posnr: str) -> dict:
    """
    Jump from LT21 to VL02N (dual path implementation)
    
    Args:
        session: SAP session
        vbeln: DN number
        posnr: DN item number
        
    Returns:
        dict: Jump result
    """
    try:
        # Primary path: Set VBELN field focus → F2 → Wait for popup
        print(f"[INFO] Attempting primary path: VBELN focus → F2 → wait for popup")
        
        # Set VBELN field focus
        try:
            vbeln_element = find_safe(session, 'wnd[0]/usr/txtLTAP-VBELN')
            vbeln_element.SetFocus()
            vbeln_element.caretPosition = 4  # Set cursor position
            print(f"[DEBUG] VBELN field focused, caret position set to 4")
        except Exception as e:
            print(f"[WARNING] Failed to focus VBELN field: {e}")
            return {"success": False, "code": "FOCUS_ERROR", "message": f"Cannot focus VBELN field: {e}"}
        
        # Send F2 key
        session.FindById('wnd[0]').sendVKey(2)  # F2
        print(f"[DEBUG] F2 key sent")
        
        # Wait for popup to appear (wnd[1])
        popup_appeared = wait_for_element_exists(session, 'wnd[1]', max_wait_seconds=3, check_interval=0.2)
        
        if popup_appeared:
            print(f"[SUCCESS] Popup window appeared, using primary path")
            
            # Find RV50A-POSNR field
            try:
                posnr_element = find_safe(session, 'wnd[1]/usr/ctxtRV50A-POSNR', retries=2, sleep=0.1)
                posnr_element.text = posnr
                posnr_element.caretPosition = 2
                print(f"[DEBUG] POSNR field filled: {posnr}")
                
                # Send Enter to confirm
                session.FindById('wnd[1]').sendVKey(0)  # Enter
                print(f"[DEBUG] Enter key sent in popup")
                
                # Wait to return to main window
                time.sleep(1)
                
                return {
                    "success": True,
                    "code": "PRIMARY_PATH_SUCCESS",
                    "message": f"Successfully jumped to VL02N via primary path (F2 popup)"
                }
                
            except Exception as e:
                print(f"[WARNING] Failed to find RV50A-POSNR in popup: {e}")
                # Continue trying fallback path
        else:
            print(f"[INFO] Popup did not appear within 3 seconds, trying fallback path")
        
        # Fallback path: Direct /nVL02N input delivery number
        print(f"[INFO] Attempting fallback path: direct /nVL02N")
        
        try:
            # Enter VL02N
            enter_tcode(session, "VL02N")
            print(f"[DEBUG] Entered VL02N transaction")
            
            # Fill delivery number
            vbeln_field = find_safe(session, 'wnd[0]/usr/ctxtLIKP-VBELN')
            vbeln_field.text = vbeln
            print(f"[DEBUG] Filled VBELN field: {vbeln}")
            
            # Send Enter
            session.FindById('wnd[0]').sendVKey(0)  # Enter
            print(f"[DEBUG] Enter key sent in VL02N")
            
            # Wait to enter VL02N main interface
            time.sleep(2)
            
            # Check if successfully entered VL02N with enhanced validation
            try:
                # Wait for VL02N to fully load
                time.sleep(2)
                
                # Try multiple approaches to verify VL02N entry
                vl02n_indicators = [
                    'wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM',
                    'wnd[0]/usr/ctxtLIKP-VBELN',
                    'wnd[0]/usr/tabsTAXI_TABSTRIP_OVERVIEW',
                    'wnd[0]/usr/tabsTAXI_TABSTRIP_HEADER'
                ]
                
                vl02n_verified = False
                for indicator in vl02n_indicators:
                    try:
                        find_safe(session, indicator, retries=1, sleep=0.3)
                        print(f"[SUCCESS] VL02N verified via indicator: {indicator}")
                        vl02n_verified = True
                        break
                    except:
                        continue
                
                if vl02n_verified:
                    return {
                        "success": True,
                        "code": "FALLBACK_PATH_SUCCESS", 
                        "message": f"Successfully jumped to VL02N via fallback path (direct /nVL02N)"
                    }
                else:
                    # Check current transaction
                    current_tcode = session.Info.Transaction
                    print(f"[WARNING] VL02N indicators not found, current transaction: {current_tcode}")
                    
                    if current_tcode.upper() == "VL02N":
                        return {
                            "success": True,
                            "code": "FALLBACK_PATH_SUCCESS", 
                            "message": f"Successfully entered VL02N (transaction verified: {current_tcode})"
                        }
                    else:
                        raise Exception(f"Not in VL02N transaction, current: {current_tcode}")
                
            except Exception as e:
                print(f"[ERROR] Failed to enter VL02N main interface: {e}")
                return {
                    "success": False,
                    "code": "VL02N_ENTRY_FAILED",
                    "message": f"Failed to enter VL02N main interface: {e}"
                }
                
        except Exception as e:
            print(f"[ERROR] Fallback path failed: {e}")
            return {
                "success": False,
                "code": "FALLBACK_PATH_FAILED",
                "message": f"Fallback path failed: {e}"
            }
            
    except Exception as e:
        return {
            "success": False,
            "code": "JUMP_ERROR",
            "message": f"Error in jump_to_vl02n_from_lt21: {e}"
        }

def _set_to_and_execute(session, to_no: str, to_item: str, warehouse="SC1"):
    """Set TO number and execute following exact VBA script logic"""
    # Follow exact VBA script: LTAK-TANUM, RL03T-TAPOS, LTAK-LGNUM
    session.FindById("wnd[0]/usr/txtLTAK-TANUM").Text = str(to_no)
    session.FindById("wnd[0]/usr/txtRL03T-TAPOS").Text = str(to_item)
    session.FindById("wnd[0]/usr/ctxtLTAK-LGNUM").Text = warehouse
    
    # Set focus on warehouse field and set caret position (exact VBA logic)
    session.FindById("wnd[0]/usr/ctxtLTAK-LGNUM").SetFocus()
    session.FindById("wnd[0]/usr/ctxtLTAK-LGNUM").caretPosition = 3
    
    # Execute
    session.FindById("wnd[0]").sendVKey(0)

def _select_item_row_and_open(session, tapos: str):
    """Select item row in LT21 table and open detail view"""
    tapos6 = f"{int(tapos):06d}"

    # Compatible with multiple overview table IDs
    grid = None
    for gid in [
        "wnd[0]/usr/tabsTAXI_TABSTRIP_OVERVIEW/tabpT\\01/ssubSUBSCREEN_BODY:SAPML03T:1100/tblSAPML03TTC_1100",
        "wnd[0]/usr/tabsTAXI_TABSTRIP_OVERVIEW/tabpT\\01/ssubSUBSCREEN_BODY:SAPMV50A:1102/tblSAPMV50ATC_LIPS_OVER",
        "wnd[0]/usr/tabsTAXI_TABSTRIP_OVERVIEW/tabpT\\01/ssubSUBSCREEN_BODY:SAPMV50A:1104/tblSAPMV50ATC_LIPS_PICK",
    ]:
        try:
            grid = session.FindById(gid)
            break
        except:
            continue
    if grid is None:
        raise Exception("LT21_ITEM_GRID_NOT_FOUND")

    # Find the "Item/Line Number" column (column name could be LIPS-POSNR or LTAP-POSNR / TAPOS)
    pos_cols = ["LIPS-POSNR", "LTAP-POSNR", "LTAP-TAPOS", "POSNR"]
    col = None
    for c in pos_cols:
        try:
            if grid.ColumnOrder(c) >= 0:
                col = c
                break
        except:
            continue
    
    if not col:
        # As a secondary option, assume the first column is the POSNR
        try:
            col = grid.ColumnOrder(0)
        except:
            raise Exception("LT21_NO_POSNR_COLUMN_FOUND")

    for r in range(grid.RowCount):
        try:
            val = grid.GetCellValue(r, col)
            if val.strip().zfill(6) == tapos6:
                grid.SetCurrentCell(r, col)
                grid.SelectedRows = str(r)
                session.FindById("wnd[0]").SendVKey(2)  # F2/double-click to enter details
                return
        except:
            continue
    else:
        raise Exception(f"LT21_POSNR_{tapos6}_NOT_FOUND")

def get_dn_item_by_to(to_number: str, to_item: str, warehouse: str) -> dict:
    """
    Get DN number and item number by TO number and item number
    
    Args:
        to_number: Transfer order number
        to_item: TO item number
        warehouse: Warehouse
        
    Returns:
        dict: Result object containing DN number and item number
    """
    # Check if in dry-run mode
    try:
        import yaml
        from pathlib import Path
        cfg = yaml.safe_load(Path("config/config.yml").read_text(encoding="utf-8"))
        if cfg.get("guards", {}).get("dry_run", False):
            from .sap_fake import simulate_lt21_dry_run
            return simulate_lt21_dry_run(to_number, to_item, warehouse)
    except Exception:
        pass  # Continue with real SAP call
    
    try:
        # Clean number format
        clean_to_number = clean_number_format(to_number)
        clean_to_item = clean_number_format(to_item)
        clean_warehouse = str(warehouse).strip()
        
        # Validate input parameters
        if not clean_to_number:
            return {
                "success": False,
                "code": "INVALID_INPUT",
                "message": f"TO number is empty or invalid: '{to_number}' -> '{clean_to_number}'"
            }
        if not clean_to_item:
            return {
                "success": False,
                "code": "INVALID_INPUT", 
                "message": f"TO item is empty or invalid: '{to_item}' -> '{clean_to_item}'"
            }
        if not clean_warehouse:
            return {
                "success": False,
                "code": "INVALID_INPUT",
                "message": f"Warehouse is empty or invalid: '{warehouse}'"
            }
        
        session = get_session()
        
        # /nLT21
        session.FindById("wnd[0]/tbar[0]/okcd").Text = "/nLT21"
        session.FindById("wnd[0]").SendVKey(0)

        # Set TO and execute following exact VBA script logic
        _set_to_and_execute(session, clean_to_number, clean_to_item, clean_warehouse)
        
        # Set focus on VBELN field (exact VBA logic)
        session.FindById("wnd[0]/usr/txtLTAP-VBELN").SetFocus()
        
        # Read the DN/line number (following VBA script)
        vbeln = session.FindById("wnd[0]/usr/txtLTAP-VBELN").Text
        posnr = session.FindById("wnd[0]/usr/txtLTAP-POSNR").Text
        
        return {
            "success": True,
            "ob": vbeln.strip(),
            "posnr": posnr.strip(),
            "code": "DN_FOUND",
            "message": f"Found DN: {vbeln.strip()}, Item: {posnr.strip()}"
        }
             
    except Exception as e:
         return {
             "success": False,
             "code": "UI_OR_RUNTIME",
             "message": str(e)
         }

def get_dn_and_jump_to_vl02n(to_number: str, to_item: str, warehouse: str) -> dict:
    """
    Get DN information and jump from LT21 to VL02N (integrated process)
    
    Args:
        to_number: Transfer order number
        to_item: TO item number
        warehouse: Warehouse
        
    Returns:
        dict: Contains DN information and jump result
    """
    # Check if in dry-run mode
    try:
        import yaml
        from pathlib import Path
        cfg = yaml.safe_load(Path("config/config.yml").read_text(encoding="utf-8"))
        if cfg.get("guards", {}).get("dry_run", False):
            from .sap_fake import simulate_lt21_vl02n_dry_run
            return simulate_lt21_vl02n_dry_run(to_number, to_item, warehouse)
    except Exception:
        pass  # Continue with real SAP call
    
    try:
        # Clean number format with enhanced validation
        clean_to_number = clean_number_format(to_number)
        clean_to_item = clean_number_format(to_item)
        clean_warehouse = str(warehouse).strip()
        
        # Enhanced input validation with better error messages
        if not clean_to_number or clean_to_number == "0":
            return {
                "success": False,
                "code": "INVALID_INPUT",
                "message": f"TO number is empty, zero, or invalid: '{to_number}' -> '{clean_to_number}'. Please check the input data."
            }
        if not clean_to_item or clean_to_item == "0":
            return {
                "success": False,
                "code": "INVALID_INPUT", 
                "message": f"TO item is empty, zero, or invalid: '{to_item}' -> '{clean_to_item}'. Please check the input data."
            }
        if not clean_warehouse:
            return {
                "success": False,
                "code": "INVALID_INPUT",
                "message": f"Warehouse is empty or invalid: '{warehouse}'. Please check the configuration."
            }
        
        session = get_session()
        enter_tcode(session, "LT21")
        
        # Wait for LTAK-TANUM control to appear (ensure successful entry to LT21)
        if not wait_for_element_exists(session, 'wnd[0]/usr/txtLTAK-TANUM', max_wait_seconds=3):
            return {
                "success": False,
                "code": "UI_TIMEOUT",
                "message": "Failed to enter LT21 - LTAK-TANUM field not found"
            }
        
        # Fill TO information
        find_safe(session, 'wnd[0]/usr/txtLTAK-TANUM').text = clean_to_number
        find_safe(session, 'wnd[0]/usr/txtRL03T-TAPOS').text = clean_to_item
        find_safe(session, 'wnd[0]/usr/ctxtLTAK-LGNUM').text = clean_warehouse
        
        # Execute query
        session.FindById('wnd[0]').sendVKey(0)  # Enter
        
        # Wait for LTAP-VBELN and LTAP-POSNR to appear (critical wait step)
        vbeln_exists = wait_for_element_exists(session, 'wnd[0]/usr/txtLTAP-VBELN', max_wait_seconds=5)
        posnr_exists = wait_for_element_exists(session, 'wnd[0]/usr/txtLTAP-POSNR', max_wait_seconds=5)
        
        if not vbeln_exists or not posnr_exists:
            # Enhanced error handling: try alternative field paths
            print(f"[WARNING] Primary DN fields not found, trying alternative paths...")
            
            # Try alternative field paths for different SAP versions/themes
            alternative_vbeln_paths = [
                'wnd[0]/usr/ctxtLTAP-VBELN',
                'wnd[0]/usr/txtRL03T-VBELN', 
                'wnd[0]/usr/ctxtRL03T-VBELN',
                'wnd[0]/usr/txtLIKP-VBELN',
                'wnd[0]/usr/ctxtLIKP-VBELN'
            ]
            
            alternative_posnr_paths = [
                'wnd[0]/usr/ctxtLTAP-POSNR',
                'wnd[0]/usr/txtRL03T-POSNR',
                'wnd[0]/usr/ctxtRL03T-POSNR',
                'wnd[0]/usr/txtLIPS-POSNR',
                'wnd[0]/usr/ctxtLIPS-POSNR'
            ]
            
            vbeln_found = False
            posnr_found = False
            
            for path in alternative_vbeln_paths:
                if wait_for_element_exists(session, path, max_wait_seconds=2):
                    vbeln_found = True
                    print(f"[INFO] Found alternative VBELN field: {path}")
                    break
            
            for path in alternative_posnr_paths:
                if wait_for_element_exists(session, path, max_wait_seconds=2):
                    posnr_found = True
                    print(f"[INFO] Found alternative POSNR field: {path}")
                    break
            
            if not vbeln_found or not posnr_found:
                return {
                    "success": False,
                    "code": "DN_NOT_FOUND",
                    "message": f"DN fields not found after query. Primary VBELN: {vbeln_exists}, Primary POSNR: {posnr_exists}, Alternative VBELN: {vbeln_found}, Alternative POSNR: {posnr_found}. TO: {clean_to_number}, Item: {clean_to_item}, Warehouse: {clean_warehouse}. This may indicate the TO does not exist or is not accessible."
                }
        
        # Get DN number and item number - use polling wait to ensure interface refresh
        try:
            # Check and get correct field path
            vbeln_path = check_alternative_field_ids(session, 'wnd[0]/usr/txtLTAP-VBELN')
            posnr_path = check_alternative_field_ids(session, 'wnd[0]/usr/txtLTAP-POSNR')
            
            print(f"[DEBUG] Using VBELN path: {vbeln_path}")
            print(f"[DEBUG] Using POSNR path: {posnr_path}")
            
            # Poll and wait for VBELN field to have content (as suggested by user)
            vbeln_ready = wait_for_field_content(session, vbeln_path, max_attempts=10, interval=0.5)
            
            # Poll and wait for POSNR field to have content
            posnr_ready = wait_for_field_content(session, posnr_path, max_attempts=10, interval=0.5)
            
            # Additional 1 second wait to ensure interface is fully refreshed
            time.sleep(1)
            
            # Get final values
            ob_number = find_safe(session, vbeln_path).text
            posnr = find_safe(session, posnr_path).text
            
            # Verify that obtained values are not empty
            if not ob_number.strip() or not posnr.strip():
                return {
                    "success": False,
                    "code": "DN_EMPTY",
                    "message": f"DN fields found but empty after polling. VBELN ready: {vbeln_ready}, POSNR ready: {posnr_ready}. VBELN: '{ob_number}', POSNR: '{posnr}'. TO: {clean_to_number}, Item: {clean_to_item}"
                }
            
            print(f"[SUCCESS] Found DN: {ob_number.strip()}, Item: {posnr.strip()}")
            
            # Now jump from LT21 to VL02N
            jump_result = jump_to_vl02n_from_lt21(session, ob_number.strip(), posnr.strip())
            
            # Merge results
            return {
                "success": jump_result.get("success", False),
                "ob": ob_number.strip(),
                "posnr": posnr.strip(),
                "jump_code": jump_result.get("code", "UNKNOWN"),
                "jump_message": jump_result.get("message", ""),
                "code": "DN_FOUND_AND_JUMPED",
                "message": f"Found DN: {ob_number.strip()}, Item: {posnr.strip()}. {jump_result.get('message', '')}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "code": "DN_READ_ERROR",
                "message": f"Error reading DN fields after polling: {e}. TO: {clean_to_number}, Item: {clean_to_item}"
            }
             
    except Exception as e:
         return {
             "success": False,
             "code": "UI_OR_RUNTIME",
             "message": str(e)
         }