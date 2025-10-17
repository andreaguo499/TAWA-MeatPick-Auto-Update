import pandas as pd
import yaml
from pathlib import Path
from typing import List, Dict, Optional, Any

def load_yaml(p: str) -> dict:
    return yaml.safe_load(Path(p).read_text(encoding="utf-8"))

def read_input_df(cfg: dict, colmap: dict) -> pd.DataFrame:
    path = Path(cfg["excel"]["input_path"])
    
    # Read CSV or Excel based on file extension
    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
    elif path.suffix.lower() in [".xlsm", ".xls", ".xlsx"]:
        if path.suffix.lower() in [".xlsm", ".xls"]:
            engine = None  # Let Excel/Windows handle it
        else:
            engine = "openpyxl"
        df = pd.read_excel(path, engine=engine)
    else:
        raise ValueError(f"Unsupported file format: {path.suffix}")
    
    # Only keep columns declared in mapping
    need = [v for v in colmap["columns"].values() if v in df.columns]
    return df[need].copy()

def rename_columns(df: pd.DataFrame, colmap: dict) -> pd.DataFrame:
    inv = {v: k for k, v in colmap["columns"].items()}
    out = df.rename(columns=inv)
    # Numeric column normalization
    for c in ["order_qty", "picked_qty"]:
        if c in out.columns:
            out[c] = pd.to_numeric(out[c], errors="coerce").fillna(0.0)
    # Force convert TO and Item ID to pure string format
    out = _coerce_ids(out)
    return out

def _coerce_ids(df):
    """
    Force convert TO and Item ID to pure string format, removing float suffixes
    
    Args:
        df: pandas DataFrame containing TO and Item columns
        
    Returns:
        df: DataFrame with coerced ID columns
    """
    # Column names after colmap mapping
    if 'to_number' in df.columns:
        df['to_number'] = df['to_number'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
    if 'to_item' in df.columns:
        df['to_item'] = df['to_item'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
    
    # If there are still original column names (Excel column names)
    if 'TO' in df.columns:
        df['TO'] = df['TO'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
    if 'TO item' in df.columns:
        df['TO item'] = df['TO item'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
    
    # Column names in Run log
    if 'to' in df.columns:
        df['to'] = df['to'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
    if 'item' in df.columns:
        df['item'] = df['item'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
    
    # OB item number (POSNR) if needed later, usually 6 digits: 000010 format
    if 'ob_number' in df.columns:
        df['ob_number'] = df['ob_number'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
    if 'OB item' in df.columns:
        df['OB item'] = (df['OB item'].astype(float).astype(int).astype(str).str.zfill(6))
    
    return df

def append_run_log(path: str, row_dict: Dict):
    import csv, os, re
    
    # Sanitize free-text fields to prevent CSV corruption
    text_fields = ["reason", "statusbar", "exception_message", "message", "code", "severity"]
    for field in text_fields:
        if field in row_dict and row_dict[field] is not None:
            # Replace newlines, tabs, and carriage returns with spaces
            row_dict[field] = re.sub(r'[\r\n\t]+', ' ', str(row_dict[field]))
            # Remove any remaining problematic characters
            row_dict[field] = str(row_dict[field]).strip()
    
    header = list(row_dict.keys())
    exists = os.path.exists(path)
    
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f, 
            fieldnames=header,
            quoting=csv.QUOTE_MINIMAL,  # Quote fields that contain special characters
            lineterminator="\n"
        )
        if not exists:
            w.writeheader()
        w.writerow(row_dict)


def read_run_log(env: str = "ECQ") -> Optional[pd.DataFrame]:
    """
    Read run log with multi-candidate approach.
    Prioritizes: run_log.csv -> {env}_run_log.csv -> latest *run_log*.csv
    """
    log_dir = Path("logs")
    candidates = [
        log_dir / "run_log.csv",
        log_dir / f"{env.lower()}_run_log.csv",
    ]
    
    # Fallback: latest *run_log*.csv
    try:
        latest = max((p for p in log_dir.glob("*run_log*.csv") if p.exists()),
                     key=lambda p: p.stat().st_mtime,
                     default=None)
        if latest:
            candidates.append(latest)
    except Exception:
        pass

    for path in candidates:
        if path and path.exists():
            try:
                df = pd.read_csv(path, on_bad_lines="skip")
                if not df.empty:
                    return df
            except Exception:
                continue

    return None


def append_loop2_results(results: List[Dict[str, Any]], env: str = "ECQ"):
    """Append Loop2 results to run log"""
    import csv
    import re
    from datetime import datetime
    
    if not results:
        return
    
    # Determine output path
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Try to append to existing run log, otherwise create new one
    candidates = [
        log_dir / "run_log.csv",
        log_dir / f"{env.lower()}_run_log.csv",
    ]
    
    output_path = None
    for path in candidates:
        if path.exists():
            output_path = path
            break
    
    if output_path is None:
        output_path = log_dir / f"{env.lower()}_run_log.csv"
    
    # Prepare data for writing
    fieldnames = set()
    for result in results:
        fieldnames.update(result.keys())
    fieldnames = sorted(list(fieldnames))
    
    # Write results
    with open(output_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        
        # Write header if file is new
        if not output_path.exists() or output_path.stat().st_size == 0:
            writer.writeheader()
        
        for result in results:
            # Sanitize text fields
            sanitized_result = {}
            for key, value in result.items():
                if isinstance(value, str) and key in ["message", "code", "status", "reason"]:
                    # Replace newlines, tabs with spaces
                    sanitized_result[key] = re.sub(r'[\r\n\t]+', ' ', str(value)).strip()
                else:
                    sanitized_result[key] = value
            writer.writerow(sanitized_result)