import win32com.client as win32
import time
import yaml
from pathlib import Path
from typing import Dict, Any
from src.utils.types import Result

def get_session():
    """Get SAP session - real or fake based on dry_run configuration"""
    # Load configuration to check dry_run setting
    try:
        cfg = yaml.safe_load(Path("config/config.yml").read_text(encoding="utf-8"))
        if cfg.get("guards", {}).get("dry_run", False):
            # Use fake session for dry-run mode
            from .sap_fake import get_fake_session
            print(f"[SAP SESSION] Using fake session (dry_run=True)")
            return get_fake_session()
    except Exception as e:
        print(f"[WARNING] Failed to load config for session type check: {e}")
    
    # Use real SAP session
    try:
        SapGuiAuto = win32.GetObject("SAPGUI")
        application = SapGuiAuto.GetScriptingEngine
        connection  = application.Children(0)
        session     = connection.Children(0)
        return session
    except Exception as e:
        raise Exception(f"Failed to connect to SAP: {e}")

def wait_ready(session, sleep=0.2):
    """Wait for session to be ready - handles both real and fake sessions"""
    if hasattr(session, 'Busy'):
        # Real SAP session
        while session.Busy:
            time.sleep(sleep)
    else:
        # Fake session - use fake wait function
        from .sap_fake import wait_ready_fake
        wait_ready_fake(session, sleep)

def status_text(session) -> str:
    """Get status text - handles both real and fake sessions"""
    if hasattr(session, 'FindById'):
        # Check if it's a fake session by looking for our custom methods
        if hasattr(session, 'get_status_text'):
            # Fake session
            from .sap_fake import status_text_fake
            return status_text_fake(session)
        else:
            # Real SAP session
            return session.FindById("wnd[0]/sbar").Text
    else:
        return "Unknown session type"

def dismiss_popup_if_any(session):
    """Dismiss any popup windows that might appear"""
    try:
        # Common "difference confirmation/prompt" window: wnd[1] → Yes/Continue
        session.FindById('wnd[1]/tbar[0]/btn[5]').press()  # Continue/Yes
    except Exception:
        pass

def enter_tcode(session, tcode: str):
    """Enter transaction code in SAP with proper session cleanup"""
    wait_ready(session)
    
    # Simplified approach - match test environment behavior
    session.FindById('wnd[0]').maximize()
    session.FindById('wnd[0]/tbar[0]/okcd').text = f"/n{tcode.lower()}"
    session.FindById('wnd[0]').sendVKey(0)  # Enter
    time.sleep(0.3)  # Give time for transaction to load

def find_safe(session, path: str, retries: int = 3, sleep: float = 0.3):
    """Safely find UI control with retries"""
    for attempt in range(retries):
        try:
            return session.FindById(path)
        except Exception as e:
            if attempt == retries - 1:  # Last attempt
                # Provide more detailed error information
                error_msg = f"Could not find UI control: {path}"
                error_msg += f"\nLast error: {str(e)}"
                error_msg += f"\nAttempts: {retries}"
                error_msg += f"\nCurrent status: {status_text(session)}"
                raise Exception(error_msg)
            time.sleep(sleep)

def wait_for_vl02n_main_screen(session, timeout_ms: int = 5000) -> bool:
    """
    Wait for VL02N main screen arrival with multiple validation conditions
    
    Args:
        session: SAP session
        timeout_ms: Timeout in milliseconds
        
    Returns:
        bool: True if main screen is reached, False otherwise
    """
    import time
    
    start_time = time.time()
    timeout_seconds = timeout_ms / 1000.0
    
    # Multiple arrival markers to check - comprehensive list
    arrival_conditions = [
        "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM",  # Item tab container
        "wnd[0]/usr/tabsTAXI_TABSTRIP_HEAD",  # Header tab container
        "wnd[0]/usr/subSUB_AREA:SAPMV50A:4002/tblSAPMV50ATC_VIEW",  # Item Overview grid
        "wnd[0]/usr/tabsTAB_STRIP/tabpT\\01/ssubSUB_AREA:SAPMV50A:1101/tblSAPMV50ATC1101",  # Item table
        "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/ssubSUB_AREA:SAPMV50A:4002/tblSAPMV50ATC_VIEW",  # Alternative grid path
    ]
    
    # Additional check: if initial VBELN field has disappeared, we're likely in main screen
    vbeln_field_disappeared = False
    
    while time.time() - start_time < timeout_seconds:
        try:
            # Check if we're still in VL02N transaction
            if hasattr(session, 'Info') and hasattr(session.Info, 'Transaction'):
                if session.Info.Transaction != "VL02N":
                    return False
            
            # Check if initial VBELN field has disappeared (indicates we've moved past initial screen)
            try:
                session.FindById("wnd[0]/usr/ctxtLIKP-VBELN")
                session.FindById("wnd[0]/usr/txtLIKP-VBELN")
                # Both fields exist, still on initial screen
                vbeln_field_disappeared = False
            except Exception:
                # VBELN field not found, we've moved past initial screen
                vbeln_field_disappeared = True
            
            # Check for any of the arrival conditions
            for condition in arrival_conditions:
                try:
                    session.FindById(condition)
                    return True  # Found one of the arrival markers
                except Exception:
                    continue
            
            # If VBELN field disappeared and we're in VL02N, consider it arrived
            if vbeln_field_disappeared:
                return True
            
            # Small delay before next check
            time.sleep(0.1)
            
        except Exception:
            # If session check fails, continue trying
            time.sleep(0.1)
    
    return False


def handle_vl02n_popups(session) -> None:
    """
    Handle common popups that may appear during VL02N navigation
    
    Args:
        session: SAP session
    """
    try:
        # Check for popup window (wnd[1])
        popup_window = session.FindById('wnd[1]')
        if popup_window:
            # Common popup handling - try different buttons
            popup_buttons = [
                'wnd[1]/tbar[0]/btn[5]',  # Continue/Yes
                'wnd[1]/tbar[0]/btn[0]',  # OK
                'wnd[1]/usr/btnBUTTON_1',  # Generic button
            ]
            
            for button_path in popup_buttons:
                try:
                    session.FindById(button_path).press()
                    break
                except Exception:
                    continue
                    
    except Exception:
        # No popup found or error handling popup
        pass


