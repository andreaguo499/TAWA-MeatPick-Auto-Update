"""
SAP Inventory Availability Check
Handles cases where picked quantity exceeds available stock in SAP
"""
import time
from typing import Dict, Optional
from pathlib import Path

def get_sap_session():
    """Connect to SAP GUI session"""
    try:
        import win32com.client as win32
        sap = win32.GetObject("SAPGUI")
        app = sap.GetScriptingEngine
        conn = app.Children(0)
        session = conn.Children(0)
        return session
    except Exception as e:
        print(f"✗ Failed to connect to SAP: {e}")
        return None

def query_available_stock_lt11(session, to_number: str, to_item: str, lgnum: str = "SC1") -> Optional[float]:
    """
    Query available stock for a TO item using LT11
    
    Args:
        session: SAP GUI session
        to_number: Transfer Order number
        to_item: TO item number
        lgnum: Warehouse number
        
    Returns:
        float: Available stock quantity, or None if error
    """
    try:
        # Navigate to LT11
        print(f"  → Querying LT11 for TO {to_number} item {to_item}...")
        session.findById("wnd[0]/tbar[0]/okcd").text = "/nLT11"
        session.findById("wnd[0]").sendVKey(0)
        time.sleep(0.5)
        
        # Fill TO information
        session.findById("wnd[0]/usr/txtLTAK-TANUM").text = str(to_number)
        session.findById("wnd[0]/usr/txtRL03T-TAPOS").text = str(to_item).zfill(4)
        session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").text = lgnum
        
        # Select "Pick + transfer" option
        try:
            session.findById("wnd[0]/usr/radRL03T-QENTR").select()
        except Exception:
            pass
        
        # Execute
        session.findById("wnd[0]").sendVKey(0)
        time.sleep(1.0)
        
        # Check for errors
        statusbar = session.findById("wnd[0]/sbar").Text
        if "error" in statusbar.lower() or "not found" in statusbar.lower():
            print(f"  ✗ Error from SAP: {statusbar}")
            return None
        
        # Try to read available quantity field
        try:
            # The available quantity field in LT11 (NISTA - Actual quantity)
            available_qty_field = session.findById("wnd[0]/usr/txtLTAP-NISTA")
            available_qty = float(available_qty_field.text.strip() or 0)
            print(f"  ✓ Available stock: {available_qty}")
            return available_qty
        except Exception as e:
            print(f"  ✗ Could not read available quantity: {e}")
            return None
        
    except Exception as e:
        print(f"  ✗ Error querying available stock: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        # Go back to initial screen
        try:
            session.findById("wnd[0]/tbar[0]/btn[3]").press()  # Back button
            time.sleep(0.3)
        except:
            pass

def check_and_update_dif_with_availability(csv_path: str, lgnum: str = "SC1", check_sap: bool = False) -> bool:
    """
    Check SAP inventory availability and update Dif column
    If picked_qty > available_stock in SAP, update Dif = picked_qty - available_stock
    
    Args:
        csv_path: Path to CSV file
        lgnum: Warehouse number
        check_sap: Whether to actually check SAP (set to False for quick calculation)
        
    Returns:
        bool: True if successful
    """
    import pandas as pd
    
    csv_file = Path(csv_path)
    if not csv_file.exists():
        print(f"✗ CSV not found: {csv_path}")
        return False
    
    df = pd.read_csv(csv_file)
    print(f"✓ CSV loaded: {len(df)} rows")
    
    # Convert to numeric
    df['Ordered'] = pd.to_numeric(df['Ordered'], errors='coerce').fillna(0)
    df['Picked'] = pd.to_numeric(df['Picked'], errors='coerce').fillna(0)
    
    if not check_sap:
        # Quick mode: Just calculate Ordered - Picked
        df['Dif'] = df['Ordered'] - df['Picked']
        print("✓ Dif column calculated (quick mode, no SAP check)")
    else:
        # Full mode: Check SAP for availability
        print("Checking SAP inventory availability...")
        session = get_sap_session()
        if not session:
            print("✗ Could not connect to SAP, falling back to quick calculation")
            df['Dif'] = df['Ordered'] - df['Picked']
        else:
            for idx, row in df.iterrows():
                to_number = str(row['TO']).strip()
                to_item = str(row['TO item']).strip()
                ordered = row['Ordered']
                picked = row['Picked']
                
                # Skip empty rows
                if not to_number or not to_item:
                    df.at[idx, 'Dif'] = ordered - picked
                    continue
                
                # If picked > ordered, check SAP availability
                if picked > ordered:
                    available = query_available_stock_lt11(session, to_number, to_item, lgnum)
                    if available is not None:
                        # If picked > available, the difference is what couldn't be picked
                        if picked > available:
                            df.at[idx, 'Dif'] = picked - available
                            print(f"  ⚠ TO {to_number} item {to_item}: Picked {picked} > Available {available}, Dif={picked-available}")
                        else:
                            # Normal case
                            df.at[idx, 'Dif'] = ordered - picked
                    else:
                        # Could not get availability, use normal calculation
                        df.at[idx, 'Dif'] = ordered - picked
                else:
                    # Normal case: ordered >= picked
                    df.at[idx, 'Dif'] = ordered - picked
    
    # Save updated CSV
    df.to_csv(csv_file, index=False, encoding="utf-8-sig")
    print(f"✓ CSV updated with Dif column: {csv_file}")
    
    # Show summary
    positive_dif = (df['Dif'] > 0).sum()
    negative_dif = (df['Dif'] < 0).sum()
    zero_dif = (df['Dif'] == 0).sum()
    
    print(f"\nDif Column Summary:")
    print(f"  - Zero difference (Dif=0): {zero_dif} rows")
    print(f"  - Short pick (Dif>0): {positive_dif} rows")
    print(f"  - Over pick (Dif<0): {negative_dif} rows")
    
    return True

if __name__ == "__main__":
    csv_path = Path(r"D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New.csv")
    # Set check_sap=True to actually query SAP for availability
    # Set check_sap=False for quick calculation without SAP queries
    check_and_update_dif_with_availability(str(csv_path), lgnum="SC1", check_sap=False)

