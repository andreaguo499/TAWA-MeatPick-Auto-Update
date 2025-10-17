"""
Pre-processing script for OCR_for_Picking_New.csv
Fills TO item numbers from SAP LT12 and calculates Dif column
"""
import sys
import pandas as pd
import time
from pathlib import Path
from typing import List, Tuple

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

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
        print(f"[ERROR] Failed to connect to SAP: {e}")
        return None

def query_lt12_items(session, to_number: str, lgnum: str = "SC1") -> List[Tuple[str, str]]:
    """
    Query LT12 for a given TO number and return a list of (Article, TO_Item) tuples.
    Uses dynamic table reading instead of fixed row positions.
    
    Args:
        session: SAP GUI session
        to_number: Transfer Order number
        lgnum: Warehouse number (default: SC1)
        
    Returns:
        List of (Article, TO_Item) tuples
    """
    try:
        # Navigate to LT12
        print(f"  -> Entering LT12 for TO {to_number}...")
        session.findById("wnd[0]/tbar[0]/okcd").text = "/nLT12"
        session.findById("wnd[0]").sendVKey(0)
        time.sleep(0.5)
        
        # Fill TO number and warehouse
        session.findById("wnd[0]/usr/txtLTAK-TANUM").text = str(to_number)
        session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").text = lgnum
        session.findById("wnd[0]").sendVKey(0)  # Execute
        time.sleep(1.5)
        
        # Read the table dynamically with scrolling
        items = []
        table_id = "wnd[0]/usr/sub:SAPML03T:0113"
        found_articles = set()  # Track unique articles to avoid duplicates
        
        # First, try to scroll through all pages to get complete data
        print(f"    -> Scrolling through LT12 table to find all articles...")
        max_scroll_attempts = 20  # Maximum scroll positions to try
        
        # Try different scroll positions to reveal all data
        for scroll_pos in range(max_scroll_attempts):
            try:
                print(f"    -> Trying scroll position {scroll_pos}...")
                # Set scroll position
                session.findById("wnd[0]/usr").verticalScrollbar.position = scroll_pos
                time.sleep(0.5)  # Wait for table to update
                
                # Now read visible rows at this scroll position
                row_idx = 0
                row_increment = 3
                max_attempts = 50
                consecutive_failures = 0
                max_consecutive_failures = 3
                found_at_this_scroll = 0
                
                while consecutive_failures < max_consecutive_failures and max_attempts > 0:
                    try:
                        max_attempts -= 1
                        material_field_id = f"{table_id}/ctxtLTAP-MATNR[{row_idx},5]"
                        
                        # Check if field exists
                        try:
                            material_field = session.findById(material_field_id)
                            material = material_field.text.strip()
                        except:
                            consecutive_failures += 1
                            row_idx += row_increment
                            continue
                        
                        if not material:
                            consecutive_failures += 1
                            row_idx += row_increment
                            continue
                        
                        # Skip if we already found this article
                        if material in found_articles:
                            row_idx += row_increment
                            continue
                        
                        # Found valid material, reset failure counter
                        consecutive_failures = 0
                        
                        # Enter this row to get TO item number
                        material_field.setFocus()
                        session.findById("wnd[0]").sendVKey(2)  # F2 to enter detail
                        time.sleep(0.8)
                        
                        # Read TO item (TAPOS)
                        try:
                            to_item_field = session.findById("wnd[0]/usr/txtLTAP-TAPOS")
                            to_item = to_item_field.text.strip()
                        except:
                            to_item = ""
                        
                        if material and to_item:
                            items.append((material, to_item))
                            found_articles.add(material)
                            found_at_this_scroll += 1
                            print(f"    [OK] Scroll {scroll_pos}, Row {row_idx}: Article={material}, TO item={to_item}")
                        
                        # Go back to list
                        session.findById("wnd[0]/tbar[0]/btn[3]").press()  # Back button
                        time.sleep(0.5)
                        
                        row_idx += row_increment
                        
                    except Exception as e:
                        print(f"    [WARNING] Error at scroll {scroll_pos}, row {row_idx}: {e}")
                        try:
                            # Try to go back if stuck in detail view
                            session.findById("wnd[0]/tbar[0]/btn[3]").press()
                            time.sleep(0.3)
                        except:
                            pass
                        consecutive_failures += 1
                        row_idx += row_increment
                
                print(f"    -> Found {found_at_this_scroll} new articles at scroll position {scroll_pos}")
                
                # If no new articles found at this scroll position, we might have reached the end
                if found_at_this_scroll == 0:
                    print(f"    -> No new articles found at scroll position {scroll_pos}, trying next...")
                
            except Exception as e:
                print(f"    [WARNING] Error at scroll position {scroll_pos}: {e}")
                continue
        
        print(f"    -> Finished reading table at row index {row_idx}")
        print(f"  [OK] LT12 query completed: Found {len(items)} items")
        
        # 添加详细的调试信息
        print(f"  [DEBUG] SAP LT12 query for TO {to_number} returned {len(items)} items:")
        for article, to_item in items:
            print(f"    - Article: {article}, TO item: {to_item}")
        
        return items
        
    except Exception as e:
        print(f"  [ERROR] Error querying LT12: {e}")
        import traceback
        traceback.print_exc()
        return []