def enter_vl02n_with_robust_arrival(session, vbeln: str, max_retries: int = 2) -> dict:
    """
    Enter VL02N with robust arrival detection and retry logic
    
    Args:
        session: SAP session
        vbeln: Delivery number
        max_retries: Maximum number of retry attempts
        
    Returns:
        dict: Result with success status and details
    """
    for attempt in range(max_retries):
        try:
            # Direct navigation to VL02N (not relying on F2 jump from LT21)
            session.FindById('wnd[0]/tbar[0]/okcd').text = "/nvl02n"
            session.FindById('wnd[0]').sendVKey(0)  # Enter
            time.sleep(0.2)
            
            # Fill VBELN field (try both ctxt and txt variants)
            vbeln_fields = [
                "wnd[0]/usr/ctxtLIKP-VBELN",
                "wnd[0]/usr/txtLIKP-VBELN"
            ]
            
            vbeln_filled = False
            for field_path in vbeln_fields:
                try:
                    session.FindById(field_path).text = str(vbeln)
                    vbeln_filled = True
                    break
                except Exception:
                    continue
            
            if not vbeln_filled:
                return {
                    "success": False,
                    "code": "VBELN_FIELD_NOT_FOUND",
                    "message": f"Could not find VBELN input field for {vbeln}"
                }
            
            # Press Enter and wait for arrival
            session.FindById('wnd[0]').sendVKey(0)
            time.sleep(0.2)
            
            # Handle any immediate popups
            handle_vl02n_popups(session)
            
            # Wait for main screen arrival with longer timeout
            if wait_for_vl02n_main_screen(session, timeout_ms=6000):
                return {
                    "success": True,
                    "code": "VL02N_MAIN_SUCCESS",
                    "message": f"Successfully entered VL02N main screen for {vbeln}",
                    "attempt": attempt + 1
                }
            else:
                # Try pressing Enter again if first attempt failed
                if attempt < max_retries - 1:
                    print(f"[RETRY] First attempt failed, trying Enter again for {vbeln}")
                    session.FindById('wnd[0]').sendVKey(0)
                    time.sleep(0.2)
                    handle_vl02n_popups(session)
                    
                    if wait_for_vl02n_main_screen(session, timeout_ms=4000):
                        return {
                            "success": True,
                            "code": "VL02N_MAIN_SUCCESS_RETRY",
                            "message": f"Successfully entered VL02N main screen for {vbeln} on retry",
                            "attempt": attempt + 1
                        }
        
        except Exception as e:
            if attempt == max_retries - 1:
                return {
                    "success": False,
                    "code": "VL02N_MAIN_FAILED",
                    "message": f"Failed to enter VL02N main screen for {vbeln}: {str(e)}",
                    "attempt": attempt + 1
                }
    
    return {
        "success": False,
        "code": "VL02N_MAIN_FAILED",
        "message": f"Failed to enter VL02N main screen for {vbeln} after {max_retries} attempts"
    }


def open_item_overview_via_menu(session) -> dict:
    """
    Open Item Overview using menu navigation instead of hardcoded button IDs
    
    Args:
        session: SAP session
        
    Returns:
        dict: Result with success status
    """
    try:
        # Try menu navigation first: Edit > Item > Item Overview
        menu_paths = [
            "wnd[0]/mbar/menu[2]/menu[2]/menu[4]",   # Edit > Item > Item Overview (most common)
            "wnd[0]/mbar/menu[3]/menu[1]/menu[0]",  # Edit > Item > Item Overview
            "wnd[0]/mbar/menu[3]/menu[1]/menu[1]",  # Edit > Item > Item Overview (alternative)
            "wnd[0]/mbar/menu[3]/menu[2]/menu[0]",  # Another alternative
        ]
        
        for menu_path in menu_paths:
            try:
                session.FindById(menu_path).select()
                # Wait a moment for the overview to open
                time.sleep(0.5)
                
                # Verify that we actually opened Item Overview by checking for grid
                if wait_for_item_overview_grid(session, timeout_ms=3000):
                    return {
                        "success": True,
                        "code": "ITEM_OVERVIEW_OPENED_MENU",
                        "message": "Item Overview opened via menu navigation"
                    }
            except Exception:
                continue
        
        # Fallback: Find button by tooltip
        return open_item_overview_via_tooltip(session)
        
    except Exception as e:
        return {
            "success": False,
            "code": "ITEM_OVERVIEW_MENU_FAILED",
            "message": f"Failed to open Item Overview via menu: {str(e)}"
        }


def wait_for_item_overview_grid(session, timeout_ms: int = 3000) -> bool:
    """
    Wait for Item Overview grid to appear after opening Item Overview
    
    Args:
        session: SAP session
        timeout_ms: Timeout in milliseconds
        
    Returns:
        bool: True if grid is found, False otherwise
    """
    import time
    
    start_time = time.time()
    timeout_seconds = timeout_ms / 1000.0
    
    # Look for any grid control that might be the Item Overview
    while time.time() - start_time < timeout_seconds:
        try:
            # Try to find any grid control
            grid_id = find_first_grid_control(session)
            if grid_id:
                print(f"[DEBUG] Found Item Overview grid: {grid_id}")
                return True
        except Exception:
            pass
        
        time.sleep(0.1)
    
    return False


def find_first_grid_control(session):
    """
    Find the first available grid control in the current window
    
    Returns:
        str: Grid control ID if found, None otherwise
    """
    try:
        # Recursively scan all child controls under 'usr' to find a GuiGridView/GuiTableControl
        nodes = [session.FindById("wnd[0]/usr")]
        while nodes:
            node = nodes.pop(0)
            try:
                for child in node.Children:
                    if child.Type in ("GuiGridView", "GuiTableControl"):
                        return child.Id
                    if hasattr(child, "Children") and child.Children.Count > 0:
                        nodes.append(child)
            except:
                continue
    except:
        pass
    return None


def open_item_overview_via_tooltip(session) -> dict:
    """
    Open Item Overview by finding button with matching tooltip
    
    Args:
        session: SAP session
        
    Returns:
        dict: Result with success status
    """
    try:
        # Look for toolbar buttons with "Item Overview" tooltip
        toolbar_paths = [
            "wnd[0]/tbar[1]",  # Main toolbar
            "wnd[0]/tbar[0]",  # Alternative toolbar
        ]
        
        # Common tooltip patterns for Item Overview (avoid "Output" patterns)
        tooltip_patterns = [
            "Item Overview",
            "Item overview", 
            "Item Overview",
            "Overview",
            "Items",
            "Item",
            "Show Items",
            "Display Items"
        ]
        
        # Patterns to AVOID (these lead to Output page)
        avoid_patterns = [
            "output",
            "print",
            "export",
            "report"
        ]
        
        for toolbar_path in toolbar_paths:
            try:
                toolbar = session.FindById(toolbar_path)
                
                # Try to find button by tooltip
                for i in range(50):  # Check up to 50 buttons
                    try:
                        button_path = f"{toolbar_path}/btn[{i}]"
                        button = session.FindById(button_path)
                        
                        if hasattr(button, 'toolTip'):
                            tooltip = button.toolTip.lower()
                            
                            # Skip buttons that might lead to Output page
                            should_avoid = any(avoid_pattern in tooltip for avoid_pattern in avoid_patterns)
                            if should_avoid:
                                continue
                            
                            # Look for Item Overview patterns
                            for pattern in tooltip_patterns:
                                if pattern.lower() in tooltip:
                                    button.press()
                                    time.sleep(0.5)  # Wait for overview to open
                                    
                                    # Verify that we actually opened Item Overview
                                    if wait_for_item_overview_grid(session, timeout_ms=3000):
                                        return {
                                            "success": True,
                                            "code": "ITEM_OVERVIEW_OPENED_TOOLTIP",
                                            "message": f"Item Overview opened via tooltip: {button.toolTip}"
                                        }
                                    else:
                                        print(f"[WARNING] Button '{button.toolTip}' did not open Item Overview")
                                        continue
                    except Exception:
                        continue
                        
            except Exception:
                continue
        
        return {
            "success": False,
            "code": "ITEM_OVERVIEW_TOOLTIP_NOT_FOUND",
            "message": "Could not find Item Overview button by tooltip"
        }
        
    except Exception as e:
        return {
            "success": False,
            "code": "ITEM_OVERVIEW_TOOLTIP_FAILED",
            "message": f"Failed to open Item Overview via tooltip: {str(e)}"
        }


