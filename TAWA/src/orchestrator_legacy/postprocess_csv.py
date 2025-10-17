"""
Post-processing script for OCR_for_Picking_New.csv
Writes Operation results from run_log back to CSV
"""
import sys
import pandas as pd
from pathlib import Path
from typing import Dict, Optional

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

def map_action_to_operation(action: str, to_recreate: bool) -> str:
    """
    Map decision action to Operation column value
    
    业务逻辑：
    - CONFIRM_POST: picked = ordered → POST（正常确认）
    - CONFIRM_POSTWITHDIF: picked < ordered → DIFFERENCE（短拣带差异）
    - CONFIRM_TORECREATE: picked > ordered 或 picked = 0 → TO RECREATE（需要重建TO）
    
    Args:
        action: Decision action (CONFIRM_POST, CONFIRM_POSTWITHDIF, CONFIRM_TORECREATE)
        to_recreate: Whether the TO needs to be recreated
        
    Returns:
        str: Operation value (POST, DIFFERENCE, TO RECREATE)
    """
    if to_recreate or action == "CONFIRM_TORECREATE":
        return "TO RECREATE"
    elif action == "CONFIRM_POSTWITHDIF":
        return "DIFFERENCE"
    elif action == "CONFIRM_POST":
        return "POST"
    else:
        return ""

def update_csv_from_runlog(csv_path: str, runlog_path: str) -> bool:
    """
    Update CSV file with Operation results from run log
    
    Args:
        csv_path: Path to CSV file
        runlog_path: Path to run log CSV
        
    Returns:
        bool: True if successful
    """
    csv_file = Path(csv_path)
    runlog_file = Path(runlog_path)
    
    if not csv_file.exists():
        print(f"✗ CSV not found: {csv_path}")
        return False
    
    if not runlog_file.exists():
        print(f"✗ Run log not found: {runlog_path}")
        return False
    
    # Load CSV
    df = pd.read_csv(csv_file, dtype=str, keep_default_na=False)
    print(f"✓ CSV loaded: {len(df)} rows")
    
    # Load run log
    df_log = pd.read_csv(runlog_file)
    print(f"✓ Run log loaded: {len(df_log)} rows")
    
    # Ensure Operation column exists
    if 'Operation' not in df.columns:
        df['Operation'] = ''
    
    # Convert TO and TO item to string for matching
    df['TO'] = df['TO'].astype(str).str.strip()
    df['TO item'] = df['TO item'].astype(str).str.strip()
    
    # Update Operation based on run log
    updated_count = 0
    
    # Debug: Show first few rows
    print(f"\nDebug - CSV first 3 rows:")
    print(df[['TO', 'TO item']].head(3).to_string())
    
    # Debug: Show unique TO items from run_log
    print(f"\nDebug - Run log unique TO items (last 5):")
    debug_log = df_log[['to', 'item']].tail(5)
    print(debug_log.to_string())
    
    for idx, log_row in df_log.iterrows():
        to_number = str(log_row.get('to', '')).strip()
        to_item_raw = log_row.get('item', '')
        
        # Normalize TO item: convert float to int if possible (3.0 -> 3)
        try:
            to_item_float = float(to_item_raw)
            if to_item_float.is_integer():
                to_item = str(int(to_item_float))
            else:
                to_item = str(to_item_raw).strip()
        except (ValueError, TypeError):
            to_item = str(to_item_raw).strip()
        
        action = log_row.get('action', '')
        to_recreate = log_row.get('to_recreate', False)
        
        if to_number and to_item and to_item != 'nan':
            # Find matching rows in CSV
            mask = (df['TO'] == to_number) & (df['TO item'] == to_item)
            
            if mask.any():
                operation = map_action_to_operation(action, to_recreate)
                df.loc[mask, 'Operation'] = operation
                updated_count += mask.sum()
                print(f"  ✓ Updated TO {to_number} item {to_item}: Operation={operation}")
            else:
                # Debug: Show why no match
                if idx >= len(df_log) - 3:  # Only show for last 3 entries
                    print(f"  ⚠ No match for TO={to_number}, item={to_item}")
    
    # Save updated CSV
    df.to_csv(csv_file, index=False, encoding="utf-8-sig")
    print(f"\n✓ CSV updated and saved: {csv_file}")
    print(f"✓ Updated {updated_count} rows with Operation values")
    
    # Show summary
    print(f"\nOperation Summary:")
    for op_type in ['POST', 'DIFFERENCE', 'TO RECREATE']:
        count = (df['Operation'] == op_type).sum()
        print(f"  - {op_type}: {count} rows")
    
    return True

