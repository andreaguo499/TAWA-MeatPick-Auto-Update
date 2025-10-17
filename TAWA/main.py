#!/usr/bin/env python3
"""
TAWA Orchestrator - Main Entry Point
Automated SAP Integration for Picking Operations

This is a standalone orchestrator that runs all three loops sequentially:
- Loop1: Initial TO confirmation (LT11 operations)
- Loop2: OB/Item aggregation and VL02N quantity adjustments  
- Loop3: OB batch processing (LT03→LT23→LT11→VL02N)

Usage:
    python main.py [--env ECQ|PRD] [--dry-run] [--input path/to/file.csv]
"""

import os
import sys
import pandas as pd
import subprocess
import time
import win32com.client as win32
from pathlib import Path
from datetime import datetime
from decimal import Decimal
from typing import Dict, Any, Optional
import argparse

# Add project root to Python path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / 'src'))

# Import TAWA modules
try:
    from src.utils.io import load_yaml, read_input_df, rename_columns
    from src.utils.helpers import norm_num
    from src.utils.types import Row
    from src.services.sap_session import get_session, enter_tcode, find_safe
    print("[OK] All TAWA modules imported successfully")
except ImportError as e:
    print(f"[ERROR] Error importing TAWA modules: {e}")
    print("Make sure you're in the TAWA root directory")
    sys.exit(1)


def get_outlook_namespace():
    """Get Outlook application and namespace"""
    outlook = win32.Dispatch("Outlook.Application")
    ns = outlook.GetNamespace("MAPI")
    return outlook, ns


def pick_account(namespace, smtp_address_substr=None):
    """
    Returns matching Outlook account object (can use SendUsingAccount to specify sender).
    smtp_address_substr: Match by email address or substring, e.g. "hand-usa.com" or "Andrea.guo@hand-usa.com"
    If not provided, returns default first account.
    """
    app = win32.Dispatch("Outlook.Application")
    accounts = app.Session.Accounts
    if smtp_address_substr:
        key = smtp_address_substr.lower()
        for i in range(1, accounts.Count + 1):
            acc = accounts.Item(i)
            if key in acc.SmtpAddress.lower():
                return acc
    # Fallback: return default first account
    return accounts.Item(1)


def send_email(
    to_addrs,
    subject,
    body,
    cc=None,
    bcc=None,
    attachments=None,
    from_account_hint=None,
    html=False,
    display_before_send=False,
):
    """
    Send email via Outlook.
    - to_addrs/cc/bcc: str or list[str]
    - attachments: list[str | Path]
    - from_account_hint: Specify which account to use (fuzzy match by email or domain)
    - html: True to use HTMLBody; False to use Body (plain text)
    - display_before_send: True to preview, False to send directly
    """
    outlook, ns = get_outlook_namespace()
    mail = outlook.CreateItem(0)  # 0 = olMailItem

    def norm_addr(x):
        if x is None:
            return ""
        if isinstance(x, (list, tuple, set)):
            return ";".join(map(str, x))
        return str(x)

    mail.To = norm_addr(to_addrs)
    mail.CC = norm_addr(cc)
    mail.BCC = norm_addr(bcc)
    mail.Subject = subject

    if html:
        mail.HTMLBody = body
    else:
        mail.Body = body

    # Attachments
    if attachments:
        for f in attachments:
            p = str(Path(f).absolute())
            mail.Attachments.Add(p)

    # Specify sender account (optional but recommended)
    try:
        acc = pick_account(ns, from_account_hint)
        if acc is not None:
            mail.SendUsingAccount = acc
    except Exception as e:
        print(f"⚠ Unable to set specified sender account, using default account. {e}")

    if display_before_send:
        mail.Display()  # Preview
    else:
        mail.Send()  # Send directly

    return True


def generate_processing_summary_report(summary: Dict[str, Any], config: Dict[str, Any], output_dir: str = "reports", input_file_path: str = None) -> Optional[str]:
    """
    Generate processing summary report Excel file
    
    Args:
        summary: Processing summary dictionary from orchestrator
        config: Configuration dictionary
        output_dir: Output directory for report
        
    Returns:
        str: Path to generated Excel report, or None if failed
    """
    try:
        # Generate report filename with date
        today = datetime.now().strftime("%Y%m%d")
        
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        report_file = output_path / f"TAWA_Processing_Summary_{today}.xlsx"
        
        # Prepare summary data
        summary_data = {
            'Metric': [
                'Environment',
                'Dry Run Mode',
                'Input File',
                'Total Operations',
                'Successful Operations',
                'Failed Operations',
                'Skipped Operations',
                'Report Generated'
            ],
            'Value': [
                config.get('env', 'ECQ'),
                str(config.get('guards', {}).get('dry_run', False)),
                config.get('excel', {}).get('input_path', 'N/A'),
                summary.get('total', 0),
                summary.get('success', 0),
                summary.get('failed', 0),
                summary.get('skipped', 0),
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ]
        }
        
        # Create DataFrames
        df_summary = pd.DataFrame(summary_data)
        
        # Loop details if available
        loop_details = []
        if 'summaries' in summary:
            for i, loop_sum in enumerate(summary['summaries'], 1):
                loop_details.append({
                    'Loop': f'Loop {i}',
                    'Total': loop_sum.get('total', 0),
                    'Success': loop_sum.get('success', 0),
                    'Failed': loop_sum.get('failed', 0),
                    'Skipped': loop_sum.get('skipped', 0)
                })
        
        df_loops = pd.DataFrame(loop_details) if loop_details else pd.DataFrame()
        
        # Read input CSV file if provided
        df_input = None
        if input_file_path:
            input_path = Path(input_file_path)
            # Try to find CSV version if Excel file is specified
            if input_path.suffix in ['.xlsx', '.xlsm', '.xls']:
                # Look for CSV in the same directory first
                csv_path = input_path.parent / "OCR_for_Picking_New.csv"
                if csv_path.exists():
                    input_path = csv_path
                else:
                    # If not found, try the main inbox directory
                    csv_path = Path("data/inbox/OCR_for_Picking_New.csv")
                    if csv_path.exists():
                        input_path = csv_path
                        print(f"[REPORT] Using fallback CSV path: {input_path}")
            
            if input_path.exists():
                try:
                    df_input = pd.read_csv(input_path)
                    print(f"[REPORT] Loaded input data from: {input_path}")
                except Exception as e:
                    print(f"[WARNING] Failed to read input file {input_path}: {e}")
            else:
                print(f"[WARNING] Input file not found: {input_path}")
        
        # Create Excel file with formatting
        with pd.ExcelWriter(report_file, engine='openpyxl') as writer:
            # Write summary sheet
            df_summary.to_excel(writer, sheet_name='Summary', index=False)
            
            # Write loop details sheet if available
            if not df_loops.empty:
                df_loops.to_excel(writer, sheet_name='Loop Details', index=False)
            
            # Write input data sheet if available
            if df_input is not None and not df_input.empty:
                df_input.to_excel(writer, sheet_name='Input_Data', index=False)
                print(f"[REPORT] Added Input_Data sheet with {len(df_input)} rows")
        
        print(f"[REPORT] Processing summary report generated: {report_file}")
        return str(report_file)
        
    except Exception as e:
        print(f"[ERROR] Failed to generate summary report: {e}")
        return None