def fill_to_items_from_sap(csv_path: str, lgnum: str = "SC1") -> bool:
    """
    Fill TO items from SAP LT12
    
    Args:
        csv_path: Path to CSV file
        lgnum: Warehouse number
        
    Returns:
        bool: True if successful, False otherwise
    """
    csv_file = Path(csv_path)
    
    if not csv_file.exists():
        print(f"[ERROR] CSV not found: {csv_path}")
        return False
    
    # Load CSV with proper data types
    df = pd.read_csv(csv_file, dtype=str, keep_default_na=False)
    print(f"[OK] CSV loaded: {len(df)} rows")
    
    # Connect to SAP
    session = get_sap_session()
    if not session:
        print("[ERROR] Could not connect to SAP")
        return False
    print("[OK] SAP session connected")
    
    # Get unique TO numbers that need TO item filling
    unique_tos = df[df['TO'].str.strip() != '']['TO'].unique()
    print(f"[OK] Found {len(unique_tos)} unique TOs to process: {list(unique_tos)}")
    
    total_updated = 0
    
    # Process each TO
    for idx, to_number in enumerate(unique_tos, 1):
        print(f"\n[{idx}/{len(unique_tos)}] Processing TO: {to_number}")
        
        # Query SAP LT12
        sap_items = query_lt12_items(session, to_number, lgnum)
        
        if not sap_items:
            print(f"  [WARNING] No items found in SAP for TO {to_number}")
            continue
        
        # Match and update CSV
        for article, to_item in sap_items:
            # Find rows with matching TO and Article
            mask = (df['TO'] == str(to_number)) & (df['Article'] == str(article))
            matched_count = mask.sum()
            
            print(f"  [DEBUG] Looking for Article {article} in TO {to_number}")
            print(f"  [DEBUG] Found {matched_count} matching rows")
            
            if matched_count > 0:
                df.loc[mask, 'TO item'] = str(to_item)
                print(f"  [OK] Updated {matched_count} row(s): Article {article} -> TO item {to_item}")
                total_updated += matched_count
            else:
                print(f"  [WARNING] No match in CSV for Article {article}")
                # 显示CSV中该TO的所有Article
                csv_articles = df[df['TO'] == str(to_number)]['Article'].tolist()
                print(f"  [DEBUG] Available Articles in CSV: {csv_articles}")
        
        # Small delay between TOs
        if idx < len(unique_tos):
            time.sleep(1)
    
    # Save updated CSV
    df.to_csv(csv_file, index=False, encoding="utf-8-sig")
    print(f"\n[OK] CSV updated and saved: {csv_file}")
    
    print(f"\n{'='*80}")
    print(f"Summary: {total_updated}/{len(df)} rows have TO item filled")
    print(f"{'='*80}")
    
    return True

