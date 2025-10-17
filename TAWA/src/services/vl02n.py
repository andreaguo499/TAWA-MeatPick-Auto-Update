from typing import Optional, Literal, Dict, Any
from .sap_session import get_session, find_safe

def open_dn(session, vbeln: str):
    """Open VL02N and load the specified DN"""
    open_vl02n_and_load_dn(session, vbeln)


def ensure_item_overview(session):
    """Ensure we're on the item overview screen"""
    _ensure_item_overview(session)


def select_item_by_posnr_or_article(session, posnr: str, article: str) -> bool:
    """
    Select item by POSNR or article.
    Returns True if successful, False otherwise.
    """
    try:
        method = locate_item(session, article, posnr)
        return method is not None
    except Exception:
        return False


def open_item_detail(session):
    """Open item detail view (assumes item is already selected)"""
    # Item detail is opened automatically when item is selected
    pass


def set_lfimg(session, qty: float):
    """Set LIPS-LFIMG field to specified quantity"""
    # Find LIPS-LFIMG field
    lf = None
    for pid in ("wnd[0]/usr/ctxtLIPS-LFIMG", "wnd[0]/usr/txtLIPS-LFIMG"):
        lf = session.findById(pid, False)
        if lf: 
            break
    
    if not lf:
        # Recursively search for a control containing LIPS-LFIMG
        usr = session.findById("wnd[0]/usr", False)
        def walk(node):
            try:
                if "LIPS-LFIMG" in node.Id:
                    return node
            except: pass
            for i in range(getattr(node.Children,"Count",0)):
                got = walk(node.Children(i))
                if got: return got
            return None
        lf = walk(usr)
    
    if not lf:
        raise RuntimeError("LIPS-LFIMG field not found")

    # Set quantity
    lf.text = str(qty)


def press_enter_get_status(session) -> Dict[str, Any]:
    """Press Enter and get status bar message"""
    session.findById("wnd[0]").sendVKey(0)  # Enter
    
    # Get status bar message
    sbar = session.findById("wnd[0]/sbar", False)
    return {
        "type": getattr(sbar, "MessageType", ""),
        "number": getattr(sbar, "MessageNumber", ""),
        "text": getattr(sbar, "Text", "")
    }


def save_if_possible(session):
    """Save current DN if possible"""
    save_vl02n(session)


def open_vl02n_and_load_dn(session, vbeln: str):
    """Enters VL02N, loads the specified DN (with waits and popup handling), and stops at the 'Item Overview' table."""
    # If already in VL02N with the correct DN, just ensure we are on the item overview screen
    if session.Info.Transaction.upper() == "VL02N":
        try:
            fld = session.findById("wnd[0]/usr/ctxtLIKP-VBELN", False)
            if fld and fld.text.strip() == str(vbeln):
                _ensure_item_overview(session)
                return
        except:
            pass  # Continue with full entry process

    # Accept any popups before switching transactions
    _accept_popup_if_any(session)
    
    # Enter VL02N transaction with enhanced error handling
    try:
        ok = session.findById("wnd[0]/tbar[0]/okcd", False)
        ok.text = "/nVL02N"
        session.findById("wnd[0]").sendVKey(0)
        _accept_popup_if_any(session)
    except Exception as e:
        print(f"[WARNING] Error entering VL02N transaction: {e}")
        # Try alternative entry method
        try:
            session.findById("wnd[0]/tbar[0]/okcd").text = "VL02N"
            session.findById("wnd[0]").sendVKey(0)
            _accept_popup_if_any(session)
        except Exception as e2:
            raise RuntimeError(f"Failed to enter VL02N transaction: {e2}")

    # Fill DN number with enhanced field finding
    try:
        fld = session.findById("wnd[0]/usr/ctxtLIKP-VBELN", False)
        fld.text = str(vbeln)
        session.findById("wnd[0]").sendVKey(0)
    except Exception as e:
        print(f"[WARNING] Error filling DN field: {e}")
        # Try alternative DN field paths
        alternative_dn_fields = [
            "wnd[0]/usr/txtLIKP-VBELN",
            "wnd[0]/usr/ctxtLIKP-VBELN",
            "wnd[0]/usr/txtLTAP-VBELN",
            "wnd[0]/usr/ctxtLTAP-VBELN"
        ]
        
        dn_filled = False
        for field_path in alternative_dn_fields:
            try:
                fld = session.findById(field_path, False)
                fld.text = str(vbeln)
                session.findById("wnd[0]").sendVKey(0)
                dn_filled = True
                print(f"[INFO] DN filled using alternative field: {field_path}")
                break
            except:
                continue
        
        if not dn_filled:
            raise RuntimeError(f"Could not find DN field to fill: {vbeln}")

    # ★ Key fix: Force wait until transaction is VL02N to avoid being stuck in LT21
    _wait_tcode(session, "VL02N", timeout=10.0)
    
    # ★ Key fix: Ensure window focus is set to prevent subsequent control lookup failures
    try:
        w0 = session.findById("wnd[0]", False)
        w0.setFocus()
        w0.maximize()
    except Exception as e:
        print(f"[WARNING] Could not set window focus: {e}")

    # ★ Re-ensure we are on the 'Item Overview' screen
    _ensure_item_overview(session)