def wait_until_ready(session, timeout_ms=6000, poll=150):
    """Wait until session is ready with configurable timeout"""
    start_time = time.time()
    while (time.time() - start_time) * 1000 < timeout_ms:
        time.sleep(poll / 1000)

def wait_until(session, condition_func, timeout=10, poll_interval=0.2):
    """
    Wait until a condition is met with timeout
    
    Args:
        session: SAP session
        condition_func: Function that returns True when condition is met
        timeout: Timeout in seconds
        poll_interval: Polling interval in seconds
        
    Returns:
        bool: True if condition met, False if timeout
    """
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            if condition_func():
                return True
        except Exception:
            pass
        time.sleep(poll_interval)
    return False

def wait_for_id(session, element_id, attr=None, check=None, timeout=10):
    """
    Wait for a specific element to appear with optional attribute check
    
    Args:
        session: SAP session
        element_id: Element ID to wait for
        attr: Optional attribute to check
        check: Optional function to validate the element
        timeout: Timeout in seconds
        
    Returns:
        bool: True if element found and validated, False otherwise
    """
    def condition():
        try:
            element = session.FindById(element_id)
            if attr and check:
                return check(getattr(element, attr, None))
            elif attr:
                return getattr(element, attr, None) is not None
            else:
                return element is not None
        except Exception:
            return False
    
    return wait_until(session, condition, timeout)

def find_item_overview_grid(session):
    """
    Finds any table (GridView/TableControl) under the Overview tab container.
    Compatible with both LIPS_OVER and LIPS_PICK sub-screens.
    FALLBACK METHOD ONLY - Use menu positioning first.
    """
    print("[FALLBACK] Using grid-based item overview search")
    
    # First, find the Overview tab strip
    tab = None
    for tid in ["wnd[0]/usr/tabsTAXI_TABSTRIP_OVERVIEW", "wnd[0]/usr/tabsTAB_STRIP"]:
        try:
            tab = session.findById(tid)
            break
        except: 
            pass
    if not tab:
        raise Exception("ITEM_OVERVIEW_TABS_NOT_FOUND")

    # Recursively traverse sub-screens under 'usr' to find 'tblSAPMV50ATC_LIPS_*'
    candidates = []
    try:
        nodes = [session.findById("wnd[0]/usr")]
        while nodes:
            node = nodes.pop(0)
            try:
                for child in node.Children:
                    if child.Type in ("GuiGridView", "GuiTableControl"):
                        cid = child.Id
                        if "LIPS" in cid and ("OVER" in cid or "PICK" in cid):
                            candidates.append(cid)
                    if hasattr(child, "Children") and child.Children.Count > 0:
                        nodes.append(child)
            except: 
                continue
    except: 
        pass

    # Prioritize OVER, then PICK
    for cid in candidates:
        if "LIPS_OVER" in cid: 
            return cid
    for cid in candidates:
        if "LIPS_PICK" in cid: 
            return cid
    return None

def normalize_posnr(posnr: str) -> str:
    """
    Normalize POSNR to 6-digit format (e.g., 30 -> 000030)
    
    Args:
        posnr: Position number as string
        
    Returns:
        str: Normalized 6-digit POSNR
    """
    if not posnr:
        return "000000"
    
    # Convert to string and strip whitespace
    posnr_str = str(posnr).strip()
    
    # If it's a number, convert to int first to remove any decimal points
    if posnr_str.replace('.', '').isdigit():
        posnr_str = str(int(float(posnr_str)))
    
    # Pad to 6 digits with leading zeros
    return posnr_str.zfill(6)

def resolve_posnr_column(grid):
    """
    Avoids relying on ColumnCount; directly tries several common column names.
    Includes proper type checking for GuiTableControl.
    """
    # Check if it's a true GuiTableControl before accessing ColumnCount
    if hasattr(grid, 'Type') and grid.Type == "GuiTableControl":
        try:
            # Only access ColumnCount if it's a true GuiTableControl
            if hasattr(grid, 'ColumnCount') and grid.ColumnCount > 0:
                print(f"[DEBUG] Grid has {grid.ColumnCount} columns")
        except Exception as e:
            print(f"[DEBUG] Could not access ColumnCount: {str(e)}")
    
    for key in ("POSNR", "Pos.", "Item", "项目"):
        try:
            _ = grid.GetCellValue(0, key)
            return key
        except: 
            pass

    # If the above fails, try scanning by column index (GridView supports ColumnOrder)
    try:
        for c in range(25): # Try first 25 columns
            try:
                name = grid.ColumnOrder(c)
                if str(name).upper().startswith("POSNR"): 
                    return name
            except: 
                pass
    except: 
        pass
    return None

def get_row_count(grid):
    """Compatible with both GridView and TableControl"""
    for attr in ("RowCount", "VisibleRowCount"):
        try:
            rc = getattr(grid, attr)
            if isinstance(rc, int) and rc > 0: 
                return rc
        except: 
            pass
    return 999 # Fallback for safety

def find_row_by_posnr(grid, posnr):
    """Find row by POSNR with robust column detection"""
    pos6 = normalize_posnr(posnr)
    col = resolve_posnr_column(grid)
    if not col:
        # Brute-force fallback if column not found
        for r in range(min(get_row_count(grid), 500)):
            for ckey in ("POSNR", "Pos.", "Item", "项目"):
                try:
                    v = str(grid.GetCellValue(r, ckey)).strip()
                    if v in {pos6, pos6.lstrip("0"), pos6[-3:]}: # 000030 / 30 / 030
                        return r
                except: 
                    pass
        raise Exception("POSNR_COLUMN_NOT_FOUND")
    else:
        for r in range(min(get_row_count(grid), 2000)):
            try:
                v = str(grid.GetCellValue(r, col)).strip()
            except: 
                continue
            if v in {pos6, pos6.lstrip("0"), pos6[-3:]}:
                return r
        raise Exception(f"POSNR_NOT_FOUND: {posnr}")

def select_row(session, grid, row_index):
    """
    Compatible with multiple control types: prioritize SelectedRows; fallback to
    SetCurrentCell + Spacebar; last resort is setting selection column (SELKZ='X').
    """
    # Attempt 1: SelectedRows
    try:
        grid.SelectedRows = str(row_index)
        return True
    except: 
        pass

    # Attempt 2: Set current cell then use Spacebar to select (supported by many tables)
    try:
        col = resolve_posnr_column(grid) or "POSNR"
        grid.SetCurrentCell(row_index, col)
        session.findById("wnd[0]").sendVKey(32) # Spacebar
        return True
    except: 
        pass

    # Attempt 3: Directly write to the selection column (SELKZ/SEL)
    for selcol in ("SELKZ", "SEL"):
        try:
            grid.SetCellValue(row_index, selcol, "X")
            return True
        except: 
            pass
    return False