def calculate_operation_code(csv_path: str) -> bool:
    """
    Calculate Operation Code based on Picked vs Ordered comparison
    
    Logic:
    - Picked = Ordered → POST (Normal confirmation)
    - Picked < Ordered → POSTWITHDIF (Short pick confirmation)
    - Picked > Ordered → TORECREATE (Over pick - requires TO recreation)
    
    Args:
        csv_path: Path to CSV file
        
    Returns:
        bool: True if successful
    """
    csv_file = Path(csv_path)
    
    if not csv_file.exists():
        print(f"[ERROR] CSV not found: {csv_path}")
        return False
    
    df = pd.read_csv(csv_file, dtype=str, keep_default_na=False)
    print(f"[OK] CSV loaded: {len(df)} rows")
    
    # Convert to numeric for comparison
    df['Ordered_num'] = pd.to_numeric(df['Ordered'], errors='coerce').fillna(0)
    df['Picked_num'] = pd.to_numeric(df['Picked'], errors='coerce').fillna(0)
    
    # Determine Operation Code
    operation_codes = []
    post_count = 0
    postwithdif_count = 0
    torecreate_count = 0
    
    for idx, row in df.iterrows():
        picked = row['Picked_num']
        ordered = row['Ordered_num']
        
        if picked == ordered:
            operation_codes.append('POST')
            post_count += 1
        elif picked < ordered:
            operation_codes.append('POSTWITHDIF')
            postwithdif_count += 1
        else:  # picked > ordered
            operation_codes.append('TORECREATE')
            torecreate_count += 1
    
    df['Operation'] = operation_codes
    
    # Drop temporary numeric columns
    df.drop(['Ordered_num', 'Picked_num'], axis=1, inplace=True)
    
    # Save updated CSV
    df.to_csv(csv_file, index=False, encoding="utf-8-sig")
    print(f"[OK] Operation Code calculated and saved: {csv_file}")
    
    # Show summary
    print(f"\nOperation Code Summary:")
    print(f"  - POST (Picked = Ordered): {post_count} rows")
    print(f"  - POSTWITHDIF (Picked < Ordered): {postwithdif_count} rows")
    print(f"  - TORECREATE (Picked > Ordered): {torecreate_count} rows")
    
    return True

def calculate_dif_column(csv_path: str) -> bool:
    """
    Calculate Dif column (Ordered - Picked)
    
    Note: This is the initial difference calculation.
    For TORECREATE cases, the Dif column will be updated during VL02N processing
    if the picked quantity exceeds available inventory.
    
    Args:
        csv_path: Path to CSV file
        
    Returns:
        bool: True if successful
    """
    csv_file = Path(csv_path)
    
    if not csv_file.exists():
        print(f"[ERROR] CSV not found: {csv_path}")
        return False
    
    df = pd.read_csv(csv_file)
    print(f"[OK] CSV loaded: {len(df)} rows")
    
    # Convert to numeric
    df['Ordered'] = pd.to_numeric(df['Ordered'], errors='coerce').fillna(0)
    df['Picked'] = pd.to_numeric(df['Picked'], errors='coerce').fillna(0)
    
    # Calculate difference: Ordered - Picked
    # Positive value = short pick (ordered more than picked)
    # Negative value = over pick (picked more than ordered)
    df['Dif'] = df['Ordered'] - df['Picked']
    
    # Save updated CSV
    df.to_csv(csv_file, index=False, encoding="utf-8-sig")
    print(f"[OK] Dif column calculated and saved: {csv_file}")
    
    # Show summary
    short_picks = (df['Dif'] > 0).sum()
    over_picks = (df['Dif'] < 0).sum()
    exact_picks = (df['Dif'] == 0).sum()
    
    print(f"\nDifference Summary:")
    print(f"  - Exact picks (Dif=0): {exact_picks} rows")
    print(f"  - Short picks (Dif>0): {short_picks} rows")
    print(f"  - Over picks (Dif<0): {over_picks} rows")
    
    return True

def preprocess_csv(csv_path: str, lgnum: str = "SC1", fill_to_items: bool = True, calc_dif: bool = True, calc_operation: bool = True):
    """
    Complete pre-processing of CSV file
    
    Args:
        csv_path: Path to CSV file
        lgnum: Warehouse number
        fill_to_items: Whether to fill TO items from SAP
        calc_dif: Whether to calculate Dif column
        calc_operation: Whether to calculate Operation Code
    """
    print("="*80)
    print("PRE-PROCESSING: OCR_for_Picking_New.csv")
    print("="*80)
    
    if fill_to_items:
        print("\n[STEP 1] Filling TO item numbers from SAP LT12...")
        if not fill_to_items_from_sap(csv_path, lgnum):
            print("[ERROR] Failed to fill TO items")
            return False
    
    if calc_operation:
        print("\n[STEP 2] Calculating Operation Code...")
        if not calculate_operation_code(csv_path):
            print("[ERROR] Failed to calculate Operation Code")
            return False
    
    if calc_dif:
        print("\n[STEP 3] Calculating Dif column...")
        if not calculate_dif_column(csv_path):
            print("[ERROR] Failed to calculate Dif column")
            return False
    
    print("\n" + "="*80)
    print("PRE-PROCESSING COMPLETED SUCCESSFULLY")
    print("="*80)
    
    return True

if __name__ == "__main__":
    csv_path = Path(r"D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New.csv")
    preprocess_csv(str(csv_path), lgnum="SC1", fill_to_items=True, calc_dif=True)