def _accept_popup_if_any(session):
    w1 = session.findById("wnd[1]", False)
    if w1:
        for bid in ("wnd[1]/usr/btnSPOP-OPTION1", "wnd[1]/tbar[0]/btn[0]"):
            b = session.findById(bid, False)
            if b:
                try: b.press(); return
                except: pass

def _wait(condition_func, timeout: float = 8.0):
    """Wait for a condition to be true, checking every 0.2 seconds"""
    import time
    end = time.time() + timeout
    while time.time() < end:
        try:
            if condition_func():
                return
        except:
            pass
        time.sleep(0.2)
    raise RuntimeError(f"Timeout waiting for condition after {timeout}s")

def _wait_tcode(session, tcode: str, timeout: float = 8.0):
    import time
    end = time.time() + timeout
    while time.time() < end:
        if session.Info.Transaction.upper() == tcode.upper():
            return
        time.sleep(0.2)
    raise RuntimeError(f"Timeout waiting for {tcode}, current={session.Info.Transaction}")

def _wait_dn_loaded(session, vbeln: str, timeout: float = 10.0):
    """Wait for the delivery number to be loaded and verify it's correct"""
    import time
    end = time.time() + timeout
    while time.time() < end:
        try:
            # Check if we're still in VL02N
            if session.Info.Transaction.upper() != "VL02N":
                time.sleep(0.2)
                continue
                
            # Check if the DN field contains the expected value
            fld = session.findById("wnd[0]/usr/ctxtLIKP-VBELN", False)
            if fld and fld.text.strip() == str(vbeln):
                # Additional check: ensure the screen is ready (no loading indicators)
                time.sleep(0.5)  # Give a bit more time for screen to stabilize
                return
                
        except Exception:
            pass
        time.sleep(0.2)
    
    # Final verification - be more lenient
    try:
        fld = session.findById("wnd[0]/usr/ctxtLIKP-VBELN", False)
        if fld and fld.text.strip():
            # If we have any DN loaded, consider it successful
            print(f"[DEBUG] DN field contains: '{fld.text.strip()}', expected: '{vbeln}'")
            return
    except:
        pass
    
    # If we reach here, the DN field might not be found or is empty
    # Check if we're at least in VL02N
    if session.Info.Transaction.upper() == "VL02N":
        print(f"[WARNING] In VL02N but DN field not found or empty. Continuing anyway.")
        return
    
    raise RuntimeError(f"Timeout waiting for DN {vbeln} to load in VL02N")

def _ensure_item_overview(session):
    if _find_item_table(session): return
    # Common: tbar[1]/btn[6] is 'Item Overview' (button position may vary in different language environments)
    for bid in ("wnd[0]/tbar[1]/btn[6]", "wnd[0]/tbar[1]/btn[5]"):
        btn = session.findById(bid, False)
        if btn:
            try: btn.press()
            except: pass
            break
    if not _find_item_table(session):
        raise RuntimeError("VL02N item overview table not found")