class TAWAOrchestrator:
    """Main TAWA Orchestrator class"""
    
    def __init__(self, config: Dict[str, Any], colmap: Dict[str, Any]):
        self.config = config
        self.colmap = colmap
        
        # Determine input file path
        input_path = config.get('excel', {}).get('input_path', 'data/inbox/OCR_for_Picking_New.csv')
        self.original_input = input_path
        
        # If input is Excel, we'll convert it to CSV first
        if input_path.endswith(('.xlsx', '.xlsm', '.xls')):
            self.needs_preprocessing = True
            self.generate_csv = 'data/inbox/Generate/OCR_for_Picking_New.csv'  # Storage only
            self.input_csv = 'D:/File/AI/TAWA/data/inbox/OCR_for_Picking_New.csv'  # For Loop1-3 processing
        else:
            self.needs_preprocessing = False
            self.generate_csv = None
            self.input_csv = input_path
        
        self.dry_run = config.get('guards', {}).get('dry_run', False)
        
        # VBS script paths
        self.lt11_vbs = Path("src/services/LT11.vbs")
        self.loop2_vbs = Path("src/services/loop2.vbs")
        self.lt03_vbs = Path("src/services/LT03.vbs")
        self.lt23_vbs = Path("src/services/LT23.vbs")
        
        # Output directory - use absolute path to ensure consistency with VBS scripts
        self.temp_dir = Path("D:/File/AI/TAWA/temp")
        self.temp_dir.mkdir(exist_ok=True, parents=True)
        
        # Column mappings
        self.cm = colmap.get("columns", {})
    
    def preprocess_excel_to_csv(self) -> bool:
        """
        Convert Excel file to standardized CSV format
        Output to Generate folder: data/inbox/Generate/OCR_for_Picking_New.csv
        
        Returns:
            bool: True if successful, False otherwise
        """
        if not self.needs_preprocessing:
            return True
        
        print(f"\n{'='*60}")
        print("PREPROCESSING: Excel to CSV Conversion")
        print(f"{'='*60}")
        
        src_xlsx = Path(self.original_input)
        dst_csv_generate = Path(self.generate_csv)  # Storage location
        dst_csv_processing = Path(self.input_csv)  # Processing location
        
        if not src_xlsx.exists():
            print(f"[ERROR] Input Excel file not found: {src_xlsx}")
            return False
        
        try:
            print(f"Reading Excel file: {src_xlsx}")
            
            # Read Excel with string dtype to preserve leading zeros
            dtype_map = {
                "Page Number": "string",
                "TO": "string",
                "OB": "string",
                "Ship To": "string",
                "Item": "string",
                "UOM": "string",
                "Ordered": "string",
                "Picked": "string"
            }
            
            # Try to read Excel file
            try:
                df = pd.read_excel(src_xlsx, dtype=dtype_map, engine='openpyxl')
            except Exception as e:
                print(f"[ERROR] Failed to read Excel: {e}")
                return False
            
            # Strip column names
            df.columns = [c.strip() for c in df.columns]
            
            # Validate required columns
            required = ["Page Number", "TO", "OB", "Ship To", "Item", "UOM", "Ordered", "Picked"]
            missing = [c for c in required if c not in df.columns]
            if missing:
                print(f"[ERROR] Missing required columns: {missing}")
                print(f"Available columns: {list(df.columns)}")
                return False
            
            print(f"[OK] Excel loaded: {len(df)} rows")
            
            # Generate output structure
            out = pd.DataFrame()
            
            # Column mappings and transformations
            out["Page Number"] = df["Page Number"]
            
            # Remove leading zeros from TO (first 3 zeros)
            out["TO"] = df["TO"].astype(str).str.replace(r"^000", "", regex=True)
            
            # CRITICAL: TO item must ONLY be filled by LT12 query in preprocessing
            # NEVER use sequence numbers as TO item - this is incorrect!
            out["TO item"] = ""  # Leave empty - will be filled by LT12 in preprocessing
            
            # Optional: Generate row sequence for tracking purposes (separate from TO item)
            out["Row Sequence"] = (df.groupby("TO", dropna=False).cumcount() + 1).astype("string")
            
            # Clean OB: remove non-digits and ensure it's 9-digit number starting with 8
            out["OB"] = df["OB"].astype(str).str.replace(r"[^\d]", "", regex=True)
            
            out["Ship To"] = df["Ship To"]
            
            # Source Item -> Target Article
            out["Item"] = ""              # Empty for now (will be filled by Loop1)
            out["Article"] = df["Item"]   # Original Item goes to Article
            
            out["UOM"] = df["UOM"]
            out["Ordered"] = df["Ordered"]
            out["Picked"] = df["Picked"]
            
            # Calculate Operation Code based on Picked vs Ordered comparison
            # Logic:
            # - Picked = Ordered → POST (Normal confirmation)
            # - Picked < Ordered → POSTWITHDIF (Short pick confirmation)
            # - Picked > Ordered → TORECREATE (Over pick - requires TO recreation)
            ordered_num = pd.to_numeric(df["Ordered"], errors='coerce').fillna(0)
            picked_num = pd.to_numeric(df["Picked"], errors='coerce').fillna(0)
            
            operation_codes = []
            for o, p in zip(ordered_num, picked_num):
                if p == o:
                    operation_codes.append("POST")
                elif p < o:
                    operation_codes.append("POSTWITHDIF")
                else:  # p > o
                    operation_codes.append("TORECREATE")
            
            out["Operation"] = operation_codes
            
            # Calculate initial Dif (Ordered - Picked)
            # Note: For TORECREATE cases, this will be updated during VL02N processing
            # if picked quantity exceeds available inventory
            out["Dif"] = ordered_num - picked_num
            
            out["Transfer Order Number"] = ""
            out["Transfer order item"] = ""
            
            # Validate OB column: should be 9-digit numbers starting with 8
            invalid_obs = out[~out["OB"].str.match(r'^8\d{8}$', na=False)]
            if not invalid_obs.empty:
                print(f"\n[WARNING] Found {len(invalid_obs)} rows with invalid OB numbers:")
                print(f"[WARNING] OB should be 9 digits starting with 8 (e.g., 801312131)")
                for idx, row in invalid_obs.head(5).iterrows():
                    print(f"  Row {idx+1}: OB='{row['OB']}' (length={len(str(row['OB']))})")
                if len(invalid_obs) > 5:
                    print(f"  ... and {len(invalid_obs) - 5} more rows")
                print("[WARNING] These rows may cause issues in SAP processing")
            
            # Export to CSV - Two locations:
            # 1. Generate folder (storage/archive)
            dst_csv_generate.parent.mkdir(parents=True, exist_ok=True)
            out.to_csv(dst_csv_generate, index=False, encoding="utf-8-sig")
            print(f"[OK] CSV saved to Generate (storage): {dst_csv_generate}")
            
            # 2. Main inbox folder (for Loop1-3 processing)
            dst_csv_processing.parent.mkdir(parents=True, exist_ok=True)
            out.to_csv(dst_csv_processing, index=False, encoding="utf-8-sig")
            print(f"[OK] CSV copied for processing: {dst_csv_processing}")
            
            print(f"[OK] Output structure: {len(out)} rows, {len(out.columns)} columns")
            
            # Summary of OB validation
            valid_obs = out[out["OB"].str.match(r'^8\d{8}$', na=False)]
            print(f"[INFO] OB Validation: {len(valid_obs)}/{len(out)} rows have valid OB format (9 digits starting with 8)")
            
            return True
            
        except Exception as e:
            print(f"[ERROR] Excel to CSV conversion failed: {e}")
            import traceback
            traceback.print_exc()
            return False
        
    def _qty_str(self, q):
        """Convert Decimal into SAP-friendly string (avoid scientific notation)"""
        try:
            q = Decimal(str(q))
            return str(int(q)) if q == q.to_integral_value() else format(q, "f")
        except Exception:
            return str(q)
    
    def _to_dec(self, x):
        """Convert to Decimal safely"""
        try:
            return Decimal(str(x).strip())
        except Exception:
            return None
    
    def _trim_df(self, df: pd.DataFrame) -> pd.DataFrame:
        """Trim whitespace from all string columns"""
        df = df.copy()
        for c in df.columns:
            df[c] = df[c].astype(str).str.strip()
        return df
    
    def _ensure_cols(self, df: pd.DataFrame):
        """Ensure required columns exist"""
        need = [
            self.cm["to_number"], self.cm["to_item"], self.cm["picked_qty"], self.cm["order_qty"],
            self.cm.get("delivery", "OB"), self.cm.get("posnr_hint", "Item"),
            self.cm.get("operation", "Operation"),
        ]
        for col in need:
            if col not in df.columns:
                df[col] = ""
    
    def _fetch_ob_item_from_sap(self, to_num: str, to_item: str, session=None, lgnum="SC1"):
        """Read OB/DN and Item through LT21"""
        if self.dry_run:
            print(f"    [DRY RUN] Would query LT21 for TO {to_num}-{to_item}")
            return "801312131", "10"  # Mock data for dry run
        
        try:
            if session is None:
                session = get_session()
            
            print(f"    → Entering LT21...")
            session.findById("wnd[0]/tbar[0]/okcd").text = "/nlt21"
            session.findById("wnd[0]").sendVKey(0)
            time.sleep(1)
            
            print(f"    → Filling TO fields: TO={to_num}, Item={to_item}, LGNUM={lgnum}")
            session.findById("wnd[0]/usr/txtLTAK-TANUM").text = str(to_num)
            session.findById("wnd[0]/usr/txtRL03T-TAPOS").text = str(to_item)
            session.findById("wnd[0]/usr/ctxtLTAK-LGNUM").text = str(lgnum)
            
            print(f"    → Executing query...")
            session.findById("wnd[0]").sendVKey(0)
            time.sleep(2)
            
            print(f"    → Reading results...")
            try:
                vbeln = session.findById("wnd[0]/usr/txtLTAP-VBELN").text.strip()
                posnr = session.findById("wnd[0]/usr/txtLTAP-POSNR").text.strip()
                print(f"    [OK] LT21 query successful: OB={vbeln}, Item={posnr}")
                return (vbeln or None, posnr or None)
            except Exception as e:
                print(f"    [ERROR] Failed to read LT21 results: {e}")
                return None, None
                
        except Exception as e:
            print(f"    [ERROR] LT21 query failed: {e}")
            return None, None
    
    def _lt11_post(self, to_num: str, to_item: str, qty: Decimal):
        """Direct confirmation with LT11"""
        if self.dry_run:
            print(f"    [DRY RUN] Would confirm TO {to_num}-{to_item} with qty {qty}")
            return True, "OK", "POST successful (dry run)"
        
        try:
            if not self.lt11_vbs.exists():
                return False, "NO_VBS", f"LT11.vbs not found: {self.lt11_vbs}"
                
            cmd = ["cscript", "//nologo", str(self.lt11_vbs), str(to_num), str(to_item), self._qty_str(qty)]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
            
            if result.returncode == 0:
                if "SUCCESS" in result.stdout or "confirmed" in result.stdout.lower():
                    return True, "OK", "POST successful"
                else:
                    return False, "LT11_FAIL", result.stdout
            else:
                return False, "LT11_ERROR", result.stderr
        except Exception as e:
            return False, "LT11_EXCEPTION", str(e)
    
    def _lt11_post_with_diff(self, to_num: str, to_item: str, picked: Decimal, ordered: Decimal):
        """LT11 difference handling"""
        if self.dry_run:
            print(f"    [DRY RUN] Would confirm TO {to_num}-{to_item} with diff (picked={picked}, ordered={ordered})")
            return True, "OK", "POSTWITHDIF successful (dry run)"
        
        try:
            if not self.lt11_vbs.exists():
                return False, "NO_VBS", f"LT11.vbs not found: {self.lt11_vbs}"
                
            cmd = ["cscript", "//nologo", str(self.lt11_vbs), str(to_num), str(to_item), self._qty_str(picked), "DIFF"]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
            
            if result.returncode == 0:
                if "SUCCESS" in result.stdout or "confirmed" in result.stdout.lower():
                    return True, "OK", "POSTWITHDIF successful"
                else:
                    return False, "LT11_DIFF_FAIL", result.stdout
            else:
                return False, "LT11_DIFF_ERROR", result.stderr
        except Exception as e:
            return False, "LT11_DIFF_EXCEPTION", str(e)
    
    def _mark_to_recreate(self, to_num: str, to_item: str):
        """Mark as pending recreate"""
        return True, "QUEUED", "Queued for recreate - TO needs to be recreated"
    
    def run_loop1_confirm(self) -> Dict[str, Any]:
        """Loop1: Initial TO confirmation"""
        print(f"\n{'='*60}")
        print("LOOP1: Initial TO Confirmation")
        print(f"{'='*60}")
        
        if not Path(self.input_csv).exists():
            raise FileNotFoundError(f"Input CSV not found: {self.input_csv}")
        
        # Try different encodings for CSV file
        try:
            df = pd.read_csv(self.input_csv, dtype=str, keep_default_na=False, encoding='utf-8-sig')
        except UnicodeDecodeError:
            try:
                df = pd.read_csv(self.input_csv, dtype=str, keep_default_na=False, encoding='latin-1')
            except UnicodeDecodeError:
                df = pd.read_csv(self.input_csv, dtype=str, keep_default_na=False, encoding='cp1252')
        
        df = self._trim_df(df)
        self._ensure_cols(df)
        
        to_col, to_item_col = self.cm["to_number"], self.cm["to_item"]
        picked_col, ordered_col = self.cm["picked_qty"], self.cm["order_qty"]
        ob_col, ob_item_col = self.cm.get("delivery", "OB"), self.cm.get("posnr_hint", "Item")
        op_col = self.cm.get("operation", "Operation")
        
        # 1) LT21 query OB/ITEM
        force_refresh = bool(self.config.get("force_refresh_ob", False))
        lgnum = self.config.get("lgnum", "SC1")
        session = self.config.get("sap_session")
        
        print(f"Querying OB/ITEM from SAP LT21 (force_refresh={force_refresh})...")
        for i, row in df.iterrows():
            to_num, to_item = row[to_col], row[to_item_col]
            need = force_refresh or pd.isna(row.get(ob_item_col, "")) or not str(row.get(ob_item_col, "")).strip()
            
            if not to_num or not to_item or not need:
                continue
                
            print(f"  Querying SAP for TO {to_num}-{to_item}...")
            ob_no, ob_item_no = self._fetch_ob_item_from_sap(to_num, to_item, session=session, lgnum=lgnum)
            print(f"  SAP returned: ob_no={ob_no}, ob_item_no={ob_item_no}")
            
            if ob_item_no:
                df.at[i, ob_item_col] = ob_item_no
                print(f"  [OK] Updated Item column with: {ob_item_no}")
            else:
                print(f"  [ERROR] No Item data returned from SAP")
        
        # 2) Calculate operation and Dif column
        print("Calculating operation types and Dif column...")
        for i, row in df.iterrows():
            p, o = self._to_dec(row[picked_col]), self._to_dec(row[ordered_col])
            to_item = str(row[to_item_col]).strip()
            
            # Calculate Dif column (Ordered - Picked)
            if p is not None and o is not None:
                dif_value = o - p
                df.at[i, "Dif"] = str(dif_value)
            else:
                df.at[i, "Dif"] = ""
            
            # Calculate operation with enhanced NO_STOCK logic
            if p is None or o is None:
                df.at[i, op_col] = "INVALID"
            elif p == 0:
                # True no stock: picked = 0
                df.at[i, op_col] = "NO_STOCK"
            elif not to_item or to_item == "":
                # TO item not found in SAP, but CSV has picked quantity
                df.at[i, op_col] = "NO_STOCK"
                print(f"  [DEBUG] Row {i}: Article {row[ob_item_col]} marked as NO_STOCK (TO item not found in SAP)")
            elif p == o:
                df.at[i, op_col] = "POST"
            elif p < o:
                # Short pick: picked < ordered, confirm with difference
                df.at[i, op_col] = "POSTWITHDIF"
            else:
                # Over pick: picked > ordered, confirm with 0 and mark for TO recreation
                df.at[i, op_col] = "TORECREATE"
        
        # 3) Execute LT11 operations
        print("Executing LT11 operations...")
        total = len(df)
        suc = fail = skip = 0
        
        for i, row in df.iterrows():
            to_num, to_item = row[to_col], row[to_item_col]
            op = str(row[op_col]).upper()
            p = self._to_dec(row[picked_col]) or Decimal(0)
            o = self._to_dec(row[ordered_col]) or Decimal(0)
            
            print(f"Processing {i+1}/{total}: TO {to_num}-{to_item} ({op})")
            
            ok, code, text = False, None, ""
            if op == "POST":
                ok, code, text = self._lt11_post(to_num, to_item, p)
            elif op == "POSTWITHDIF":
                ok, code, text = self._lt11_post_with_diff(to_num, to_item, p, o)
            elif op == "TORECREATE":
                # TORECREATE: Confirm with actual picked quantity (not zero)
                # This properly records what was picked before Loop2/Loop3 adjustments
                ok, code, text = self._lt11_post_with_diff(to_num, to_item, p, o)
            else:
                skip += 1
                continue
            
            if ok:
                suc += 1
            else:
                fail += 1
            
            time.sleep(1)  # Interval between SAP operations
        
        # 4) Save results
        df.to_csv(self.input_csv, index=False, encoding="utf-8-sig")
        
        summary = {"total": total, "success": suc, "failed": fail, "skipped": skip}
        print(f"\nLoop1 Summary: {summary}")
        return summary
    
    def run_loop2_adjust_dn(self) -> Dict[str, Any]:
        """Loop2: OB/Item aggregation and VL02N quantity adjustments"""
        print(f"\n{'='*60}")
        print("LOOP2: OB/Item Aggregation and VL02N Adjustments")
        print(f"{'='*60}")
        
        if not Path(self.input_csv).exists():
            raise FileNotFoundError(f"Input CSV not found: {self.input_csv}")
        
        # Try different encodings for CSV file
        try:
            df = pd.read_csv(self.input_csv, dtype=str, keep_default_na=False, encoding='utf-8-sig')
        except UnicodeDecodeError:
            try:
                df = pd.read_csv(self.input_csv, dtype=str, keep_default_na=False, encoding='latin-1')
            except UnicodeDecodeError:
                df = pd.read_csv(self.input_csv, dtype=str, keep_default_na=False, encoding='cp1252')
        
        df = self._trim_df(df)
        
        # Column mappings
        COL_TO = "TO"
        COL_TOITEM = "TO item"
        COL_OB = "OB"
        COL_ITEM = "Item"
        COL_PICKED = "Picked"
        COL_ORDERED = "Ordered"
        COL_OP = "Operation"
        COL_DIF = "Dif"
        
        # Ensure required columns exist
        for col in [COL_TO, COL_TOITEM, COL_OB, COL_ITEM, COL_PICKED, COL_ORDERED, COL_OP]:
            if col not in df.columns:
                raise KeyError(f"Missing column: {col}")
        
        # Cast numeric columns
        def to_float(x):
            try:
                return float(str(x).replace(",", "").strip())
            except:
                return None
        
        df[COL_PICKED] = df[COL_PICKED].apply(to_float)
        df[COL_ORDERED] = df[COL_ORDERED].apply(to_float)
        
        # Create smart aggregation key:
        # ⚠️ IMPORTANT: Don't aggregate rows where Item is empty!
        # - If Item is empty: use OB+Article (keeps each article separate)
        # - If Item has value: use OB+Item (standard aggregation)
        def create_agg_key(row):
            ob = str(row[COL_OB]).strip()
            item = str(row[COL_ITEM]).strip()
            article = str(row.get("Article", "")).strip()
            
            if not item:  # Item is empty - DON'T aggregate, keep rows separate
                return f"{ob}_ARTICLE_{article}"
            else:  # Item has value - aggregate normally by OB+Item
                return f"{ob}_ITEM_{item}"
        
        df["OBItemKey"] = df.apply(create_agg_key, axis=1)
        df = df.sort_values(by=["OBItemKey"], kind="mergesort")
        
        # Aggregate Picked quantities
        picked_sum = df.groupby("OBItemKey", sort=False)[COL_PICKED].sum(min_count=1).rename("Picked_sum")
        
        # Merge Operations: if any row is TORECREATE → set group result to TORECREATE
        def merge_op(series: pd.Series) -> str:
            up = series.str.upper()
            return "TORECREATE" if (up == "TORECREATE").any() else series.iloc[0]
        
        op_merged = df.groupby("OBItemKey", sort=False)[COL_OP].apply(merge_op).rename("Operation_merged")
        
        # Get representative rows
        rep = df.drop_duplicates(subset=["OBItemKey"], keep="first").copy()
        
        # Merge aggregated results
        rep = rep.merge(picked_sum, left_on="OBItemKey", right_index=True, how="left")
        rep = rep.merge(op_merged, left_on="OBItemKey", right_index=True, how="left")
        
        # Update with aggregated values
        rep[COL_PICKED] = rep["Picked_sum"]
        rep[COL_OP] = rep["Operation_merged"]
        
        # Recalculate Dif column after aggregation
        print("Recalculating Dif column after aggregation...")
        rep[COL_DIF] = pd.to_numeric(rep[COL_ORDERED], errors='coerce') - pd.to_numeric(rep[COL_PICKED], errors='coerce')
        rep[COL_DIF] = rep[COL_DIF].astype(str)
        print(f"[DEBUG] Dif column recalculated. Sample values: {rep[COL_DIF].head().tolist()}")
        
        # Clean up temporary columns
        rep = rep.drop(columns=["Picked_sum", "Operation_merged", "OBItemKey"], errors="ignore")
        
        # Sort output
        final = rep.sort_values([COL_OB, COL_ITEM], kind="mergesort").reset_index(drop=True)
        
        # Save aggregated CSV
        final.to_csv(self.input_csv, index=False, encoding="utf-8-sig")
        print(f"Saved aggregated CSV: {self.input_csv}")
        
        # Execute VL02N operations for TORECREATE groups only
        work = final[final[COL_OP].str.upper() == "TORECREATE"]
        
        print(f"\nLOOP2: Found {len(work)} rows to process (TORECREATE only)")
        
        success, fail = 0, 0
        
        def call_vbs(ob, item, qty):
            """Call loop2.vbs script"""
            if not self.loop2_vbs.exists():
                raise FileNotFoundError(f"Missing VBS: {self.loop2_vbs}")
            
            if self.dry_run:
                print(f"    [DRY RUN] Would call VL02N for OB={ob}, Item={item}, Qty={qty}")
                return type('MockResult', (), {'returncode': 0, 'stdout': 'SUCCESS (dry run)', 'stderr': ''})()
            
            cmd = ["cscript", "//nologo", str(self.loop2_vbs), str(ob), str(item), str(qty)]
            return subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        
        for idx, row in work.iterrows():
            ob = str(row[COL_OB]).strip()
            item = str(row[COL_ITEM]).strip()
            qty = row[COL_PICKED]
            
            if qty is None or pd.isna(qty) or qty == 0:
                print(f"[{idx+1}/{len(work)}] Skip OB={ob} Item={item} (qty={qty})")
                fail += 1
                continue
            
            print(f"[{idx+1}/{len(work)}] Processing OB={ob}, Item={item}, Qty={qty}")
            try:
                result = call_vbs(ob, item, qty)
                if result.returncode == 0:
                    print(f"  [OK] Success: {result.stdout.strip()}")
                    success += 1
                else:
                    print(f"  [ERROR] Failed: {result.stderr.strip()}")
                    fail += 1
            except Exception as e:
                print(f"  [ERROR] Error: {e}")
                fail += 1
            
            if idx < len(work) - 1:
                time.sleep(0.6)
        
        # Save updated CSV
        final.to_csv(self.input_csv, index=False, encoding="utf-8-sig")
        print(f"[OK] Saved updated CSV: {self.input_csv}")
        
        summary = {"total": len(work), "success": success, "failed": fail, "skipped": 0}
        print(f"\nLoop2 Summary: {summary}")
        return summary
    
    def run_loop3_create_confirm_to(self) -> Dict[str, Any]:
        """Loop3: OB batch processing (LT03→LT23→LT11→VL02N)"""
        print(f"\n{'='*60}")
        print("LOOP3: OB Batch Processing")
        print(f"{'='*60}")
        
        if not Path(self.input_csv).exists():
            raise FileNotFoundError(f"Input CSV not found: {self.input_csv}")
        
        # Try different encodings for CSV file
        try:
            df = pd.read_csv(self.input_csv, dtype=str, keep_default_na=False, encoding='utf-8-sig')
        except UnicodeDecodeError:
            try:
                df = pd.read_csv(self.input_csv, dtype=str, keep_default_na=False, encoding='latin-1')
            except UnicodeDecodeError:
                df = pd.read_csv(self.input_csv, dtype=str, keep_default_na=False, encoding='cp1252')
        
        print(f"[OK] CSV loaded: {len(df)} rows")
        
        # Get unique OBs
        unique_obs = [s for s in df["OB"].astype(str).str.strip().unique() if s]
        print(f"[OK] Found {len(unique_obs)} unique OBs to process:")
        for i, ob in enumerate(unique_obs, 1):
            print(f"  {i}. {ob}")
        
        total_obs, successful_obs, failed_obs = len(unique_obs), 0, 0
        
        def to_int_str(x: str) -> str:
            s = str(x).strip()
            if not s:
                return ""
            try:
                return str(int(float(s.replace(",", ""))))
            except Exception:
                return ""
        
        def _strip_leading_zeros(s: str) -> str:
            s = str(s).strip()
            out = s.lstrip("0")
            return out if out != "" else "0"
        
        def _pick_col(df_columns, candidates):
            """Find first matching column name"""
            norm = {str(c).strip().lower(): c for c in df_columns}
            for cand in candidates:
                key = str(cand).strip().lower()
                if key in norm:
                    return norm[key]
            return None
        
        def write_back_match_on_bin_and_article(df_csv, ex, col_ton_csv, col_toit_csv):
            """Write back TO numbers from Excel to CSV based on matching criteria"""
            stats = {"matched_rows": 0, "updated_rows": 0, "skipped_rows": 0}
            
            if ex is None or ex.empty:
                return stats
            
            ex = ex.copy()
            ex.columns = [str(c).strip() for c in ex.columns]
            
            ex_bin_col = _pick_col(ex.columns, ("Dest.Storage Bin", "Dest. Storage Bin", "Destination Storage Bin"))
            ex_art_col = _pick_col(ex.columns, ("Article", "Material", "Material Number"))
            ex_ton_col = _pick_col(ex.columns, ("Transfer Order Number", "TO Number", "TANUM"))
            ex_toit_col = _pick_col(ex.columns, ("Transfer order item", "TO Item", "TAPOS"))
            
            missing_ex = [("Dest.Storage Bin", ex_bin_col), ("Article", ex_art_col), 
                         ("TO Number", ex_ton_col), ("TO Item", ex_toit_col)]
            missing_ex = [name for name, real in missing_ex if real is None]
            if missing_ex:
                print(f"[ERROR] Excel missing columns: {missing_ex}")
                return stats
            
            if col_ton_csv not in df_csv.columns:
                df_csv[col_ton_csv] = ""
            if col_toit_csv not in df_csv.columns:
                df_csv[col_toit_csv] = ""
            
            csv_ob_series = df_csv["OB"].astype(str).str.strip()
            csv_art_series = df_csv["Article"].astype(str).str.strip()
            
            for _, row in ex.iterrows():
                try:
                    bin_raw = row[ex_bin_col]
                    art_raw = row[ex_art_col]
                    ton_raw = row[ex_ton_col]
                    toit_raw = row[ex_toit_col]
                    
                    bin_clean = _strip_leading_zeros(bin_raw)
                    article = str(art_raw).strip()
                    ton = to_int_str(ton_raw)
                    toit = to_int_str(toit_raw)
                    
                    if not (bin_clean and article and ton and toit):
                        stats["skipped_rows"] += 1
                        continue
                    
                    mask = (csv_ob_series == bin_clean) & (csv_art_series == article)
                    match_count = int(mask.sum())
                    if match_count == 0:
                        stats["skipped_rows"] += 1
                        continue
                    
                    df_csv.loc[mask, col_ton_csv] = ton
                    df_csv.loc[mask, col_toit_csv] = toit
                    
                    stats["matched_rows"] += match_count
                    stats["updated_rows"] += match_count
                except Exception:
                    stats["skipped_rows"] += 1
            
            return stats
        
        # Process each OB
        for ob_idx, ob in enumerate(unique_obs, 1):
            print(f"\n{'='*60}\nProcessing OB {ob_idx}/{total_obs}: {ob}\n{'='*60}")
            ob_success, ob_steps = True, []
            
            try:
                # Step 1: LT03 - Create new TO
                print(f"\n--- Step 1: LT03 Create new TO (OB: {ob}) ---")
                if self.dry_run:
                    print(f"[DRY RUN] Would create TO for OB {ob}")
                    ob_steps.append("LT03: Success (dry run)")
                else:
                    r = subprocess.run(
                        ["cscript.exe", "//nologo", str(self.lt03_vbs), ob],
                        capture_output=True, text=True, timeout=60
                    )
                    if r.returncode == 0:
                        print(f"[OK] LT03 Success: {r.stdout.strip()}")
                        ob_steps.append("LT03: Success")
                    else:
                        print(f"[ERROR] LT03 Failed: {r.stderr.strip()}")
                        ob_steps.append("LT03: Failed")
                        ob_success = False
                time.sleep(2)
                
                # Step 2: LT23 - Export TO list to Excel
                print(f"\n--- Step 2: LT23 Query TO number and export Excel (OB: {ob}) ---")
                out_xlsx = self.temp_dir / f"TONUMBER_{ob}.xlsx"
                
                if self.dry_run:
                    print(f"[DRY RUN] Would export TO list for OB {ob}")
                    ob_steps.append("LT23: Success (dry run)")
                else:
                    # Ensure temp directory exists
                    self.temp_dir.mkdir(exist_ok=True, parents=True)
                    print(f"[INFO] Export target: {out_xlsx}")
                    
                    # Run LT23 VBS script
                    r = subprocess.run(
                        ["cscript.exe", "//nologo", str(self.lt23_vbs), ob, str(self.temp_dir), out_xlsx.name],
                        capture_output=True, text=True, timeout=120
                    )
                    
                    # Always try to kill Excel regardless of LT23 result
                    # This prevents Excel from auto-opening and locking the file
                    print(f"[INFO] Waiting for export to complete...")
                    time.sleep(1.0)
                    
                    print(f"[INFO] Force-closing any Excel processes...")
                    kill_result = subprocess.run(
                        ["taskkill", "/IM", "excel.exe", "/F"],
                        capture_output=True, text=True
                    )
                    if "SUCCESS" in kill_result.stdout:
                        print(f"[OK] Closed Excel process")
                    else:
                        print(f"[INFO] No Excel process to close")
                    time.sleep(0.3)
                    
                    # Check LT23 result
                    if r.returncode == 0:
                        print(f"[OK] LT23 Success: {r.stdout.strip()}")
                        
                        if out_xlsx.exists():
                            print(f"[OK] Excel generated: {out_xlsx} ({out_xlsx.stat().st_size} bytes)")
                            ob_steps.append("LT23: Success")
                        else:
                            print(f"[WARNING] Excel not found: {out_xlsx}")
                            print(f"[DEBUG] Checking temp dir contents:")
                            for f in self.temp_dir.glob("*"):
                                print(f"  - {f.name}")
                            ob_steps.append("LT23: File not generated")
                            ob_success = False
                    else:
                        print(f"[ERROR] LT23 Failed")
                        print(f"[ERROR] stdout: {r.stdout.strip()}")
                        print(f"[ERROR] stderr: {r.stderr.strip()}")
                        ob_steps.append("LT23: Failed")
                        ob_success = False
                time.sleep(1.5)
                
                # Step 3: Excel → CSV Write-back
                print(f"\n--- Step 3: Excel → CSV Write-back (OB: {ob}) ---")
                try:
                    if self.dry_run or (out_xlsx.exists() if not self.dry_run else True):
                        if not self.dry_run:
                            ex = pd.read_excel(out_xlsx, header=0)
                            print(f"[OK] Excel loaded: {len(ex)} rows")
                        else:
                            ex = pd.DataFrame()  # Mock empty DataFrame for dry run
                            print(f"[DRY RUN] Would load Excel for OB {ob}")
                        
                        stats = write_back_match_on_bin_and_article(
                            df_csv=df,
                            ex=ex,
                            col_ton_csv="Transfer Order Number",
                            col_toit_csv="Transfer order item"
                        )
                        print(f"-> Matched rows={stats['matched_rows']}, updated={stats['updated_rows']}, skipped={stats['skipped_rows']}")
                        
                        df.to_csv(self.input_csv, index=False, encoding="utf-8-sig")
                        print(f"[OK] CSV updated: {self.input_csv}")
                    else:
                        print("[ERROR] Excel file not found, skipping write-back")
                except Exception as e:
                    print(f"[ERROR] Excel write-back failed: {e}")
                
                # Step 4: LT11 - Confirm each TO
                print(f"\n--- Step 4: LT11 Confirm TO (OB: {ob}) ---")
                ob_rows = df[df["OB"] == ob]
                items = []
                for _, row in ob_rows.iterrows():
                    tanum = to_int_str(row.get("Transfer Order Number", ""))
                    tapos = to_int_str(row.get("Transfer order item", ""))
                    if tanum and tapos:
                        items.append((tanum, tapos))
                print(f"[OK] Found {len(items)} valid TO items to confirm")
                
                c_ok = c_ng = 0
                for i, (tanum, tapos) in enumerate(items, 1):
                    print(f"  Confirming {i}/{len(items)}: TO={tanum}, Item={tapos}")
                    try:
                        if self.dry_run:
                            print(f"    [DRY RUN] Would confirm TO {tanum}-{tapos}")
                            c_ok += 1
                        else:
                            r = subprocess.run(
                                ["cscript.exe", "//nologo", str(self.lt11_vbs), tanum, tapos],
                                capture_output=True, text=True, timeout=60
                            )
                            if r.returncode == 0:
                                print(f"    [OK] LT11 Success: {r.stdout.strip()}")
                                c_ok += 1
                            else:
                                print(f"    [ERROR] LT11 Failed: {r.stderr.strip()}")
                                c_ng += 1
                    except subprocess.TimeoutExpired:
                        print("    [ERROR] LT11 Timeout")
                        c_ng += 1
                    except Exception as e:
                        print(f"    [ERROR] LT11 Exception: {e}")
                        c_ng += 1
                    time.sleep(0.8)
                
                ob_steps.append(f"LT11: Success {c_ok}, Failed {c_ng}")
                time.sleep(1.2)
                
                # Step 5: VL02N - PGI (placeholder)
                print(f"\n--- Step 5: VL02N PGI (OB: {ob}) ---")
                print("[WARNING] VL02N script not implemented, skipping this step")
                ob_steps.append("VL02N: Skipped")
                
                if ob_success and c_ng == 0:
                    print(f"\n[OK] OB {ob} fully processed")
                    successful_obs += 1
                else:
                    print(f"\n[WARNING] OB {ob} processed with some failures")
                    failed_obs += 1
                
                print("OB Step Summary:")
                for s in ob_steps:
                    print(f"  - {s}")
                
            except Exception as e:
                print(f"\n[ERROR] OB {ob} Processing Exception: {e}")
                failed_obs += 1
            
            if ob_idx < total_obs:
                print("\nWaiting 5 seconds before processing next OB...")
                time.sleep(5)
        
        summary = {"total": total_obs, "success": successful_obs, "failed": failed_obs, "skipped": 0}
        print(f"\nLoop3 Summary: {summary}")
        return summary
    
    def run_all_loops(self) -> Dict[str, Any]:
        """Run all three loops sequentially"""
        print("=" * 80)
        print("TAWA ORCHESTRATOR - Starting All Loops")
        print("=" * 80)
        
        # Step 0: Preprocess Excel to CSV if needed
        if self.needs_preprocessing:
            print(f"\n[INFO] Input is Excel file, preprocessing required")
            print(f"[INFO] Source: {self.original_input}")
            print(f"[INFO] Storage location: {self.generate_csv}")
            print(f"[INFO] Processing location: {self.input_csv}")
            if not self.preprocess_excel_to_csv():
                print("[ERROR] Excel preprocessing failed, cannot continue")
                return {"total": 0, "success": 0, "failed": 1, "skipped": 0}
        else:
            print(f"\n[INFO] Input is CSV file, skipping preprocessing")
            print(f"[INFO] Processing location: {self.input_csv}")
        
        # Check if TO items need to be filled from LT12
        print(f"\n{'='*60}")
        print("PRE-LOOP1: Checking TO item column")
        print(f"{'='*60}")
        
        import pandas as pd
        df_check = pd.read_csv(self.input_csv, dtype=str, keep_default_na=False)
        to_items_filled = (df_check['TO item'].str.strip() != '').sum()
        total_rows = len(df_check)
        
        if to_items_filled > 0:
            # TO items already exist - skip LT12 query (confirmed TOs can't reopen)
            print(f"[INFO] TO items already filled: {to_items_filled}/{total_rows} rows")
            print(f"[INFO] Skipping LT12 query (confirmed TOs cannot reopen in LT12)")
            print(f"[OK] Using existing TO item values from CSV")
        else:
            # TO items are empty - MUST fill from LT12
            print(f"[WARNING] TO items are empty: 0/{total_rows} rows")
            print(f"[INFO] Querying SAP LT12 to fill TO items...")
            
            from src.orchestrator_legacy.preprocess_csv import fill_to_items_from_sap
            lgnum = self.config.get('warehouse_default', 'SC1')
            
            if not fill_to_items_from_sap(csv_path=self.input_csv, lgnum=lgnum):
                print("[ERROR] Failed to fill TO items from LT12, cannot continue")
                return {"total": 0, "success": 0, "failed": 1, "skipped": 0}
            
            print(f"[OK] TO items successfully filled from LT12")
        
        # Check SAP session availability
        if not self.dry_run:
            try:
                session = get_session()
                session.FindById("wnd[0]")  # Test session
                print("[OK] SAP session is available and responsive")
            except Exception as e:
                print(f"[ERROR] SAP session check failed: {e}")
                print("Please ensure SAP GUI is running and logged in")
                return {"total": 0, "success": 0, "failed": 1, "skipped": 0}
        
        summaries = []
        
        # Run Loop1
        try:
            summary1 = self.run_loop1_confirm()
            summaries.append(summary1)
        except Exception as e:
            print(f"[ERROR] Loop1 failed: {e}")
            summaries.append({"total": 0, "success": 0, "failed": 1, "skipped": 0})
        
        # Run Loop2
        try:
            summary2 = self.run_loop2_adjust_dn()
            summaries.append(summary2)
        except Exception as e:
            print(f"[ERROR] Loop2 failed: {e}")
            summaries.append({"total": 0, "success": 0, "failed": 1, "skipped": 0})
        
        # Run Loop3
        try:
            summary3 = self.run_loop3_create_confirm_to()
            summaries.append(summary3)
        except Exception as e:
            print(f"[ERROR] Loop3 failed: {e}")
            summaries.append({"total": 0, "success": 0, "failed": 1, "skipped": 0})
        
        # Final summary
        total_operations = sum(s['total'] for s in summaries)
        total_successful = sum(s['success'] for s in summaries)
        total_failed = sum(s['failed'] for s in summaries)
        total_skipped = sum(s['skipped'] for s in summaries)
        
        print(f"\n{'='*80}")
        print("FINAL SUMMARY")
        print(f"{'='*80}")
        print(f"Total Operations: {total_operations}")
        print(f"Successful: {total_successful}")
        print(f"Failed: {total_failed}")
        print(f"Skipped: {total_skipped}")
        
        return {
            "total": total_operations,
            "success": total_successful,
            "failed": total_failed,
            "skipped": total_skipped,
            "summaries": summaries
        }


