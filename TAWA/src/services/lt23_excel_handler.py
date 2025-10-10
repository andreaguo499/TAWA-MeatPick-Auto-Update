"""
LT23 Excel Export Handler
Handles Excel file operations for LT23 TO number export with proper cleanup
"""

import os
import time
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
import pandas as pd
import win32com.client as win32


def safe_excel_operation(operation_func, *args, **kwargs):
    """
    Safely execute Excel operations with proper cleanup
    
    Args:
        operation_func: Function to execute
        *args: Arguments for the function
        **kwargs: Keyword arguments for the function
        
    Returns:
        Result of the operation
    """
    excel_app = None
    temp_file_path = None
    
    try:
        # Get Excel application
        try:
            excel_app = win32.GetObject("Excel.Application")
        except:
            excel_app = win32.Dispatch("Excel.Application")
        
        excel_app.Visible = False
        excel_app.DisplayAlerts = False
        
        # Execute the operation
        result = operation_func(excel_app, *args, **kwargs)
        
        return result
        
    except Exception as e:
        print(f"[EXCEL ERROR] Operation failed: {e}")
        raise e
        
    finally:
        # Cleanup: Close all workbooks and quit Excel
        if excel_app:
            try:
                # Close all workbooks
                for workbook in excel_app.Workbooks:
                    try:
                        workbook.Close(SaveChanges=False)
                    except:
                        pass
                
                # Quit Excel application
                excel_app.Quit()
                excel_app = None
                
                # Wait for Excel to fully close
                time.sleep(1)
                
            except Exception as e:
                print(f"[EXCEL WARNING] Failed to cleanup Excel: {e}")
        
        # Cleanup: Delete temporary file if it exists
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.remove(temp_file_path)
                print(f"[EXCEL CLEANUP] Deleted temporary file: {temp_file_path}")
            except Exception as e:
                print(f"[EXCEL WARNING] Failed to delete temporary file {temp_file_path}: {e}")


def export_tonumbers_to_excel(excel_app, session, ob_number: str, temp_dir: str = "C:\\Temp") -> str:
    """
    Export TO numbers from LT23 to Excel file
    
    Args:
        excel_app: Excel application object
        session: SAP session
        ob_number: Delivery order number
        temp_dir: Temporary directory for Excel file
        
    Returns:
        str: Path to the exported Excel file
    """
    temp_file_path = os.path.join(temp_dir, f"TONUMBER{ob_number}.XLSX")
    
    try:
        # Delete existing file if it exists
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
            print(f"[EXCEL CLEANUP] Deleted existing file: {temp_file_path}")
        
        # Enter LT23
        session.FindById("wnd[0]/tbar[0]/okcd").Text = "/nLT23"
        session.FindById("wnd[0]").SendVKey(0)
        
        # Fill DN information
        session.FindById("wnd[0]/usr/txtLIKP-VBELN").Text = str(ob_number)
        session.FindById("wnd[0]").SendVKey(0)
        
        # Export to Excel
        session.FindById("wnd[0]").Maximize()
        session.FindById("wnd[0]").SendVKey(16)  # Ctrl+Shift+F9 (Export)
        session.FindById("wnd[1]/tbar[0]/btn[0]").Press()
        session.FindById("wnd[1]/usr/ctxtDY_PATH").Text = temp_dir
        session.FindById("wnd[1]/usr/ctxtDY_FILENAME").Text = f"TONUMBER{ob_number}.XLSX"
        session.FindById("wnd[1]/usr/ctxtDY_PATH").SetFocus()
        session.FindById("wnd[1]/usr/ctxtDY_PATH").CaretPosition = 3
        session.FindById("wnd[1]/tbar[0]/btn[0]").Press()
        
        # Wait for file to be created
        max_wait = 10
        wait_count = 0
        while not os.path.exists(temp_file_path) and wait_count < max_wait:
            time.sleep(1)
            wait_count += 1
        
        if not os.path.exists(temp_file_path):
            raise Exception(f"Excel file was not created: {temp_file_path}")
        
        print(f"[EXCEL EXPORT] Successfully exported TO numbers to: {temp_file_path}")
        return temp_file_path
        
    except Exception as e:
        print(f"[EXCEL ERROR] Failed to export TO numbers: {e}")
        raise e


