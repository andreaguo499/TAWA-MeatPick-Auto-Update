"""
Input validation module for TAWA project
Validates Excel input files against column mappings and data requirements
"""
import sys
import pandas as pd
from pathlib import Path
from typing import Dict, List, Tuple, Any
import yaml


def load_yaml_config(config_path: str) -> dict:
    """Load YAML configuration file"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        print(f"[ERROR] Configuration file not found: {config_path}")
        return None
    except yaml.YAMLError as e:
        print(f"[ERROR] Configuration file format error {config_path}: {e}")
        return None
    except Exception as e:
        print(f"[ERROR] Failed to read configuration file {config_path}: {e}")
        return None


def check_excel_file_exists(excel_path: str) -> bool:
    """Check if Excel file exists"""
    path = Path(excel_path)
    if not path.exists():
        print(f"[ERROR] Excel file does not exist: {excel_path}")
        return False
    return True


def load_excel_data(excel_path: str) -> pd.DataFrame:
    """Load Excel data with appropriate engine"""
    try:
        path = Path(excel_path)
        if path.suffix.lower() in [".xlsm", ".xls"]:
            engine = None  # Use default Excel engine
        else:
            engine = "openpyxl"
        
        df = pd.read_excel(path, engine=engine)
        print(f"[OK] Excel file read successfully: {len(df)} rows of data")
        return df
    except Exception as e:
        print(f"[ERROR] Failed to read Excel file: {e}")
        return None


def validate_column_mapping(df: pd.DataFrame, colmap: dict) -> List[str]:
    """Validate that all required columns exist in the Excel file"""
    errors = []
    
    # Get required columns from column mapping
    required_columns = list(colmap["columns"].values())
    available_columns = df.columns.tolist()
    
    print(f"\n[INFO] Column mapping check:")
    print(f"   Required columns: {required_columns}")
    print(f"   Actual columns: {available_columns}")
    
    # Check for missing columns
    missing_columns = [col for col in required_columns if col not in available_columns]
    if missing_columns:
        errors.append(f"Missing required columns: {missing_columns}")
    
    # Check for extra columns (informational)
    extra_columns = [col for col in available_columns if col not in required_columns]
    if extra_columns:
        print(f"[INFO] Found extra columns (will be ignored): {extra_columns}")
    
    return errors


def validate_data_types(df: pd.DataFrame, colmap: dict) -> List[str]:
    """Validate data types for numeric columns"""
    errors = []
    
    # Get numeric columns from column mapping
    numeric_columns = {}
    for field_name in ["order_qty", "picked_qty"]:
        if field_name in colmap["columns"]:
            numeric_columns[field_name] = colmap["columns"][field_name]
    
    print(f"\n[INFO] Data type check:")
    
    for field_name, excel_col_name in numeric_columns.items():
        if excel_col_name in df.columns:
            print(f"   Checking column '{excel_col_name}' -> {field_name}")
            
            # Check for non-numeric values
            non_numeric_mask = pd.to_numeric(df[excel_col_name], errors='coerce').isna()
            non_numeric_rows = df[non_numeric_mask]
            
            if not non_numeric_rows.empty:
                error_details = []
                for idx, row in non_numeric_rows.iterrows():
                    value = row[excel_col_name]
                    error_details.append(f"Row {idx+2}: '{value}' (type: {type(value).__name__})")
                
                errors.append(f"Column '{excel_col_name}' contains non-numeric values: {'; '.join(error_details[:5])}")
                if len(error_details) > 5:
                    errors.append(f"    ... and {len(error_details)-5} more errors")
        else:
            errors.append(f"Required column '{excel_col_name}' does not exist")
    
    return errors


def validate_required_fields(df: pd.DataFrame, colmap: dict) -> List[str]:
    """Validate that required fields are not empty"""
    errors = []
    
    print(f"\n[INFO] Required fields check:")
    
    # Get required fields from column mapping
    required_fields = {}
    for field_name in ["to_number"]:
        if field_name in colmap["columns"]:
            required_fields[field_name] = colmap["columns"][field_name]
    
    for field_name, excel_col_name in required_fields.items():
        if excel_col_name in df.columns:
            print(f"   Checking column '{excel_col_name}' -> {field_name}")
            
            # Check for empty values
            empty_mask = df[excel_col_name].isna() | (df[excel_col_name].astype(str).str.strip() == "")
            empty_rows = df[empty_mask]
            
            if not empty_rows.empty:
                error_details = []
                for idx, row in empty_rows.iterrows():
                    error_details.append(f"Row {idx+2}")
                
                errors.append(f"Column '{excel_col_name}' contains empty values: {', '.join(error_details[:10])}")
                if len(error_details) > 10:
                    errors.append(f"    ... and {len(error_details)-10} more empty values")
        else:
            errors.append(f"Required column '{excel_col_name}' does not exist")
    
    return errors


def validate_data_ranges(df: pd.DataFrame, colmap: dict) -> List[str]:
    """Validate data ranges and business logic"""
    errors = []
    
    print(f"\n[INFO] Data range check:")
    
    # Check for negative quantities
    quantity_fields = []
    for field_name in ["order_qty", "picked_qty"]:
        if field_name in colmap["columns"]:
            quantity_fields.append((field_name, colmap["columns"][field_name]))
    
    for field_name, excel_col_name in quantity_fields:
        if excel_col_name in df.columns:
            numeric_col = pd.to_numeric(df[excel_col_name], errors='coerce')
            negative_mask = numeric_col < 0
            negative_rows = df[negative_mask]
            
            if not negative_rows.empty:
                error_details = []
                for idx, row in negative_rows.iterrows():
                    value = row[excel_col_name]
                    error_details.append(f"Row {idx+2}: {value}")
                
                errors.append(f"Column '{excel_col_name}' contains negative values: {'; '.join(error_details[:5])}")
                if len(error_details) > 5:
                    errors.append(f"    ... and {len(error_details)-5} more negative values")
    
    return errors


def print_validation_summary(total_errors: int, total_warnings: int):
    """Print validation summary"""
    print(f"\n{'='*60}")
    print(f"[SUMMARY] Validation Results Summary")
    print(f"{'='*60}")
    print(f"Total errors: {total_errors}")
    print(f"Total warnings: {total_warnings}")
    
    if total_errors == 0:
        print(f"[SUCCESS] Validation passed! Data file can be used for processing")
        return True
    else:
        print(f"[FAILED] Validation failed! Please fix the above errors and run again")
        return False


def print_error_list(errors: List[str], title: str = "Error List"):
    """Print formatted error list"""
    if errors:
        print(f"\n[ERROR] {title}:")
        for i, error in enumerate(errors, 1):
            print(f"   {i}. {error}")


def main() -> int:
    """Main validation function"""
    print("=" * 60)
    print("[VALIDATOR] TAWA Input Data Validation Tool")
    print("=" * 60)
    
    # Load configuration
    config = load_yaml_config("config/config.yml")
    if config is None:
        return 1
    
    colmap = load_yaml_config("config/column_map.yml")
    if colmap is None:
        return 1
    
    # Get Excel file path
    excel_path = config.get("excel", {}).get("input_path")
    if not excel_path:
        print("[ERROR] excel.input_path not found in configuration file")
        return 1
    
    print(f"[INFO] Excel file path: {excel_path}")
    
    # Check if file exists
    if not check_excel_file_exists(excel_path):
        return 1
    
    # Load Excel data
    df = load_excel_data(excel_path)
    if df is None:
        return 1
    
    if df.empty:
        print("[ERROR] Excel file is empty")
        return 1
    
    # Perform validations
    all_errors = []
    
    # 1. Column mapping validation
    col_errors = validate_column_mapping(df, colmap)
    all_errors.extend(col_errors)
    
    # 2. Data type validation
    type_errors = validate_data_types(df, colmap)
    all_errors.extend(type_errors)
    
    # 3. Required fields validation
    req_errors = validate_required_fields(df, colmap)
    all_errors.extend(req_errors)
    
    # 4. Data range validation
    range_errors = validate_data_ranges(df, colmap)
    all_errors.extend(range_errors)
    
    # Print results
    print_error_list(all_errors)
    
    # Print summary and return exit code
    success = print_validation_summary(len(all_errors), 0)
    return 0 if success else 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
