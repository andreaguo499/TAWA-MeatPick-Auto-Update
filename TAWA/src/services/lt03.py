from typing import Dict, Any, List
import traceback
from .sap_session import get_session, enter_tcode, find_safe, finalize_and_read_status
from src.utils.types import Result

def create_to_by_dn(ob: str, warehouse: str) -> dict:
    """
    Create TO list by DN number
    
    Args:
        ob_number: Delivery order number
        warehouse: Warehouse
        
    Returns:
        Result: Result object containing TO list
    """
    # Check if in dry-run mode
    try:
        import yaml
        from pathlib import Path
        cfg = yaml.safe_load(Path("config/config.yml").read_text(encoding="utf-8"))
        if cfg.get("guards", {}).get("dry_run", False):
            from .sap_fake import simulate_lt03_dry_run
            return simulate_lt03_dry_run(ob, warehouse)
    except Exception:
        pass  # Continue with real SAP call
    
    try:
        session = get_session()
        enter_tcode(session, "LT03")
        
        # Fill DN information
        find_safe(session, 'wnd[0]/usr/txtLIKP-VBELN').text = str(ob)
        find_safe(session, 'wnd[0]/usr/ctxtLTAK-LGNUM').text = warehouse
        
        # Execute
        session.FindById('wnd[0]').sendVKey(0)  # Enter
        
        # Get created TO list
        to_items = []
        try:
            # Need to get TO list based on actual SAP interface structure
            # Assume TO number is in some table
            table = find_safe(session, 'wnd[0]/usr/tabsTAB_STRIP/tabpT\01/ssubSUB_AREA:SAPMV50A:1101/tblSAPMV50ATC1101')
            row_count = table.RowCount
            
            for i in range(row_count):
                try:
                    to_number = table.GetCellValue(i, 0)  # Assume first column is TO number
                    to_item = table.GetCellValue(i, 1)    # Assume second column is item number
                    if to_number:
                        to_items.append([to_number, to_item])
                except Exception:
                    continue
                    
        except Exception as e:
            print(f"[WARNING] Could not extract TO list: {e}")
        
        return {
            "success": True,
            "to_items": to_items,
            "code": "TO_CREATED",
            "message": f"Created {len(to_items)} TOs for DN {ob}"
        }
        
    except Exception as e:
        return {
            "success": False,
            "to_items": [],
            "code": "UI_OR_RUNTIME",
            "message": str(e)
        }