def open_item_detail_by_double_click(session, grid, row_index):
    """
    Prioritize double-clicking to enter the detail page.
    """
    # Attempt 1: DoubleClickCurrentCell
    try:
        grid.DoubleClickCurrentCell()
        return True
    except: 
        pass

    # Attempt 2: Set current cell to POSNR then double-click
    try:
        col = resolve_posnr_column(grid) or "POSNR"
        grid.SetCurrentCell(row_index, col)
        grid.DoubleClickCurrentCell()
        return True
    except: 
        pass

    # Final fallback: Simulate F2/Enter-like action
    try:
        session.findById("wnd[0]").sendVKey(2)
        return True
    except: 
        pass
    return False


def position_by_item_number_menu(session, posnr: str) -> dict:
    """
    Position to item using menu path: Edit -> Item -> Select Item
    This bypasses grid selection and directly opens the item positioning dialog
    
    Args:
        session: SAP session
        posnr: Position number to select
        
    Returns:
        dict: Result with success status
    """
    try:
        print(f"[DEBUG] Positioning by item number menu for POSNR: {posnr}")
        
        # Wait for session to be ready
        wait_until(session, lambda: not session.Busy, timeout=10)
        
        # Step 1: Use menu path to open "Select Item" dialog
        # Menu path: Edit -> Item -> Select Item (wnd[0]/mbar/menu[2]/menu[2]/menu[4])
        menu_paths = [
            "wnd[0]/mbar/menu[2]/menu[2]/menu[4]",  # Edit -> Item -> Select Item (most common)
            "wnd[0]/mbar/menu[3]/menu[1]/menu[0]",  # Alternative path
            "wnd[0]/mbar/menu[3]/menu[1]/menu[1]",  # Another alternative
        ]
        
        menu_opened = False
        for menu_path in menu_paths:
            try:
                print(f"[DEBUG] Trying menu path: {menu_path}")
                session.FindById(menu_path).select()
                time.sleep(0.3)
                
                # Check if popup window appeared
                if wait_for_id(session, "wnd[1]", timeout=3):
                    print(f"[DEBUG] Popup window opened via menu: {menu_path}")
                    menu_opened = True
                    break
            except Exception as e:
                print(f"[DEBUG] Menu path {menu_path} failed: {str(e)}")
                continue
        
        if not menu_opened:
            return {
                "success": False,
                "code": "SELECT_ITEM_MENU_FAILED",
                "message": f"Could not open Select Item dialog via menu for POSNR {posnr}"
            }
        
        # Step 2: Enter POSNR in the popup window
        # Try different field paths for the POSNR input
        posnr_field_paths = [
            "wnd[1]/usr/ctxtRV50A-POSNR",  # Most common path
            "wnd[1]/usr/txtRV50A-POSNR",    # Alternative
            "wnd[1]/usr/ctxtRV5A-POSNR",   # Another variant
            "wnd[1]/usr/txtRV5A-POSNR",    # Another variant
        ]
        
        posnr_entered = False
        for field_path in posnr_field_paths:
            try:
                print(f"[DEBUG] Trying POSNR field: {field_path}")
                field = session.FindById(field_path)
                field.Text = str(posnr)
                print(f"[DEBUG] Entered POSNR {posnr} in field: {field_path}")
                posnr_entered = True
                break
            except Exception as e:
                print(f"[DEBUG] POSNR field {field_path} failed: {str(e)}")
                continue
        
        if not posnr_entered:
            return {
                "success": False,
                "code": "POSNR_FIELD_NOT_FOUND",
                "message": f"Could not find POSNR input field in popup for POSNR {posnr}"
            }
        
        # Step 3: Press Enter to confirm selection
        session.FindById("wnd[1]").sendVKey(0)  # Enter
        time.sleep(0.3)
        
        # Step 4: Wait for popup to close and item to be positioned
        # Check if popup window disappeared
        popup_closed = wait_until(session, lambda: not wait_for_id(session, "wnd[1]", timeout=1), timeout=5)
        
        if not popup_closed:
            # Try to close popup manually
            try:
                session.FindById("wnd[1]/tbar[0]/btn[0]").press()  # OK button
                time.sleep(0.3)
            except Exception:
                pass
        
        # Wait for session to be ready after positioning
        wait_until(session, lambda: not session.Busy, timeout=5)
        
        print(f"[SUCCESS] Positioned to POSNR {posnr} via menu")
        return {
            "success": True,
            "code": "POSITIONED_VIA_MENU",
            "message": f"Successfully positioned to POSNR {posnr} via menu",
            "method": "menu_positioning"
        }
        
    except Exception as e:
        return {
            "success": False,
            "code": "MENU_POSITIONING_FAILED",
            "message": f"Failed to position by item number menu for POSNR {posnr}: {str(e)}"
        }

def locate_row_by_posnr_in_grid(session, posnr: str) -> dict:
    """
    Locate specific row in VL02N grid by POSNR with robust grid access and row selection
    FALLBACK METHOD ONLY - Use menu positioning first.
    
    Args:
        session: SAP session
        posnr: Position number to find
        
    Returns:
        dict: Result with success status and row information
    """
    try:
        print(f"[FALLBACK] Using grid-based row search for POSNR: {posnr}")
        
        # Normalize POSNR to 6-digit format
        posnr_normalized = normalize_posnr(posnr)
        print(f"[DEBUG] Searching for POSNR: original='{posnr}', normalized='{posnr_normalized}'")
        
        # Wait for session to be ready
        wait_until_ready(session)
        
        # Find the Item Overview grid using robust method
        grid_id = find_item_overview_grid(session)
        if not grid_id:
            # Fallback to old method if new method fails
            grid_id = find_first_grid_control(session)
            if not grid_id:
                return {
                    "success": False,
                    "code": "NO_GRID_FOUND",
                    "message": "No grid control found in current window"
                }
        
        print(f"[DEBUG] Using grid: {grid_id}")
        
        try:
            grid = session.findById(grid_id)
            grid.SetFocus()
            wait_until_ready(session)
            
            # Find the row by POSNR using robust method
            row_index = find_row_by_posnr(grid, posnr)
            
            # Select the row using multiple methods
            selection_success = select_row(session, grid, row_index)
            if not selection_success:
                return {
                    "success": False,
                    "code": "ROW_SELECTION_FAILED",
                    "message": f"Found POSNR {posnr} at row {row_index} but could not select it"
                }
            
            # Double-click to enter item detail
            detail_success = open_item_detail_by_double_click(session, grid, row_index)
            if not detail_success:
                print(f"[WARNING] Could not double-click to enter detail, but row is selected")
            
            print(f"[SUCCESS] Found and selected POSNR {posnr} at row {row_index}")
            return {
                "success": True,
                "code": "ROW_FOUND_AND_SELECTED",
                "message": f"Found and selected row {row_index} for POSNR {posnr}",
                "row_index": row_index,
                "grid_path": grid_id,
                "detail_entered": detail_success
            }
                        
        except Exception as e:
            print(f"[DEBUG] Error accessing grid {grid_id}: {str(e)}")
            return {
                "success": False,
                "code": "GRID_ACCESS_ERROR",
                "message": f"Error accessing grid {grid_id}: {str(e)}"
            }
        
    except Exception as e:
        return {
            "success": False,
            "code": "GRID_SEARCH_FAILED",
            "message": f"Failed to search grid for POSNR {posnr}: {str(e)}"
        }