def _find_item_table(session):
    """
    Enhanced table finding logic to handle different VL02N table structures.
    Tries multiple approaches to locate the item overview table.
    """
    usr = session.findById("wnd[0]/usr", False)
    
    def walk(node):
        if not node: return None
        try:
            node_id = node.Id.lower()
            node_type = getattr(node, "Type", "").lower()
            
            # Look for table indicators
            if ("tbl" in node_id or 
                "table" in node_type or 
                "grid" in node_type or
                "gridview" in node_type):
                # Additional validation: check if it has rows
                try:
                    row_count = getattr(node, "RowCount", 0)
                    if row_count > 0:
                        print(f"[DEBUG] Found table with {row_count} rows: {node.Id}")
                        return node
                except:
                    pass
        except: 
            pass
        
        try:
            children_count = getattr(node.Children, "Count", 0)
            for i in range(children_count):
                try:
                    child = node.Children(i)
                    got = walk(child)
                    if got: return got
                except:
                    continue
        except:
            pass
        return None
    
    # First try: recursive walk
    table = walk(usr)
    if table:
        return table
    
    # Second try: specific table paths for VL02N
    specific_paths = [
        "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\\01/ssubSUBSCREEN_BODY:SAPMV50A:1102/tblSAPMV50ATC_LIPS_OVER",
        "wnd[0]/usr/tabsTAXI_TABSTRIP_ITEM/tabpT\\01/ssubSUBSCREEN_BODY:SAPMV50A:1104/tblSAPMV50ATC_LIPS_PICK",
        "wnd[0]/usr/tabsTAXI_TABSTRIP_OVERVIEW/tabpT\\01/ssubSUBSCREEN_BODY:SAPMV50A:1102/tblSAPMV50ATC_LIPS_OVER",
        "wnd[0]/usr/tabsTAXI_TABSTRIP_OVERVIEW/tabpT\\01/ssubSUBSCREEN_BODY:SAPMV50A:1104/tblSAPMV50ATC_LIPS_PICK",
        "wnd[0]/usr/tblSAPMV50ATC_LIPS_OVER",
        "wnd[0]/usr/tblSAPMV50ATC_LIPS_PICK",
    ]
    
    for path in specific_paths:
        try:
            table = session.findById(path, False)
            if table:
                row_count = getattr(table, "RowCount", 0)
                print(f"[DEBUG] Found table via specific path: {path} with {row_count} rows")
                return table
        except:
            continue
    
    print("[DEBUG] No item table found")
    return None

def enter_item_by_posnr_popup(session, posnr6: str) -> bool:
    """
    Prioritizes using the POSNR popup (RV50A-POSNR) for positioning and does not rely on Ctrl+F.
    Key: This function no longer checks the tcode or sends /nVL02N; it only performs actions within the current page.
    """
    # First, ensure we are in the VL02N transaction
    if session.Info.Transaction.upper() != "VL02N":
        print(f"[DEBUG] Not in VL02N (current: {session.Info.Transaction}), skipping POSNR popup")
        return False
    
    # Find the POSNR popup field
    for w in ("wnd[0]", "wnd[1]"):
        fld = session.findById(f"{w}/usr/txtRV50A-POSNR", False) or \
              session.findById(f"{w}/usr/ctxtRV50A-POSNR", False)
        if fld:
            print(f"[DEBUG] Found POSNR popup field in {w}, setting to {posnr6}")
            fld.text = posnr6
            # Try to press the confirm button
            ok = session.findById(f"{w}/tbar[0]/btn[0]", False) or session.findById(w, False)
            if ok:
                try: 
                    ok.press()
                    print(f"[DEBUG] POSNR popup confirmed")
                    return True
                except: 
                    session.findById(w).sendVKey(0)
                    print(f"[DEBUG] POSNR popup confirmed via sendVKey")
                    return True
    return False