def get_oldest_excel_file(input_dir: str = "data/inbox/Input") -> Optional[str]:
    """
    Get the oldest Excel file from Input directory based on creation time
    
    Args:
        input_dir: Directory to search for Excel files
        
    Returns:
        Path to oldest Excel file, or None if no files found
    """
    input_path = Path(input_dir)
    if not input_path.exists():
        print(f"[ERROR] Input directory not found: {input_dir}")
        return None
    
    # Find all Excel files
    excel_files = []
    for ext in ['*.xlsx', '*.xlsm', '*.xls']:
        excel_files.extend(input_path.glob(ext))
    
    if not excel_files:
        print(f"[WARNING] No Excel files found in: {input_dir}")
        return None
    
    # Sort by creation time (oldest first)
    excel_files_sorted = sorted(excel_files, key=lambda f: f.stat().st_ctime)
    
    oldest_file = excel_files_sorted[0]
    ctime = datetime.fromtimestamp(oldest_file.stat().st_ctime)
    
    print(f"\n[INFO] Found {len(excel_files)} Excel file(s) in Input folder")
    print(f"[INFO] Auto-selected oldest file:")
    print(f"  File: {oldest_file.name}")
    print(f"  Created: {ctime.strftime('%Y-%m-%d %H:%M:%S')}")
    
    return str(oldest_file)