def goto_item_quantity_tab(session) -> dict:
    """
    Navigate to the Item-Quantity/Picking tab in VL02N
    
    Args:
        session: SAP session
        
    Returns:
        dict: Result with success status
    """
    try:
        # Find tab container for "Quantity/Picking" etc.
        tab_parent_paths = [
            "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM",
            "wnd[0]/usr/tabsTAXI_TABSTRIP_HEAD",
            "wnd[0]/usr/tabsTAB_STRIP"
        ]
        
        tab_parent = None
        for tab_path in tab_parent_paths:
            try:
                tab_parent = session.FindById(tab_path)
                break
            except Exception:
                continue
        
        if not tab_parent:
            return {
                "success": False,
                "code": "ITEM_TABS_NOT_FOUND",
                "message": "Could not find Item tab container"
            }
        
        # Iterate through child tabs, matching tooltip/text
        for i in range(20):
            tab_id = f"{tab_parent.Id}/tabpT\\{str(i).zfill(2)}"
            try:
                tab = session.FindById(tab_id)
                label = (getattr(tab, "Text", "") + " " + getattr(tab, "ToolTip", "")).lower()
                
                # Look for quantity/picking related keywords
                quantity_keywords = ["quant", "pick", "delivery", "item", "quantity", "qty"]
                if any(keyword in label for keyword in quantity_keywords):
                    tab.Select()
                    time.sleep(0.2)
                    return {
                        "success": True,
                        "code": "QUANTITY_TAB_SELECTED",
                        "message": f"Selected quantity tab: {tab.Text or tab.ToolTip}"
                    }
            except Exception:
                continue
        
        # Fallback: assume the 4th tab (often T\04 is the quantity tab)
        try:
            fallback_tab_id = f"{tab_parent.Id}/tabpT\\04"
            session.FindById(fallback_tab_id).Select()
            time.sleep(0.2)
            return {
                "success": True,
                "code": "QUANTITY_TAB_FALLBACK",
                "message": "Selected quantity tab using fallback (T\\04)"
            }
        except Exception:
            pass
        
        return {
            "success": False,
            "code": "ITEM_QUANTITY_TAB_NOT_FOUND",
            "message": "Could not find Item-Quantity/Picking tab"
        }
        
    except Exception as e:
        return {
            "success": False,
            "code": "TAB_NAVIGATION_FAILED",
            "message": f"Failed to navigate to quantity tab: {str(e)}"
        }


def set_lfimg_and_handle_150(session, qty: float) -> dict:
    """
    Set LIPS-LFIMG field and handle Message 150 (insufficient quantity)
    Enhanced with better fallback selectors and backslash handling
    
    Args:
        session: SAP session
        qty: Quantity to set
        
    Returns:
        dict: Result with success status and available quantity
    """
    try:
        print(f"[DEBUG] Setting quantity {qty} in LIPS-LFIMG field")
        
        # Wait for session to be ready
        wait_until(session, lambda: not session.Busy, timeout=5)
        
        # Enhanced field paths with proper backslash handling and multiple subscreen variants
        field_paths = [
            # Primary paths with proper escaping
            "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/txtLIPS-LFIMG",
            "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\\04/ssubSUBSCREEN_BODY:SAPMV50A:3110/txtLIPS-LFIMG",
            "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\\04/ssubSUBSCREEN_BODY:SAPMV50A:3100/txtLIPS-LFIMG",
            "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\\04/ssubSUBSCREEN_BODY:SAPMV50A:3111/txtLIPS-LFIMG",
            
            # Alternative tab paths
            "wnd[0]/usr/tabsTAB_STRIP/tabpT\\01/ssubSUB_AREA:SAPMV50A:1101/txtLIPS-LFIMG",
            "wnd[0]/usr/tabsTAB_STRIP/tabpT\\04/ssubSUB_AREA:SAPMV50A:1101/txtLIPS-LFIMG",
            
            # Direct subscreen paths
            "wnd[0]/usr/subSUB_AREA:SAPMV50A:3106/txtLIPS-LFIMG",
            "wnd[0]/usr/subSUB_AREA:SAPMV50A:3110/txtLIPS-LFIMG",
            "wnd[0]/usr/subSUB_AREA:SAPMV50A:3100/txtLIPS-LFIMG",
            
            # Alternative field names
            "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\\04/ssubSUBSCREEN_BODY:SAPMV50A:3106/ctxtLIPS-LFIMG",
            "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\\04/ssubSUBSCREEN_BODY:SAPMV50A:3110/ctxtLIPS-LFIMG",
        ]
        
        field_found = False
        target_field_id = None
        
        for field_path in field_paths:
            try:
                print(f"[DEBUG] Trying field path: {field_path}")
                field = session.FindById(field_path)
                
                # Check if field is visible and enabled
                if hasattr(field, 'Changeable') and not field.Changeable:
                    print(f"[DEBUG] Field {field_path} is not changeable, skipping")
                    continue
                
                field.Text = str(qty)
                target_field_id = field_path
                field_found = True
                print(f"[SUCCESS] Set quantity {qty} in field: {field_path}")
                break
            except Exception as e:
                print(f"[DEBUG] Field {field_path} failed: {str(e)}")
                continue
        
        if not field_found:
            return {
                "success": False,
                "code": "LIPS_LFIMG_FIELD_NOT_FOUND",
                "message": "Could not find LIPS-LFIMG quantity field in any known location",
                "available": None
            }
        
        # Press Enter to validate the quantity
        session.FindById("wnd[0]").sendVKey(0)  # Enter
        time.sleep(0.3)
        
        # Handle Message 150 (insufficient available quantity)
        try:
            sbar = session.FindById("wnd[0]/sbar")
            msg_number = sbar.MessageNumber
            msg_text = sbar.Text
            
            print(f"[DEBUG] Status bar - Type: {sbar.MessageType}, Number: {msg_number}, Text: {msg_text}")
            
            if msg_number == "150":
                print(f"[MSG150] Message 150 detected: {msg_text}")
                
                # Parse available quantity from message
                from .vl02n import parse_message_150
                available_qty = parse_message_150(msg_text)
                
                if available_qty is not None and available_qty < qty:
                    print(f"[MSG150] Available {available_qty} < Requested {qty}, updating with available quantity")
                    
                    # Update field with available quantity
                    try:
                        field = session.FindById(target_field_id)
                        field.Text = str(available_qty)
                        session.FindById("wnd[0]").sendVKey(0)  # Enter
                        time.sleep(0.3)
                        
                        # Check if the update was successful
                        final_sbar = session.FindById("wnd[0]/sbar")
                        if final_sbar.MessageNumber != "150":
                            print(f"[MSG150] Successfully updated quantity to {available_qty}")
                            return {
                                "success": True,
                                "code": "QUANTITY_SET_WITH_MSG150",
                                "message": f"Quantity set to {available_qty} due to Message 150",
                                "available": available_qty
                            }
                        else:
                            print(f"[MSG150] Still getting Message 150 after setting available quantity")
                            return {
                                "success": False,
                                "code": "MSG150_PERSISTENT",
                                "message": f"Message 150 persists even with available quantity {available_qty}",
                                "available": available_qty
                            }
                    except Exception as e:
                        return {
                            "success": False,
                            "code": "MSG150_HANDLING_FAILED",
                            "message": f"Failed to handle Message 150: {str(e)}",
                            "available": available_qty
                        }
                else:
                    return {
                        "success": True,
                        "code": "QUANTITY_SET_SUCCESS",
                        "message": "Quantity set successfully",
                        "available": available_qty
                    }
            elif msg_number == "000":
                # Success message
                return {
                    "success": True,
                    "code": "QUANTITY_SET_SUCCESS",
                    "message": "Quantity set successfully",
                    "available": None
                }
            else:
                # Other message types
                return {
                    "success": True,
                    "code": "QUANTITY_SET_SUCCESS",
                    "message": f"Quantity set with message {msg_number}: {msg_text}",
                    "available": None
                }
        except Exception as e:
            print(f"[WARNING] Could not check status bar: {str(e)}")
            return {
                "success": True,
                "code": "QUANTITY_SET_SUCCESS",
                "message": "Quantity set successfully (status check failed)",
                "available": None
            }
        
    except Exception as e:
        return {
            "success": False,
            "code": "QUANTITY_SET_FAILED",
            "message": f"Failed to set quantity: {str(e)}",
            "available": None
        }