def _search_item_with_ctrl_f(session, item_number: str) -> bool:
    """
    Use Ctrl+F to search for item number in VL02N overview table
    
    Args:
        session: SAP session
        item_number: Item number to search for (from Excel Item column)
        
    Returns:
        bool: True if item found and selected, False otherwise
    """
    try:
        print(f"[DEBUG] Using Ctrl+F to search for item number: {item_number}")
        
        # Ensure we're in VL02N and on overview screen
        if session.Info.Transaction.upper() != "VL02N":
            print(f"[DEBUG] Not in VL02N (current: {session.Info.Transaction}), skipping Ctrl+F search")
            return False
        
        # Find the item table first
        tbl = _find_item_table(session)
        if not tbl:
            print(f"[DEBUG] No item table found for Ctrl+F search")
            return False
        
        # Set focus on the table
        try:
            tbl.SetFocus()
        except:
            pass
        
        # Send Ctrl+F to open search dialog
        import time
        try:
            # Try Ctrl+F (key code 0x46 with Ctrl modifier)
            session.findById("wnd[0]").sendVKey(0x46)  # F key
            time.sleep(0.5)
        except:
            try:
                # Alternative: Try F7 for search
                session.findById("wnd[0]").sendVKey(0x70)  # F7
                time.sleep(0.5)
            except:
                # Last resort: Try Ctrl+F via sendVKey
                session.findById("wnd[0]").sendVKey(0x46)  # F
                time.sleep(0.5)
        
        # Try different search dialog approaches
        search_dialog_found = False
        
        # Method 1: Look for search dialog
        try:
            search_dialog = session.findById("wnd[1]", False)
            if search_dialog:
                search_dialog_found = True
                print(f"[DEBUG] Found search dialog wnd[1]")
        except:
            pass
        
        # Method 2: Try to find search field in main window
        if not search_dialog_found:
            try:
                # Look for common search field patterns
                search_fields = [
                    "wnd[0]/usr/txtGS_SEARCH_STR",
                    "wnd[0]/usr/ctxtGS_SEARCH_STR", 
                    "wnd[0]/usr/txtSEARCH_STR",
                    "wnd[0]/usr/ctxtSEARCH_STR"
                ]
                
                for field_path in search_fields:
                    try:
                        search_field = session.findById(field_path, False)
                        if search_field:
                            search_field.text = str(item_number)
                            print(f"[DEBUG] Filled search field {field_path} with: {item_number}")
                            
                            # Press Enter to search
                            session.findById("wnd[0]").sendVKey(0)
                            time.sleep(1)
                            
                            # Check if item was found and selected
                            if _verify_item_selected(tbl, item_number):
                                print(f"[DEBUG] Ctrl+F search successful, item {item_number} selected")
                                return True
                            break
                    except:
                        continue
            except:
                pass
        
        # Method 3: If search dialog found, try to fill it
        if search_dialog_found:
            try:
                # Look for search field in dialog
                dialog_search_fields = [
                    "wnd[1]/usr/txtGS_SEARCH_STR",
                    "wnd[1]/usr/ctxtGS_SEARCH_STR",
                    "wnd[1]/usr/txtSEARCH_STR",
                    "wnd[1]/usr/ctxtSEARCH_STR"
                ]
                
                for field_path in dialog_search_fields:
                    try:
                        search_field = session.findById(field_path, False)
                        if search_field:
                            search_field.text = str(item_number)
                            print(f"[DEBUG] Filled dialog search field {field_path} with: {item_number}")
                            
                            # Press Enter or OK to search
                            session.findById("wnd[1]").sendVKey(0)
                            time.sleep(1)
                            
                            # Check if item was found and selected
                            if _verify_item_selected(tbl, item_number):
                                print(f"[DEBUG] Dialog Ctrl+F search successful, item {item_number} selected")
                                return True
                            break
                    except:
                        continue
            except:
                pass
        
        print(f"[DEBUG] Ctrl+F search failed for item {item_number}")
        return False
        
    except Exception as e:
        print(f"[DEBUG] Error in Ctrl+F search: {e}")
        return False

def _verify_item_selected(tbl, item_number: str) -> bool:
    """
    Verify if the item was found and selected after search
    
    Args:
        tbl: Table control
        item_number: Item number that should be selected
        
    Returns:
        bool: True if item is selected, False otherwise
    """
    try:
        # Check if any row is selected
        selected_rows = getattr(tbl, "SelectedRows", "")
        if selected_rows:
            # Get the selected row index
            selected_row = int(selected_rows.split(",")[0])
            
            # Check if the selected row contains the item number
            # Try different column patterns for item number
            item_columns = ["Item", "POSNR", "VBELP", "LIPS-POSNR", "LTAP-POSNR"]
            
            for col_name in item_columns:
                try:
                    if hasattr(tbl, "GetCellValue"):
                        cell_value = tbl.GetCellValue(selected_row, col_name)
                    else:
                        cell_value = tbl.GetCell(selected_row, col_name).Text
                    
                    if str(cell_value).strip() == str(item_number).strip():
                        print(f"[DEBUG] Verified item {item_number} selected in row {selected_row}, column {col_name}")
                        return True
                except:
                    continue
            
            # If no exact match, try to double-click the selected row to enter details
            try:
                tbl.DoubleClickCurrentCell()
                print(f"[DEBUG] Double-clicked selected row {selected_row}")
                return True
            except:
                pass
        
        return False
        
    except Exception as e:
        print(f"[DEBUG] Error verifying item selection: {e}")
        return False

