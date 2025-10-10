import pandas as pd
import yaml
from pathlib import Path
from typing import List, Dict, Any, Optional
import csv
import os
from datetime import datetime

def load_yaml(p: str) -> dict:
    """Load YAML configuration file"""
    return yaml.safe_load(Path(p).read_text(encoding="utf-8"))

def read_input_df(cfg: dict, colmap: dict) -> pd.DataFrame:
    """Read input Excel file and return DataFrame"""
    path = Path(cfg["excel"]["input_path"])
    
    # Use pandas + openpyxl to replace xlsm dependency
    if path.suffix.lower() in [".xlsm", ".xlsx", ".xls"]:
        try:
            # Try to read "ReviewData" sheet
            df = pd.read_excel(path, sheet_name="ReviewData", engine="openpyxl")
        except Exception:
            # If no ReviewData sheet, read the first sheet
            df = pd.read_excel(path, engine="openpyxl")
    else:
        df = pd.read_excel(path)
    
    # Only keep columns declared in mapping
    need = [v for v in colmap["columns"].values() if v in df.columns]
    return df[need].copy()

def rename_columns(df: pd.DataFrame, colmap: dict) -> pd.DataFrame:
    """Rename columns according to column mapping"""
    inv = {v: k for k, v in colmap["columns"].items()}
    out = df.rename(columns=inv)
    
    # Numeric column normalization
    for c in ["order_qty", "picked_qty"]:
        if c in out.columns:
            out[c] = pd.to_numeric(out[c], errors="coerce").fillna(0.0)
    return out

def append_run_log(path: str, row_dict: Dict):
    """Append a row to the run log CSV file"""
    header = list(row_dict.keys())
    exists = os.path.exists(path)
    
    # Ensure directory exists
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        if not exists:
            w.writeheader()
        w.writerow(row_dict)

def save_excel_with_signals(df: pd.DataFrame, output_path: str, signals: Optional[Dict[str, Any]] = None):
    """Save DataFrame to Excel with additional signal columns"""
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Create Excel writer
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        # Write main data
        df.to_excel(writer, sheet_name='ReviewData', index=False)
        
        # If there are signal data, write to additional sheet
        if signals:
            signals_df = pd.DataFrame(signals)
            signals_df.to_excel(writer, sheet_name='Signals', index=False)

def read_run_log(path: str) -> pd.DataFrame:
    """Read run log CSV file"""
    if not os.path.exists(path):
        return pd.DataFrame()
    
    return pd.read_csv(path)

def format_timestamp() -> str:
    """Get current timestamp in YYYY-MM-DD HH:MM:SS format"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