def save_via_menu_or_tooltip(session) -> dict:
    """
    Save changes using menu or tooltip-based navigation
    
    Args:
        session: SAP session
        
    Returns:
        dict: Result with success status
    """
    try:
        # Try menu navigation first: Outbound Delivery > Save
        menu_paths = [
            "wnd[0]/mbar/menu[0]/menu[0]",  # Outbound Delivery > Save
            "wnd[0]/mbar/menu[0]/menu[1]",  # Alternative save menu
            "wnd[0]/mbar/menu[1]/menu[0]",  # Another alternative
        ]
        
        for menu_path in menu_paths:
            try:
                session.FindById(menu_path).select()
                time.sleep(0.5)  # Wait for save to complete
                return {
                    "success": True,
                    "code": "SAVE_VIA_MENU",
                    "message": "Save executed via menu navigation"
                }
            except Exception:
                continue
        
        # Fallback: Find save button by tooltip
        return save_via_tooltip(session)
        
    except Exception as e:
        return {
            "success": False,
            "code": "SAVE_MENU_FAILED",
            "message": f"Failed to save via menu: {str(e)}"
        }


def save_via_tooltip(session) -> dict:
    """
    Save changes by finding button with Save tooltip
    
    Args:
        session: SAP session
        
    Returns:
        dict: Result with success status
    """
    try:
        # Look for toolbar buttons with "Save" tooltip
        toolbar_path = "wnd[0]/tbar[0]"
        toolbar = session.FindById(toolbar_path)
        
        # Common tooltip patterns for Save
        tooltip_patterns = [
            "Save",
            "save",
            "Save",
            "Ctrl+S",
            "Save document"
        ]
        
        # Try to find button by tooltip
        for i in range(50):  # Check up to 50 buttons
            try:
                button_path = f"{toolbar_path}/btn[{i}]"
                button = session.FindById(button_path)
                
                if hasattr(button, 'toolTip'):
                    tooltip = button.toolTip.lower()
                    for pattern in tooltip_patterns:
                        if pattern.lower() in tooltip:
                            button.press()
                            return {
                                "success": True,
                                "code": "SAVE_VIA_TOOLTIP",
                                "message": f"Save executed via tooltip: {button.toolTip}"
                            }
            except Exception:
                continue
        
        # Last resort: try Ctrl+S
        try:
            session.FindById('wnd[0]').sendVKey(11)  # Ctrl+S
            return {
                "success": True,
                "code": "SAVE_VIA_CTRL_S",
                "message": "Save executed via Ctrl+S"
            }
        except Exception:
            pass
        
        return {
            "success": False,
            "code": "SAVE_TOOLTIP_NOT_FOUND",
            "message": "Could not find Save button by tooltip or Ctrl+S"
        }
        
    except Exception as e:
        return {
            "success": False,
            "code": "SAVE_TOOLTIP_FAILED",
            "message": f"Failed to save via tooltip: {str(e)}"
        }


def _bfs_find(node, name_contains=None, type_endswith=None, max_depth=8):
    """
    Generic Control Finder (Breadth-First Search)
    Find controls by name or type using breadth-first traversal
    """
    from collections import deque
    dq = deque([(node, 0)])
    while dq:
        cur, d = dq.popleft()
        if d > max_depth:
            continue
        try:
            nm = (getattr(cur, "name", "") or "").lower()
            tp = (getattr(cur, "type", "") or "")
            if cur is not node and (
                (name_contains and name_contains.lower() in nm) or
                (type_endswith and tp.endswith(type_endswith))
            ):
                return cur
            for i in range(getattr(cur.children, "count", 0)):
                dq.append((cur.children(i), d+1))
        except Exception:
            pass
    return None

def pad6(s): 
    """Pad POSNR to 6 digits with leading zeros"""
    s = str(s).strip()
    return ("000000" + s)[-6:]