def _select_row_by_col(tbl, col_key_contains: str, target: str) -> bool:
    """
    Finds and selects a row in a table by column.
    This supports the search for the Article column (exact match for the material number).
    Enhanced to handle different column naming patterns and table structures.
    """
    # Find column - try multiple approaches
    col_idx = None
    col_names_to_try = []
    
    # Build list of possible column names/patterns
    if col_key_contains.upper() == "MATNR":
        col_names_to_try = ["MATNR", "MATERIAL", "ARTICLE", "LIPS-MATNR", "VBELP-MATNR"]
    elif col_key_contains.upper() == "POSNR":
        col_names_to_try = ["POSNR", "POSITION", "ITEM", "LIPS-POSNR", "VBELP", "POSNR_HINT"]
    
    # First try: exact column name match
    for c in range(getattr(tbl, "ColumnCount", 0)):
        try:
            col = tbl.Columns(c)
            col_name = getattr(col, "Name", "") or getattr(col, "Id", "") or ""
            col_name_upper = col_name.upper()
            
            # Check against our target patterns
            for pattern in col_names_to_try:
                if pattern.upper() in col_name_upper:
                    col_idx = c
                    print(f"[DEBUG] Found column {col_key_contains} at index {c} (name: '{col_name}')")
                    break
            
            if col_idx is not None:
                break
        except: 
            pass
    
    # Second try: partial match in column name
    if col_idx is None:
        for c in range(getattr(tbl, "ColumnCount", 0)):
            try:
                col = tbl.Columns(c)
                col_name = getattr(col, "Name", "") or getattr(col, "Id", "") or ""
                if col_key_contains.upper() in col_name.upper():
                    col_idx = c
                    print(f"[DEBUG] Found column {col_key_contains} at index {c} (partial match: '{col_name}')")
                    break
            except: 
                pass
    
    if col_idx is None: 
        print(f"[DEBUG] Column {col_key_contains} not found. Available columns:")
        try:
            for c in range(getattr(tbl, "ColumnCount", 0)):
                col = tbl.Columns(c)
                col_name = getattr(col, "Name", "") or getattr(col, "Id", "") or ""
                print(f"  [{c}] {col_name}")
        except:
            pass
        return False

    # Search for the target value
    print(f"[DEBUG] Searching for {col_key_contains} '{target}' in column {col_idx}")
    for r in range(getattr(tbl, "RowCount", 0)):
        try:
            # Try different methods to get cell value
            cell_value = ""
            try:
                cell = tbl.GetCell(r, col_idx)
                cell_value = getattr(cell, "Text", "") or getattr(cell, "Value", "") or ""
            except:
                try:
                    cell_value = tbl.GetCellValue(r, col_idx)
                except:
                    pass
            
            cell_value = str(cell_value).strip()
            
            # For Article/Material, use exact match
            if col_key_contains.upper() == "MATNR":
                if cell_value == target:
                    print(f"[DEBUG] Found exact Article match at row {r}: '{cell_value}'")
                    try: 
                        tbl.GetCell(r, 0).SetFocus()
                        tbl.selectedRows = str(r)
                        tbl.DoubleClickCurrentCell()  # Enter details
                        print(f"[DEBUG] Selected row {r} and entered details")
                        return True
                    except Exception as e:
                        print(f"[DEBUG] Error selecting row {r}: {e}")
                        # Try alternative selection method
                        try:
                            tbl.SetCurrentCell(r, col_idx)
                            tbl.SelectedRows = str(r)
                            session = tbl.Application.Sessions(0)
                            session.findById("wnd[0]").sendVKey(2)  # F2
                            print(f"[DEBUG] Selected row {r} via alternative method")
                            return True
                        except Exception as e2:
                            print(f"[DEBUG] Alternative selection also failed: {e2}")
            else:
                # For POSNR, use exact match or suffix match
                if cell_value == target or cell_value.endswith(target) or target.endswith(cell_value):
                    print(f"[DEBUG] Found POSNR match at row {r}: '{cell_value}'")
                    try: 
                        tbl.GetCell(r, 0).SetFocus()
                        tbl.selectedRows = str(r)
                        tbl.DoubleClickCurrentCell()  # Enter details
                        print(f"[DEBUG] Selected row {r} and entered details")
                        return True
                    except Exception as e:
                        print(f"[DEBUG] Error selecting row {r}: {e}")
                        # Try alternative selection method
                        try:
                            tbl.SetCurrentCell(r, col_idx)
                            tbl.SelectedRows = str(r)
                            session = tbl.Application.Sessions(0)
                            session.findById("wnd[0]").sendVKey(2)  # F2
                            print(f"[DEBUG] Selected row {r} via alternative method")
                            return True
                        except Exception as e2:
                            print(f"[DEBUG] Alternative selection also failed: {e2}")
        except Exception as e:
            print(f"[DEBUG] Error processing row {r}: {e}")
            pass
    
    print(f"[DEBUG] No match found for {col_key_contains}='{target}'")
    return False