def summarize_and_cleanup(csv_path: str) -> bool:
    """
    Summarize rows by OB and Item, applying TO RECREATE rule:
    If any row in the same OB+Item is marked TO RECREATE, the summarized row is marked TO RECREATE
    
    Args:
        csv_path: Path to CSV file
        
    Returns:
        bool: True if successful
    """
    csv_file = Path(csv_path)
    
    if not csv_file.exists():
        print(f"✗ CSV not found: {csv_path}")
        return False
    
    df = pd.read_csv(csv_file)
    print(f"✓ CSV loaded: {len(df)} rows")
    
    # Create aggregation key:
    # - If Item is empty, use OB + Article (don't aggregate empty Items together)
    # - If Item has value, use OB + Item (standard aggregation)
    def create_agg_key(row):
        ob = str(row['OB']).strip()
        item = str(row['Item']).strip()
        article = str(row.get('Article', '')).strip()
        
        if not item:  # Item is empty - use Article to keep rows separate
            return f"{ob}_ARTICLE_{article}"
        else:  # Item has value - use Item for aggregation
            return f"{ob}_ITEM_{item}"
    
    df['AggKey'] = df.apply(create_agg_key, axis=1)
    
    # Group by aggregation key
    def aggregate_operation(group):
        """If any row is TO RECREATE, the whole group is TO RECREATE"""
        if 'TO RECREATE' in group['Operation'].values:
            return 'TO RECREATE'
        elif 'DIFFERENCE' in group['Operation'].values:
            return 'DIFFERENCE'
        elif 'POST' in group['Operation'].values:
            return 'POST'
        else:
            return ''
    
    # Create summary
    summary = df.groupby(['AggKey'], as_index=False).agg({
        'Page Number': 'first',
        'TO': 'first',
        'TO item': 'first',
        'OB': 'first',
        'Item': 'first',
        'Ship To': 'first',
        'Article': 'first',
        'UOM': 'first',
        'Ordered': 'sum',
        'Picked': 'sum',
        'Operation': aggregate_operation,
        'Dif': 'sum',
        'Transfer Order Number': 'first',
        'Transfer order item': 'first'
    })
    
    # Drop the temporary aggregation key
    summary = summary.drop(columns=['AggKey'], errors='ignore')
    
    print(f"✓ Summary created: {len(summary)} rows (from {len(df)} original rows)")
    
    # Save summary
    summary_path = csv_file.parent / f"{csv_file.stem}_summary{csv_file.suffix}"
    summary.to_csv(summary_path, index=False, encoding="utf-8-sig")
    print(f"✓ Summary saved: {summary_path}")
    
    return True

def postprocess_csv(csv_path: str, runlog_path: str, summarize: bool = False):
    """
    Complete post-processing of CSV file
    
    Args:
        csv_path: Path to CSV file
        runlog_path: Path to run log CSV
        summarize: Whether to create summarized version
    """
    print("="*80)
    print("POST-PROCESSING: OCR_for_Picking_New.csv")
    print("="*80)
    
    print("\n[STEP 1] Updating Operation column from run log...")
    if not update_csv_from_runlog(csv_path, runlog_path):
        print("✗ Failed to update Operation column")
        return False
    
    if summarize:
        print("\n[STEP 2] Creating summary with TO RECREATE rule...")
        if not summarize_and_cleanup(csv_path):
            print("✗ Failed to create summary")
            return False
    
    print("\n" + "="*80)
    print("POST-PROCESSING COMPLETED SUCCESSFULLY")
    print("="*80)
    
    return True

if __name__ == "__main__":
    csv_path = Path(r"D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New.csv")
    runlog_path = Path(r"D:\File\AI\TAWA\logs\ecq_run_log.csv")
    postprocess_csv(str(csv_path), str(runlog_path), summarize=True)