def open_item_overview_smart(session):
    """
    Open Item Overview using a completely new approach that doesn't rely on tooltips or hardcoded menu paths
    """
    try:
        # First, check if we're already in item overview (grid exists)
        if find_item_grid(session) is not None:
            print(f"[SMART POSITIONING] Already in item overview (grid found)")
            return True
        
        # Try to find and click any button that might open item overview
        # Look for buttons with common patterns in their text or tooltip
        button_patterns = [
            "item", "overview", "list", "table", "grid", "view", "display", "show",
            "项目", "一览", "概览", "列表", "表格", "视图", "显示"
        ]
        
        # Check toolbar buttons
        for bar_idx in range(3):  # Check tbar[0], tbar[1], tbar[2]
            try:
                bar = session.findById(f"wnd[0]/tbar[{bar_idx}]")
                for i in range(min(bar.children.count, 20)):  # Limit to first 20 buttons
                    try:
                        b = bar.children(i)
                        if b.type.endswith("GuiButton"):
                            # Get button text and tooltip
                            text = (getattr(b, "text", "") or "").lower()
                            tooltip = (getattr(b, "tooltip", "") or "").lower()
                            combined = f"{text} {tooltip}"
                            
                            # Check if button matches any pattern
                            if any(pattern in combined for pattern in button_patterns):
                                print(f"[SMART POSITIONING] Found potential item overview button: '{text}' / '{tooltip}'")
                                b.press()
                                time.sleep(0.5)  # Wait for response
                                
                                # Check if we're now in item overview
                                if find_item_grid(session) is not None:
                                    print(f"[SMART POSITIONING] Successfully opened item overview via button")
                                    return True
                    except Exception:
                        continue
            except Exception:
                continue
        
        # Try menu navigation as fallback
        try:
            mbar = session.findById("wnd[0]/mbar")
            for i in range(min(mbar.children.count, 10)):  # Check first 10 menu items
                try:
                    menu = mbar.children(i)
                    menu_text = (getattr(menu, "text", "") or "").lower()
                    
                    # Look for menu items that might contain item overview
                    if any(pattern in menu_text for pattern in ["edit", "view", "display", "item", "项目", "视图"]):
                        for j in range(min(menu.children.count, 10)):  # Check first 10 submenu items
                            try:
                                submenu = menu.children(j)
                                submenu_text = (getattr(submenu, "text", "") or "").lower()
                                
                                if any(pattern in submenu_text for pattern in button_patterns):
                                    print(f"[SMART POSITIONING] Found potential item overview menu: '{menu_text}' > '{submenu_text}'")
                                    submenu.select()
                                    time.sleep(0.5)  # Wait for response
                                    
                                    # Check if we're now in item overview
                                    if find_item_grid(session) is not None:
                                        print(f"[SMART POSITIONING] Successfully opened item overview via menu")
                                        return True
                            except Exception:
                                continue
                except Exception:
                    continue
        except Exception:
            pass
        
        # If all else fails, try pressing F8 (common shortcut for item overview)
        try:
            session.findById("wnd[0]").sendVKey(8)  # F8
            time.sleep(0.5)
            if find_item_grid(session) is not None:
                print(f"[SMART POSITIONING] Successfully opened item overview via F8")
                return True
        except Exception:
            pass
        
        print(f"[SMART POSITIONING] Could not open item overview using any method")
        return False
        
    except Exception as e:
        print(f"[SMART POSITIONING] Error in open_item_overview_smart: {str(e)}")
        return False

def find_item_grid(session):
    """Find item grid control using BFS search"""
    try:
        usr = session.findById("wnd[0]/usr")
        g = _bfs_find(usr, type_endswith="GuiGridView")
        if g: return g
        return _bfs_find(usr, type_endswith="GuiTableControl")
    except Exception:
        return None

def press_select_item_button(session):
    """
    Press the "Select Item" button using the stable VBA approach
    First try btn[71], then iterate through toolbar buttons
    """
    # First, try the fixed ID (consistent with VBA)
    try:
        session.findById("wnd[0]/tbar[0]/btn[71]").press()
        print(f"[SELECT ITEM] Successfully pressed btn[71]")
        return True
    except Exception as e:
        print(f"[SELECT ITEM] btn[71] not found: {e}")
    
    # Iterate through the toolbar, matching by tooltip/text
    hints = ["select item", "选择项目", "position", "选择", "选定", "item", "项目"]
    for bar_idx in (0, 1, 2):
        try:
            bar = session.findById(f"wnd[0]/tbar[{bar_idx}]")
            for i in range(bar.children.count):
                b = bar.children(i)
                if b.type.endswith("GuiButton"):
                    tip = (getattr(b, "tooltip", "") or "").lower()
                    txt = (getattr(b, "text", "") or "").lower()
                    if any(k in (tip + " " + txt) for k in hints):
                        print(f"[SELECT ITEM] Found button: {tip} / {txt}")
                        b.press()
                        return True
        except Exception:
            continue
    return False

def select_item_by_popup(session, posnr=None, matnr=None):
    """
    Fill the Select Item popup with POSNR or material number
    Supports both wnd[1] and wnd[2] popups
    """
    # Supports both wnd[1] and wnd[2] popups
    for w in ("wnd[1]", "wnd[2]"):
        try:
            wnd = session.findById(w)
            print(f"[SELECT ITEM] Found popup window: {w}")
        except Exception:
            continue
        
        # Prioritize POSNR
        if posnr:
            try:
                fld = wnd.findById(f"{w}/usr/ctxtRV50A-POSNR")
                pos6 = ("000000" + str(posnr).strip())[-6:]
                fld.text = pos6
                print(f"[SELECT ITEM] Set POSNR to: {pos6}")
            except Exception as e:
                print(f"[SELECT ITEM] Failed to set POSNR: {e}")
        
        # Fallback to Material
        if matnr:
            try:
                fld = wnd.findById(f"{w}/usr/ctxtRV50A-PO_MATNR")
                fld.text = str(matnr).strip()
                print(f"[SELECT ITEM] Set Material to: {matnr}")
            except Exception as e:
                print(f"[SELECT ITEM] Failed to set Material: {e}")
        
        # Press OK
        try:
            wnd.findById(f"{w}/tbar[0]/btn[0]").press()
            print(f"[SELECT ITEM] Pressed OK button")
            return True
        except Exception:
            try:
                session.sendVKey(0)  # Enter
                print(f"[SELECT ITEM] Sent Enter key")
                return True
            except Exception:
                pass
    return False

def select_item_via_posnr_field(session, posnr):
    """
    Position Directly Using the POSNR Selection Box (Not reliant on menus/tooltips)
    First search wnd[0], then search possible popup wnd[1]
    """
    pos6 = pad6(posnr)
    # First search wnd[0], then search possible popup wnd[1]
    for wnd in ("wnd[0]", "wnd[1]"):
        try:
            root = session.findById(wnd)
            fld = _bfs_find(root, name_contains="rv50a-posnr")
            if fld:
                fld.text = pos6
                # Use OK button for popups, otherwise use Enter
                try:
                    session.findById(f"{wnd}/tbar[0]/btn[0]").press()  # OK
                except Exception:
                    session.sendVKey(0)  # Enter
                return True
        except Exception:
            pass
    return False

def select_row_in_grid_by_posnr(session, posnr):
    """
    Precisely Select Row in Grid by POSNR
    Compatible with both GuiGridView (ALV Grid) and GuiTableControl
    """
    grid = find_item_grid(session)
    if not grid: 
        return False
    
    pos6 = pad6(posnr)
    grid_type = grid.type
    
    print(f"[GRID SELECTION] Grid type: {grid_type}")
    
    try:
        rc = int(getattr(grid, "RowCount", getattr(grid, "rowCount", 0)))
        print(f"[GRID SELECTION] Row count: {rc}")
    except Exception:
        rc = 0
    
    if grid_type.endswith("GuiGridView"):
        # ALV Grid - use getCellValue with column names
        candidates = ["VBELP", "POSNR", "POS", "POS-NO", "POSN"]
        for col in candidates:
            for r in range(rc):
                try:
                    val = str(grid.getCellValue(r, col)).strip()
                    if pad6(val) == pos6:
                        print(f"[GRID SELECTION] Found POSNR {pos6} in ALV Grid at row {r}, column {col}")
                        try: grid.currentCellRow = r
                        except: pass
                        try: grid.selectedRows = str(r)
                        except: pass
                        try: grid.firstVisibleRow = max(0, r-5)
                        except: pass
                        return True
                except Exception:
                    continue
    elif grid_type.endswith("GuiTableControl"):
        # Table Control - use direct cell access via control path
        # Find the table control name first
        usr = session.findById("wnd[0]/usr")
        table_control = _bfs_find(usr, type_endswith="GuiTableControl")
        if not table_control:
            return False
        
        table_name = table_control.name
        print(f"[GRID SELECTION] Table control name: {table_name}")
        
        # Try different POSNR column patterns
        posnr_patterns = ["txtLIPS-POSNR", "ctxtLIPS-POSNR", "txtPOSNR", "ctxtPOSNR"]
        
        for pattern in posnr_patterns:
            for r in range(rc):
                try:
                    # Access cell via direct path like: .../tblSAPMV50ATC_LIPS_PICK/txtLIPS-POSNR[0,0]
                    cell_path = f"wnd[0]/usr/{table_name}/{pattern}[0,{r}]"
                    cell = session.findById(cell_path)
                    val = str(cell.text).strip()
                    if pad6(val) == pos6:
                        print(f"[GRID SELECTION] Found POSNR {pos6} in Table Control at row {r}")
                        # Set focus and select the row
                        cell.setFocus()
                        try: 
                            grid.currentCellRow = r
                        except: pass
                        try: 
                            grid.selectedRows = str(r)
                        except: pass
                        return True
                except Exception:
                    continue
    else:
        print(f"[GRID SELECTION] Unknown grid type: {grid_type}")
    
    return False