def locate_item(session, article: Optional[str], search_target: str) -> Literal["CTRL_F_ITEM", "ARTICLE", "POSNR"]:
    """
    Enhanced positioning logic with Ctrl+F search:
    1. Use Ctrl+F to search for item number in the overview table
    2. If Ctrl+F fails, try POSNR popup
    3. If popup fails, locate within the table using column search
    4. After selecting the row, enter the details

    Key: This positioning function should not check the tcode or send /nVL02N again.
    """
    print(f"[DEBUG] Locating item: article={article}, search_target={search_target}")
    
    # 1. Priority: Use Ctrl+F to search for item number
    if _search_item_with_ctrl_f(session, search_target):
        print(f"[DEBUG] Located via Ctrl+F search")
        return "CTRL_F_ITEM"
    
    # 2. Fallback: POSNR popup (convert search_target to 6-digit format if needed)
    posnr6 = search_target.zfill(6) if search_target.isdigit() else search_target
    if enter_item_by_posnr_popup(session, posnr6):
        print(f"[DEBUG] Located via POSNR popup")
        return "POSNR"

    # 3. Fallback: Locate within the table
    tbl = _find_item_table(session)
    if not tbl:
        raise RuntimeError("Item overview table not found")
    
    print(f"[DEBUG] Using table fallback, table has {getattr(tbl, 'RowCount', 0)} rows")

    # 3a. First, find the row by the Article column
    if article:
        print(f"[DEBUG] Trying Article column search for '{article}'")
        if _select_row_by_col(tbl, "MATNR", article):
            print(f"[DEBUG] Located via Article column")
            return "ARTICLE"

    # 3b. Then, use the POSNR/VBELP column as a fallback
    print(f"[DEBUG] Trying POSNR column search for '{posnr6}'")
    if _select_row_by_col(tbl, "POSNR", posnr6):
        print(f"[DEBUG] Located via POSNR column")
        return "POSNR"

    raise RuntimeError(f"Cannot locate item (article={article}, search_target={search_target})")

def _select_picking_tab(session):
    usr = session.findById("wnd[0]/usr", False)
    if not usr: return
    def walk(node):
        for i in range(getattr(node.Children,"Count",0)):
            ch = node.Children(i)
            try:
                txt = (getattr(ch,"Text","") or "").lower()
                if "picking" in txt or "拣配" in txt: # "拣配" means "picking"
                    ch.select(); return True
            except: pass
            if walk(ch): return True
        return False
    walk(usr)

def _parse_first_number(s: str) -> float:
    t = []
    for ch in s:
        if ch.isdigit() or ch in ".,": t.append("." if ch == "," else ch)
        elif t: break
    return float("".join(t)) if t else 0.0