def copy_tonumbers_to_main_excel(excel_app, temp_file_path: str, main_excel_path: str, target_range: str = "M1:N1000"):
    """
    Copy TO numbers from temporary Excel to main Excel file
    
    Args:
        excel_app: Excel application object
        temp_file_path: Path to temporary Excel file
        main_excel_path: Path to main Excel file
        target_range: Target range in main Excel (default: M1:N1000)
    """
    try:
        # Open temporary file
        temp_workbook = excel_app.Workbooks.Open(temp_file_path)
        temp_worksheet = temp_workbook.Worksheets(1)
        
        # Select and copy TO numbers (columns A:B)
        temp_worksheet.Range("A:B").Select()
        temp_worksheet.Range("A:B").Copy()
        
        # Open main Excel file
        main_workbook = excel_app.Workbooks.Open(main_excel_path)
        main_worksheet = main_workbook.Worksheets("ReviewData")  # Assuming ReviewData sheet
        
        # Paste to target range
        main_worksheet.Range(target_range.split(":")[0]).Select()
        main_worksheet.Paste()
        
        # Save main workbook
        main_workbook.Save()
        
        # Close workbooks
        temp_workbook.Close(SaveChanges=False)
        main_workbook.Close(SaveChanges=True)
        
        print(f"[EXCEL COPY] Successfully copied TO numbers to {main_excel_path} range {target_range}")
        
    except Exception as e:
        print(f"[EXCEL ERROR] Failed to copy TO numbers: {e}")
        raise e