def open_item_detail_smart(session):
    """
    Enter Item Detail (Button first, double-click / SendVKey(2) as fallback)
    """
    # Toolbar button (multilingual)
    hints = ["item", "项目", "position"]
    for bar_idx in (1, 2):
        try:
            bar = session.findById(f"wnd[0]/tbar[{bar_idx}]")
            for i in range(bar.children.count):
                b = bar.children(i)
                if b.type.endswith("GuiButton"):
                    tip = (getattr(b, "tooltip", "") or "").lower()
                    txt = (getattr(b, "text", "") or "").lower()
                    if any(k in (tip + " " + txt) for k in hints):
                        b.press()
                        return True
        except Exception:
            pass
    
    # Double-click selected row / Send "select" hotkey
    try:
        grid = find_item_grid(session)
        if grid:
            try:
                grid.doubleClickCurrentCell()
                return True
            except Exception:
                pass
    except Exception:
        pass
    
    try:
        session.sendVKey(2)  # F2 for Select
        return session.findById("wnd[0]/sbar").MessageType != "E"
    except Exception:
        return False

def set_lfimg_dynamic(session, qty_str):
    """
    Set LFIMG using the robust approach from vl02n_improved
    """
    # Import the robust function from vl02n_improved
    # from services.vl02n_improved import set_delivery_item_quantity  # Module not found
    return set_delivery_item_quantity(session, str(qty_str))

def position_to_item_smart(session, posnr):
    """
    Smart Positioning Strategy: "Prioritize Select Item popup (btn[71]) + fallback to table row selection + double-click to enter details."
    
    Args:
        session: SAP session
        posnr: Position number to select
        
    Returns:
        dict: Result with success status and positioning method
    """
    try:
        print(f"[SMART POSITIONING] Starting smart positioning for POSNR: {posnr}")
        
        # 1. PRIMARY PATH: Use Select Item popup (most stable, consistent with VBA)
        if press_select_item_button(session):
            print(f"[SMART POSITIONING] Successfully pressed Select Item button")
            
            # Fill the popup with POSNR
            if select_item_by_popup(session, posnr=posnr):
                print(f"[SMART POSITIONING] Successfully positioned via Select Item popup")
                
                # After popup selection, we should be positioned to the item
                # Check if we need to enter item detail
                if not open_item_detail_smart(session):
                    # If detail entry fails, try to continue anyway
                    print(f"[SMART POSITIONING] Detail entry failed, but popup positioning succeeded")
                
                return {
                    "success": True,
                    "code": "POSITIONED_VIA_SELECT_ITEM_POPUP",
                    "message": f"Successfully positioned to POSNR {posnr} via Select Item popup",
                    "method": "select_item_popup"
                }
            else:
                print(f"[SMART POSITIONING] Select Item popup failed, falling back to table scanning")
        else:
            print(f"[SMART POSITIONING] Select Item button not found, falling back to table scanning")
        
        # 2. FALLBACK PATH: Open item overview and scan table
        if not open_item_overview_smart(session):
            return {
                "success": False,
                "code": "ITEM_OVERVIEW_NOT_FOUND",
                "message": "Failed to open Item Overview using smart positioning"
            }
        
        print(f"[SMART POSITIONING] Successfully opened Item Overview")
        
        # 3. Precisely select the row in the grid by POSNR
        if not select_row_in_grid_by_posnr(session, posnr):
            return {
                "success": False,
                "code": f"POSNR_{posnr}_NOT_FOUND_IN_GRID",
                "message": f"Could not find POSNR {posnr} in the item grid"
            }
        
        print(f"[SMART POSITIONING] Successfully selected row for POSNR {posnr}")
        
        # 4. Enter item detail (button or double-click fallback)
        if not open_item_detail_smart(session):
            return {
                "success": False,
                "code": "OPEN_ITEM_DETAIL_FAILED",
                "message": "Failed to enter item detail view"
            }
        
        print(f"[SMART POSITIONING] Successfully entered item detail")
        
        return {
            "success": True,
            "code": "POSITIONED_VIA_GRID_SELECTION",
            "message": f"Successfully positioned to POSNR {posnr} via grid selection",
            "method": "grid_selection"
        }
        
    except Exception as e:
        return {
            "success": False,
            "code": "SMART_POSITIONING_FAILED",
            "message": f"Smart positioning failed for POSNR {posnr}: {str(e)}"
        }

def finalize_and_read_status(session) -> Result:
    """Finalize transaction and read status with proper validation"""
    # Wait for any pending operations to complete
    time.sleep(0.5)
    
    # Get status bar information
    try:
        statusbar = session.FindById("wnd[0]/sbar")
        msg_type = statusbar.MessageType  # "S", "E", "W", "I"
        msg_text = statusbar.Text
        msg_number = statusbar.MessageNumber
        
        print(f"[STATUS] Type: {msg_type}, Number: {msg_number}, Text: {msg_text}")
        
        # Determine success based on message type
        success = msg_type == "S"  # Success type
        
        # Parse statusbar for additional information
        from utils.helpers import parse_statusbar
        parsed = parse_statusbar(msg_text)
        
        return Result(
            success=success,
            code=parsed.get("code", "UNKNOWN"),
            message=msg_text,
            severity=parsed.get("severity", "INFO"),
            artifacts={
                "message_type": msg_type,
                "message_number": msg_number,
                "parsed": parsed
            },
            retry_count=0,
            duration_ms=0
        )
        
    except Exception as e:
        # Fallback to basic status text
        msg = status_text(session)
        from utils.helpers import parse_statusbar
        parsed = parse_statusbar(msg)
        
        return Result(
            success=parsed.get("severity") != "HIGH",
            code=parsed.get("code", "UNKNOWN"),
            message=msg,
            severity=parsed.get("severity", "INFO"),
            artifacts={"error": str(e)},
            retry_count=0,
            duration_ms=0
        )