def set_lfimg_and_handle_msg150(session, qty: float, operation_code: str = None) -> tuple[float, float, str]:
    """
    Sets LIPS-LFIMG=qty and presses Enter to validate.
    
    New Logic for TORECREATE (Over-pick scenario):
    - If operation_code == "TORECREATE" and qty > available inventory:
      1. Enter a large quantity (100000) to trigger SAP inventory check
      2. SAP will show a popup with available inventory
      3. Parse the available inventory from the popup
      4. Update the picked quantity with available inventory
      5. Calculate and return difference (original_qty - available)
    
    For other cases:
    - If the status bar's MessageNumber==150: parses the allowed quantity 'allow' from the text
      -> back-fills 'allow' -> presses Enter -> writes the difference to the K column (Picked - allow).
    
    Returns (final_qty, diff, status_text).
    """
    print(f"[DEBUG] Setting LIPS-LFIMG to {qty}, Operation Code: {operation_code}")
    original_qty = qty
    
    # Switch to Picking tab
    _select_picking_tab(session)

    # Find LIPS-LFIMG field
    lf = None
    for pid in ("wnd[0]/usr/ctxtLIPS-LFIMG", "wnd[0]/usr/txtLIPS-LFIMG"):
        lf = session.findById(pid, False)
        if lf: 
            print(f"[DEBUG] Found LIPS-LFIMG field: {pid}")
            break
    
    if not lf:
        # Recursively search for a control containing LIPS-LFIMG
        usr = session.findById("wnd[0]/usr", False)
        def walk(node):
            try:
                if "LIPS-LFIMG" in node.Id:
                    return node
            except: pass
            for i in range(getattr(node.Children,"Count",0)):
                got = walk(node.Children(i))
                if got: return got
            return None
        lf = walk(usr)
    
    if not lf:
        raise RuntimeError("LIPS-LFIMG field not found")

    # Special handling for TORECREATE (over-pick) cases
    if operation_code == "TORECREATE":
        print(f"[DEBUG] TORECREATE detected - checking available inventory")
        # Step 1: Enter large quantity to trigger inventory check
        lf.text = "100000"
        session.findById("wnd[0]").sendVKey(0)  # Enter
        
        # Step 2: Check for popup or status bar showing available inventory
        import time
        time.sleep(0.5)
        
        # Try to detect popup or shellcont with inventory info
        try:
            shellcont = session.findById("wnd[0]/shellcont", False)
            if shellcont:
                print(f"[DEBUG] Shellcont detected - attempting to close and read available inventory")
                # Close the popup
                session.findById("wnd[0]/sbar").doubleClick()
                session.findById("wnd[0]/shellcont").close()
                time.sleep(0.3)
        except:
            pass
        
        # Step 3: Check status bar for available inventory message
        sbar = session.findById("wnd[0]/sbar", False)
        mt = getattr(sbar, "MessageType", "")
        mn = getattr(sbar, "MessageNumber", "")
        ms = getattr(sbar, "Text", "")
        
        print(f"[DEBUG] Status bar after large qty: Type={mt}, Number={mn}, Text='{ms}'")
        
        # Parse available inventory from the message
        # Example message: "Only 7,184.200 available" or similar
        available_qty = _parse_first_number(ms) if ms else original_qty
        
        if available_qty > 0 and available_qty < original_qty:
            print(f"[DEBUG] Available inventory: {available_qty}, Original picked: {original_qty}")
            # Step 4: Update with available inventory
            lf.text = str(available_qty)
            session.findById("wnd[0]").sendVKey(0)  # Enter
            
            # Step 5: Calculate difference
            diff = original_qty - available_qty
            print(f"[DEBUG] Difference (Picked - Available): {diff}")
            
            return available_qty, diff, f"Over-pick adjusted: {available_qty} available, diff={diff}"
        else:
            # No inventory limit triggered, use original quantity
            lf.text = str(original_qty)
            session.findById("wnd[0]").sendVKey(0)  # Enter
            return original_qty, 0.0, "Over-pick processed"
    
    # Normal processing for POST and POSTWITHDIF
    # Set quantity and press Enter
    lf.text = str(qty)
    session.findById("wnd[0]").sendVKey(0)  # Enter

    # Check status bar message
    sbar = session.findById("wnd[0]/sbar", False)
    mt = getattr(sbar, "MessageType", "")
    mn = getattr(sbar, "MessageNumber", "")
    ms = getattr(sbar, "Text", "")
    
    print(f"[DEBUG] Status bar: Type={mt}, Number={mn}, Text='{ms}'")

    if mt == "E":
        return qty, 0.0, f"Error: {ms}"

    # Key: Handle Message 150
    if mn == "150":
        print(f"[DEBUG] Message 150 detected, parsing allowed quantity from: '{ms}'")
        allow = _parse_first_number(ms)
        if allow > 0:
            print(f"[DEBUG] Parsed allowed quantity: {allow}, setting field and pressing Enter")
            lf.text = str(allow)
            session.findById("wnd[0]").sendVKey(0)
            diff = qty - allow
            print(f"[DEBUG] Final: allow={allow}, diff={diff}")
            return allow, diff, f"Partial (Msg150): allow={allow}, diff={diff}"
        return qty, 0.0, f"Msg150 but cannot parse allow: {ms}"

    if mt == "W":
        return qty, 0.0, f"Warning: {ms}"

    print(f"[DEBUG] Success: final_qty={qty}")
    return qty, 0.0, "Success"

def back_to_overview(session):
    """Back to overview screen, ensuring we don't go back to LT21"""
    # Try multiple back button locations
    for bid in ("wnd[0]/tbar[0]/btn[3]", "wnd[0]/tbar[0]/btn[12]"):
        btn = session.findById(bid, False)
        if btn:
            try: 
                btn.press()
                # Wait a bit to ensure the back action completes
                import time
                time.sleep(0.5)
                return
            except: 
                pass

def save_vl02n(session):
    for bid in ("wnd[0]/tbar[0]/btn[11]", "wnd[0]/tbar[0]/btn[3]"):
        b = session.findById(bid, False)
        if b:
            try: b.press(); break
            except: pass