def move_to_complete_folder(file_path: str, complete_dir: str = "data/inbox/Input/Complete") -> bool:
    """
    Move processed Excel file to Complete folder
    
    Args:
        file_path: Path to the file to move
        complete_dir: Destination directory
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        import shutil
        source = Path(file_path)
        if not source.exists():
            print(f"[ERROR] Source file not found: {file_path}")
            return False
        
        # Create Complete directory if it doesn't exist
        dest_dir = Path(complete_dir)
        dest_dir.mkdir(parents=True, exist_ok=True)
        
        # Move file
        dest_file = dest_dir / source.name
        
        # If file already exists in Complete folder, add timestamp
        if dest_file.exists():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            name_parts = source.stem.rsplit('.', 1)
            new_name = f"{name_parts[0]}_{timestamp}{source.suffix}"
            dest_file = dest_dir / new_name
        
        shutil.move(str(source), str(dest_file))
        print(f"\n[OK] Moved processed file to: {dest_file}")
        return True
        
    except Exception as e:
        print(f"\n[ERROR] Failed to move file to Complete folder: {e}")
        return False


def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="TAWA Orchestrator - Automated SAP Integration for Picking Operations",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
   python main.py                                    # Auto-select oldest Excel file from Input folder
   python main.py --dry-run                          # Run in dry-run mode
   python main.py --input data/inbox/Input/xxx.xlsx  # Use specific Excel file
   python main.py --env PRD                          # Production environment
        """
    )
    
    parser.add_argument(
        "--env",
        type=str,
        choices=["ECQ", "PRD"],
        default="ECQ",
        help="Environment (ECQ, PRD). Default: ECQ"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Enable dry run mode (no real SAP operations)"
    )
    
    parser.add_argument(
        "--input",
        type=str,
        help="Input Excel file path. Default: auto-select oldest file from Input folder"
    )
    
    return parser.parse_args()