def copy_tonumbers_to_csv(temp_file_path: str, main_csv_path: str) -> bool:
    """
    Copy TO numbers from temporary Excel file to main CSV file
    
    Args:
        temp_file_path: Path to temporary Excel file (e.g., "D:\File\AI\TAWA\temp\TONUMBER0339.XLSX")
        main_csv_path: Path to main CSV file (e.g., "D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New_updated.csv")
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        print(f"[CSV COPY] Starting copy operation...")
        print(f"[CSV COPY] Source: {temp_file_path}")
        print(f"[CSV COPY] Target: {main_csv_path}")
        
        # Check if source file exists
        if not os.path.exists(temp_file_path):
            print(f"[CSV ERROR] Source file not found: {temp_file_path}")
            return False
        
        # Read TO numbers from Excel file
        # First try with header (SAP export format)
        try:
            to_df = pd.read_excel(temp_file_path, header=0)
            # Look for TO number and item columns
            if 'Transfer Order Number' in to_df.columns and 'Transfer order item' in to_df.columns:
                to_df = to_df[['Transfer Order Number', 'Transfer order item']].copy()
                to_df.columns = ['TO', 'TO_Item']
                print(f"[CSV COPY] Read {len(to_df)} TO records from Excel (SAP format with header)")
            else:
                # Fallback to no header format
                to_df = pd.read_excel(temp_file_path, header=None, names=['TO', 'TO_Item'])
                print(f"[CSV COPY] Read {len(to_df)} TO records from Excel (no header)")
        except Exception as e:
            # Final fallback
            to_df = pd.read_excel(temp_file_path, header=None, names=['TO', 'TO_Item'])
            print(f"[CSV COPY] Read {len(to_df)} TO records from Excel (fallback mode)")
        
        # Remove empty rows
        to_df = to_df.dropna(subset=['TO'])
        print(f"[CSV COPY] After removing empty rows: {len(to_df)} records")
        
        if len(to_df) == 0:
            print(f"[CSV WARNING] No valid TO records found in source file")
            return False
        
        # Read main CSV file
        if os.path.exists(main_csv_path):
            main_df = pd.read_csv(main_csv_path)
            print(f"[CSV COPY] Read existing CSV with {len(main_df)} rows")
        else:
            print(f"[CSV ERROR] Target CSV file not found: {main_csv_path}")
            return False
        
        # Ensure M and N columns exist (add if missing)
        if 'M' not in main_df.columns:
            main_df['M'] = ''
        if 'N' not in main_df.columns:
            main_df['N'] = ''
        
        # Clear existing M and N column data
        main_df['M'] = ''
        main_df['N'] = ''
        
        # Copy TO numbers to M and N columns
        for i, (idx, row) in enumerate(to_df.iterrows()):
            if i < len(main_df):
                main_df.loc[i, 'M'] = str(row['TO'])
                main_df.loc[i, 'N'] = str(row['TO_Item'])
        
        # Save updated CSV with backup mechanism
        try:
            main_df.to_csv(main_csv_path, index=False, encoding='utf-8-sig')
            print(f"[CSV COPY] Successfully copied {len(to_df)} TO records to CSV")
            print(f"[CSV COPY] TO numbers copied to M column, TO items copied to N column")
        except PermissionError:
            # If file is locked, create a backup with timestamp
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = main_csv_path.replace('.csv', f'_backup_{timestamp}.csv')
            main_df.to_csv(backup_path, index=False, encoding='utf-8-sig')
            print(f"[CSV COPY] Original file is locked, saved backup to: {backup_path}")
            print(f"[CSV COPY] Successfully copied {len(to_df)} TO records to backup CSV")
            print(f"[CSV COPY] TO numbers copied to M column, TO items copied to N column")
        
        return True
        
    except Exception as e:
        print(f"[CSV ERROR] Failed to copy TO numbers to CSV: {e}")
        import traceback
        traceback.print_exc()
        return False


def standalone_copy_tonumbers_to_csv(temp_file_path: str = r"D:\File\AI\TAWA\temp\TONUMBER0339.XLSX", 
                                   main_csv_path: str = r"D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New_updated.csv"):
    """
    Standalone function to copy TO numbers from Excel to CSV
    This function can be called independently without SAP session
    
    Args:
        temp_file_path: Path to temporary Excel file
        main_csv_path: Path to main CSV file
        
    Returns:
        bool: True if successful, False otherwise
    """
    print("=" * 60)
    print("STANDALONE TO NUMBERS COPY TO CSV")
    print("=" * 60)
    
    success = copy_tonumbers_to_csv(temp_file_path, main_csv_path)
    
    if success:
        print("✓ TO numbers successfully copied to CSV")
    else:
        print("✗ Failed to copy TO numbers to CSV")
    
    return success


def list_open_to_by_dn_with_excel_export(ob: str, variant: str = "DEFAULT", main_excel_path: str = None) -> List[Tuple[str, str]]:
    """
    List open TOs by DN with Excel export and copy to main Excel
    
    Args:
        ob: Delivery order number
        variant: Variant
        main_excel_path: Path to main Excel file for copying TO numbers
        
    Returns:
        List[Tuple[str, str]]: List of (TO number, TO item) tuples
    """
    # Check if in dry-run mode
    try:
        import yaml
        from pathlib import Path
        cfg = yaml.safe_load(Path("config/config.yml").read_text(encoding="utf-8"))
        if cfg.get("guards", {}).get("dry_run", False):
            from .sap_fake import simulate_lt23_dry_run
            return simulate_lt23_dry_run(ob, variant)
    except Exception:
        pass  # Continue with real SAP call
    
    def excel_operation(excel_app, session, ob_number, main_excel_path):
        # Export TO numbers to Excel
        temp_file_path = export_tonumbers_to_excel(excel_app, session, ob_number)
        
        # Copy to main Excel if path provided
        if main_excel_path and os.path.exists(main_excel_path):
            copy_tonumbers_to_main_excel(excel_app, temp_file_path, main_excel_path)
        
        # Read TO numbers from temporary file
        try:
            df = pd.read_excel(temp_file_path, header=None, names=['TO', 'Item'])
            to_list = [(str(row['TO']), str(row['Item'])) for _, row in df.iterrows() if pd.notna(row['TO'])]
            return to_list
        except Exception as e:
            print(f"[EXCEL ERROR] Failed to read TO numbers from Excel: {e}")
            return []
    
    try:
        from .sap_session import get_session
        session = get_session()
        
        # Execute Excel operation with proper cleanup
        to_list = safe_excel_operation(excel_operation, session, ob, main_excel_path)
        
        print(f"[LT23] Found {len(to_list)} open TOs for DN {ob}")
        return to_list
        
    except Exception as e:
        print(f"[ERROR] list_open_to_by_dn_with_excel_export error: {e}")
        return []


def cleanup_temp_excel_files(temp_dir: str = "C:\\Temp", pattern: str = "TONUMBER*.XLSX"):
    """
    Clean up temporary Excel files
    
    Args:
        temp_dir: Temporary directory
        pattern: File pattern to match
    """
    try:
        import glob
        temp_files = glob.glob(os.path.join(temp_dir, pattern))
        
        for file_path in temp_files:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
                    print(f"[EXCEL CLEANUP] Deleted temporary file: {file_path}")
            except Exception as e:
                print(f"[EXCEL WARNING] Failed to delete {file_path}: {e}")
                
    except Exception as e:
        print(f"[EXCEL WARNING] Failed to cleanup temporary files: {e}")