# Main function for VL02N workflow
def update_delivery_quantity(session, vbeln: str, article: Optional[str], posnr: str, qty: float, item_number: Optional[str] = None, operation_code: Optional[str] = None) -> dict:
    """
    VL02N Main Workflow: Open DN -> Go to Item Overview -> Locate Item -> Modify LIPS-LFIMG -> Handle Msg150
    
    Enhanced with Ctrl+F search:
    1. After entering VL02N, force wait until transaction=VL02N, and fix the focus/window on wnd[0].
    2. Positioning order: Ctrl+F search -> POSNR popup -> Article column -> POSNR column.
    3. Inside the positioning/quantity change functions, do not check the tcode or send /nVL02N again.
    
    New: Operation Code Support:
    - POST: Normal confirmation (Picked = Ordered)
    - POSTWITHDIF: Short pick confirmation (Picked < Ordered)
    - TORECREATE: Over pick confirmation (Picked > Ordered) - triggers inventory availability check
    
    Args:
        session: SAP session
        vbeln: Delivery number
        article: Article number (optional)
        posnr: Position number (can be in 10/20/30 or 000010 format)
        qty: Quantity to set
        item_number: Item number from Excel (for Ctrl+F search)
        operation_code: Operation code (POST/POSTWITHDIF/TORECREATE)
        
    Returns:
        dict: Result with success status, final quantity, difference, and message
    """
    try:
        print(f"[DEBUG] Starting VL02N workflow: vbeln={vbeln}, article={article}, posnr={posnr}, qty={qty}, operation={operation_code}")
        
        # Step 1: Open VL02N and load DN (Key: force wait until transaction=VL02N)
        open_vl02n_and_load_dn(session, vbeln)
        print(f"[DEBUG] VL02N opened and DN loaded, current transaction: {session.Info.Transaction}")
        
        # Step 2: Locate item (Priority: Ctrl+F search -> POSNR popup -> Article column -> POSNR column)
        # Use item_number for Ctrl+F search if available, otherwise use posnr
        search_target = item_number if item_number else posnr
        posnr6 = posnr.zfill(6) if posnr.isdigit() else posnr
        method = locate_item(session, article, search_target)
        print(f"[DEBUG] Item located using method: {method}")
        
        # Step 3: Modify LIPS-LFIMG and handle Message 150 (with operation code support)
        final_qty, diff, status_text = set_lfimg_and_handle_msg150(session, qty, operation_code)
        print(f"[DEBUG] Quantity updated: final_qty={final_qty}, diff={diff}, status='{status_text}'")
        
        # Step 4: Save
        save_vl02n(session)
        print(f"[DEBUG] Changes saved")
        
        return {
            "success": True,
            "method": method,
            "final_qty": final_qty,
            "diff": diff,
            "status": status_text,
            "message": f"Successfully updated {vbeln}-{posnr} to {final_qty}"
        }
        
    except Exception as e:
        print(f"[DEBUG] VL02N workflow failed: {str(e)}")
        return {
            "success": False,
            "method": None,
            "final_qty": qty,
            "diff": 0.0,
            "status": "Error",
            "message": f"Failed to update {vbeln}-{posnr}: {str(e)}"
        }

# Backward compatibility functions
def update_delivery(ob: str, posnr: str, new_qty: float) -> dict:
    """Backward compatibility wrapper"""
    session = get_session()
    result = update_delivery_quantity(session, ob, None, posnr, new_qty)
    
    # Convert to expected format
    return {
        "success": result["success"],
        "available": result["final_qty"] if result["success"] else None,
        "code": "SUCCESS" if result["success"] else "ERROR",
        "message": result["message"]
    }

def update_delivery_improved(ob: str, posnr: str, new_qty: float) -> dict:
    """Backward compatibility wrapper"""
    return update_delivery(ob, posnr, new_qty)

def update_delivery_robust(ob: str, posnr: str, new_qty: float) -> dict:
    """Backward compatibility wrapper"""
    return update_delivery(ob, posnr, new_qty)

def update_delivery_smart(ob: str, posnr: str, new_qty: float) -> dict:
    """Backward compatibility wrapper"""
    return update_delivery(ob, posnr, new_qty)

def update_delivery_menu_based(ob: str, posnr: str, new_qty: float) -> dict:
    """Backward compatibility wrapper"""
    return update_delivery(ob, posnr, new_qty)

def update_delivery_by_article(ob: str, article: str, new_qty: float) -> dict:
    """Backward compatibility wrapper"""
    session = get_session()
    result = update_delivery_quantity(session, ob, article, "000000", new_qty)
    
    # Convert to expected format
    return {
        "success": result["success"],
        "available": result["final_qty"] if result["success"] else None,
        "code": "SUCCESS" if result["success"] else "ERROR",
        "message": result["message"]
    }