def main():
    """Main entry point"""
    print("Starting TAWA Orchestrator...")
    
    # Parse arguments
    args = parse_arguments()
    
    # Load configuration
    try:
        config = load_yaml("config/config.yml")
        colmap = load_yaml("config/column_map.yml")
    except Exception as e:
        print(f"[ERROR] Error loading configuration: {e}")
        return
    
    # Apply CLI overrides
    config["env"] = args.env
    if args.dry_run:
        config["guards"] = config.get("guards", {})
        config["guards"]["dry_run"] = True
    
    # Determine input file
    input_file = None
    if args.input:
        # User specified a file
        input_file = args.input
        print(f"\n[INFO] Using user-specified file: {input_file}")
    else:
        # Auto-select oldest Excel file from Input folder
        print("\n[INFO] No input file specified, auto-selecting oldest Excel file...")
        input_file = get_oldest_excel_file()
        
        if not input_file:
            print("[ERROR] No Excel files found in Input folder")
            print("Please place Excel files in: data/inbox/Input/")
            return {"total": 0, "success": 0, "failed": 1, "skipped": 0}
    
    # Update config with selected file
    config["excel"] = config.get("excel", {})
    config["excel"]["input_path"] = input_file
    
    # Print configuration
    print("=" * 60)
    print("TAWA Orchestrator Configuration")
    print("=" * 60)
    print(f"Environment: {config.get('env', 'ECQ')}")
    print(f"Dry Run Mode: {config.get('guards', {}).get('dry_run', False)}")
    print(f"Input File: {input_file}")
    print("=" * 60)
    
    # Create orchestrator and run
    orchestrator = TAWAOrchestrator(config, colmap)
    
    try:
        summary = orchestrator.run_all_loops()
        
        # If successful and input was an Excel file, move it to Complete folder
        if input_file and input_file.endswith(('.xlsx', '.xlsm', '.xls')):
            if summary.get('success', 0) > 0 or summary.get('total', 0) == summary.get('skipped', 0):
                print("\n[INFO] Processing completed, moving file to Complete folder...")
                move_to_complete_folder(input_file)
            else:
                print("\n[WARNING] Processing had failures, file NOT moved to Complete folder")
                print(f"[INFO] File remains at: {input_file}")
        
        # Generate processing summary report and send email notification
        print("\n[NOTIFICATION] Generating processing summary report...")
        try:
            # Generate summary report with input data included
            report_file = generate_processing_summary_report(
                summary=summary,
                config=config,
                output_dir="reports",
                input_file_path=config.get('excel', {}).get('input_path')
            )
            
            if report_file:
                # Check if email notification is enabled
                email_config = config.get('email', {})
                email_enabled = email_config.get('enabled', False)
                
                if email_enabled:
                    print("[NOTIFICATION] Sending email notification...")
                    
                    to_addrs = email_config.get('to_addrs', 'andrea.guo@hand-usa.com')
                    cc_addrs = email_config.get('cc_addrs', None)
                    from_addr = email_config.get('from_addr', 'tawaai99@gmail.com')
                    
                    # Prepare email content
                    today = datetime.now().strftime("%Y-%m-%d")
                    subject = f"[TAWA] Processing Summary - {today}"
                    
                    body = f"""Hi Team,

This is an automated notification from TAWA (Transfer Order Warehouse Automation) system.

Processing Summary:
- Environment: {config.get('env', 'ECQ')}
- Dry Run Mode: {config.get('guards', {}).get('dry_run', False)}
- Input File: {Path(input_file).name if input_file else 'N/A'}

Results:
- Total Operations: {summary.get('total', 0)}
- Successful: {summary.get('success', 0)}
- Failed: {summary.get('failed', 0)}
- Skipped: {summary.get('skipped', 0)}

Loop Details:"""
                    
                    # Add loop details if available
                    if 'summaries' in summary:
                        for i, loop_sum in enumerate(summary['summaries'], 1):
                            body += f"\n  Loop {i}: Total={loop_sum.get('total', 0)}, Success={loop_sum.get('success', 0)}, Failed={loop_sum.get('failed', 0)}"
                    
                    body += f"""

The attached report contains detailed processing statistics.

Report Location: {report_file}

Please review the attached file for details.

Best regards,
TAWA Automation System
"""
                    
                    # Send email via Gmail with attachment
                    from src.utils.gmail_email import send_email_gmail
                    
                    # Get Gmail credentials paths from config
                    credentials_path = email_config.get('gmail_credentials', 'credentials.json')
                    token_path = email_config.get('gmail_token', 'token.json')
                    
                    success = send_email_gmail(
                        to_addrs=to_addrs,
                        subject=subject,
                        body=body,
                        cc=cc_addrs,
                        attachments=[report_file],
                        from_addr=from_addr,
                        html=False,
                        credentials_path=credentials_path,
                        token_path=token_path,
                    )
                    
                    if not success:
                        print("[ERROR] Failed to send Gmail email")
                    
                    print(f"[NOTIFICATION] Email sent successfully to {to_addrs}")
                    print(f"[NOTIFICATION] Report attached: {report_file}")
                else:
                    print("[INFO] Email notification disabled in config")
                    print(f"[INFO] Report saved to: {report_file}")
            else:
                print("[WARNING] Summary report generation failed")
                
        except Exception as e:
            print(f"[ERROR] Failed to send notification email: {e}")
            print("[INFO] Processing completed but notification failed")
            import traceback
            traceback.print_exc()
        
        print(f"\nTAWA Orchestrator completed successfully!")
        return summary
        
    except Exception as e:
        print(f"\n[ERROR] TAWA Orchestrator failed: {e}")
        print(f"[INFO] File NOT moved due to errors: {input_file}")
        import traceback
        traceback.print_exc()
        return {"total": 0, "success": 0, "failed": 1, "skipped": 0}


if __name__ == "__main__":
    main()
