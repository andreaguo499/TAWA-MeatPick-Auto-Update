from typing import Dict, Any, List, Tuple
import traceback
from .sap_session import get_session, enter_tcode, find_safe, finalize_and_read_status
from src.utils.types import Result
from .lt23_excel_handler import list_open_to_by_dn_with_excel_export

def list_open_to_by_dn(ob: str, variant: str = "DEFAULT", main_excel_path: str = None) -> list[tuple[str,str]]:
    """
    List open TOs related to DN with Excel export support
    
    Args:
        ob: Delivery order number
        variant: Variant
        main_excel_path: Path to main Excel file for copying TO numbers
        
    Returns:
        List[Tuple[str, str]]: List of (TO number, TO item) tuples
    """
    # Use Excel export handler for better reliability
    return list_open_to_by_dn_with_excel_export(ob, variant, main_excel_path)