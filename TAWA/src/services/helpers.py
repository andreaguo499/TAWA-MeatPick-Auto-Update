import pandas as pd

def parse_statusbar(text: str) -> dict:
    """
    Parse SAP status bar text and return structured information
    
    Args:
        text: SAP status bar text
        
    Returns:
        dict: {"code": "...", "severity": "..."}
    """
    if not text:
        return {"code": "UNKNOWN", "severity": "UNKNOWN"}
    
    text_lower = text.lower()
    
    # TO Confirmation success
    if "has been confirmed" in text_lower:
        return {"code": "TO_CONFIRMED", "severity": "INFO"}
    
    # TO Already confirmed - Transfer order item already confirmed
    if "is already confirmed" in text_lower or "already confirmed" in text_lower:
        return {"code": "TO_ALREADY_CONFIRMED", "severity": "INFO"}
    
    # Insufficient stock (MessageNumber=150 or "only" + "available")
    if ("only" in text_lower and "available" in text_lower) or "messagenumber=150" in text_lower:
        return {"code": "INSUFFICIENT_STOCK", "severity": "HIGH"}
    
    # Authorization issues - Authorization exception detection
    if ("not authorized" in text_lower or "unauthorized" in text_lower or 
        "s#077" in text_lower or "s077" in text_lower or
        "authorization" in text_lower or "permission denied" in text_lower or 
        "access denied" in text_lower):
        return {"code": "AUTH_NOT_AUTHORIZED", "severity": "HIGH"}
    
    # Transfer order not found
    if "not found" in text_lower or "does not exist" in text_lower:
        return {"code": "TO_NOT_FOUND", "severity": "HIGH"}
    
    # Material not found
    if "material" in text_lower and ("not found" in text_lower or "invalid" in text_lower):
        return {"code": "MATERIAL_NOT_FOUND", "severity": "HIGH"}
    
    # Warehouse not found
    if "warehouse" in text_lower and ("not found" in text_lower or "invalid" in text_lower):
        return {"code": "WAREHOUSE_NOT_FOUND", "severity": "HIGH"}
    
    # Required fields validation errors
    if ("fill in all required entry fields" in text_lower or 
        "required entry fields" in text_lower or
        "fill in all required" in text_lower):
        return {"code": "REQUIRED_FIELDS_MISSING", "severity": "HIGH"}
    
    # Quantity validation errors
    if "quantity" in text_lower and ("invalid" in text_lower or "exceeds" in text_lower):
        return {"code": "QUANTITY_ERROR", "severity": "HIGH"}
    
    # System errors
    if "error" in text_lower or "exception" in text_lower:
        return {"code": "SYSTEM_ERROR", "severity": "HIGH"}
    
    # Warning messages
    if "warning" in text_lower or "warn" in text_lower:
        return {"code": "WARNING", "severity": "MEDIUM"}
    
    # Success messages (generic)
    if "success" in text_lower or "completed" in text_lower or "saved" in text_lower:
        return {"code": "SUCCESS", "severity": "INFO"}
    
    # Default case - unknown message
    return {"code": "UNKNOWN", "severity": "UNKNOWN"}


def is_authorization_error(text: str) -> bool:
    """
    Check if status bar contains authorization exception information
    
    Args:
        text: SAP status bar text
        
    Returns:
        bool: Whether it is an authorization exception
    """
    if not text:
        return False
    
    text_lower = text.lower()
    
    # Authorization exception keyword detection
    auth_keywords = [
        "not authorized",
        "unauthorized", 
        "s#077",
        "s077",
        "authorization",
        "permission denied",
        "access denied"
    ]
    
    return any(keyword in text_lower for keyword in auth_keywords)


def parse_authorization_error(text: str) -> dict:
    """
    Parse authorization exception and return structured information
    
    Args:
        text: SAP status bar text
        
    Returns:
        dict: {"code": "AUTH_NOT_AUTHORIZED", "severity": "HIGH", "success": False}
    """
    if is_authorization_error(text):
        return {
            "code": "AUTH_NOT_AUTHORIZED",
            "severity": "HIGH", 
            "success": False,
            "message": f"Authorization exception: {text}"
        }
    
    return None


def should_retry(result_code: str) -> bool:
    """Check if the result code indicates a retryable error"""
    retryable_codes = ["UI_CONTROL_NOT_FOUND", "TIMEOUT_OR_NETWORK", "UI_TIMEOUT"]
    return result_code in retryable_codes


def execute_with_retry(func, max_retries: int = 3, **kwargs):
    """
    Execute a function with retry logic for specific error codes
    
    Args:
        func: Function to execute
        max_retries: Maximum number of retries (default: 3)
        **kwargs: Arguments to pass to the function
        
    Returns:
        Result from function execution
    """
    import time
    
    retry_delays = [1, 2, 4]  # 1s, 2s, 4s delays
    
    for attempt in range(max_retries + 1):
        try:
            result = func(**kwargs)
            
            # If result is successful or not retryable, return immediately
            if result.get("success", False) or not should_retry(result.get("code", "")):
                if attempt > 0:
                    print(f"[SUCCESS] Operation succeeded after {attempt} retries")
                result["retry_count"] = attempt
                return result
            
            # If this is the last attempt, return the result
            if attempt == max_retries:
                print(f"[FAILED] Operation failed after {max_retries} retries")
                result["retry_count"] = attempt
                return result
            
            # Wait before retrying
            delay = retry_delays[min(attempt, len(retry_delays) - 1)]
            print(f"[RETRY] Attempt {attempt + 1} failed with code '{result.get('code', '')}', retrying in {delay}s...")
            time.sleep(delay)
            
        except Exception as e:
            if attempt == max_retries:
                print(f"[ERROR] Operation failed after {max_retries} retries with exception: {e}")
                return {
                    "success": False,
                    "message": f"Exception after {max_retries} retries: {str(e)}",
                    "code": "SYSTEM_ERROR",
                    "severity": "HIGH",
                    "retry_count": attempt
                }
            
            delay = retry_delays[min(attempt, len(retry_delays) - 1)]
            print(f"[RETRY] Attempt {attempt + 1} failed with exception: {e}, retrying in {delay}s...")
            time.sleep(delay)


def generate_auth_request_report(row: dict, result: dict):
    """
    Generate authorization request ticket template
    
    Args:
        row: Processed row data
        result: SAP call result
    """
    from pathlib import Path
    from datetime import datetime
    
    # Generate report based on memory path rules
    today = datetime.now().strftime("%Y%m%d")
    report_dir = Path("D:/File/AI/pmo/code/reports") / today
    report_dir.mkdir(parents=True, exist_ok=True)
    
    report_file = report_dir / "auth_request.txt"
    
    # T-code list
    tcode_list = ["LT11", "LT21", "LT23", "LT03", "VL02N", "LS26", "VL03N"]
    
    # Generate ticket template content
    content = f"""Authorization Request Ticket Template
==================

Application Time: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
User: [User Placeholder]
System: SAP

Error Information:
- Error Code: {result['code']}
- Severity Level: {result['severity']}
- Error Message: {result['message']}

Related Data:
- Transfer Order Number: {row['to_number']}
- Item Number: {row['to_item']}
- Order Quantity: {row['order_qty']}
- Picked Quantity: {row['picked_qty']}

Required T-code Authorization List:
{chr(10).join(f"- {tcode}" for tcode in tcode_list)}

SU53 Guidance:
1. Execute transaction code SU53 in SAP system
2. View authorization check log
3. Confirm missing authorization objects
4. Contact system administrator to apply for corresponding permissions

Recommended Solutions:
1. Check user role configuration
2. Confirm T-code permission assignment
3. Verify authorization object settings
4. If needed, apply for new authorization roles

Note:
This ticket is automatically generated by TAWA system for handling LT11 unauthorized errors (S#077).
"""
    
    # Write to file
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"[AUTH REPORT] Authorization request ticket generated: {report_file}")


def simulate_dry_run_with_retry(row: dict, decision: dict, whs_default: str) -> dict:
    """
    Simulate retry mechanism in dry-run mode
    
    Args:
        row: Processed row data
        decision: Decision result
        whs_default: Default warehouse
        
    Returns:
        dict: Simulated SAP call result
    """
    def simulate_sap_call():
        """Simulate SAP call"""
        if decision["action"] == "CONFIRM_POST":
            print(f"[DRY RUN] LT11 confirm_post: TO={row['to_number']}, Item={row['to_item']}, Warehouse={whs_default}, Qty={decision['actual_qty']}")
        elif decision["action"] == "CONFIRM_POSTWITHDIF":
            print(f"[DRY RUN] LT11 confirm_with_diff: TO={row['to_number']}, Item={row['to_item']}, Warehouse={whs_default}, Qty={decision['actual_qty']}")
        elif decision["action"] == "CONFIRM_TORECREATE":
            print(f"[DRY RUN] LT11 confirm_zero: TO={row['to_number']}, Item={row['to_item']}, Warehouse={whs_default}")
        
        # Simulate S#077 unauthorized error - for specific TO numbers
        if str(row['to_number']).startswith("2611950") and str(row['to_item']).startswith("1"):
            return {"success": False, "message": "You are not authorized to execute transaction LT11 (S#077)", "code": "AUTH_NOT_AUTHORIZED", "severity": "HIGH"}
        # Simulate UI_CONTROL_NOT_FOUND error - for specific TO numbers to test retry mechanism
        elif str(row['to_number']).startswith("2612000") and str(row['to_item']).startswith("1"):
            return {"success": False, "message": "UI control 'wnd[0]/usr/txtLTAP-NISTA' not found", "code": "UI_CONTROL_NOT_FOUND", "severity": "HIGH"}
        else:
            return {"success": True, "message": "Simulated confirmation success - DRY RUN", "code": "TO_CONFIRMED", "severity": "INFO"}
    
    # Use retry mechanism
    return execute_with_retry(simulate_sap_call, max_retries=3)


def validate_input_data(config: dict, colmap: dict) -> bool:
    """
    Validate input data file
    
    Args:
        config: Configuration dictionary
        colmap: Column mapping dictionary
        
    Returns:
        bool: Whether validation passed
    """
    import pandas as pd
    import yaml
    from pathlib import Path
    
    print("=" * 60)
    print("[VALIDATOR] TAWA Input Data Validation Tool")
    print("=" * 60)
    
    # Get Excel file path
    excel_path = config.get("excel", {}).get("input_path")
    if not excel_path:
        print("[ERROR] excel.input_path not found in configuration file")
        return False
    
    print(f"[INFO] Excel file path: {excel_path}")
    
    # Check if file exists
    path = Path(excel_path)
    if not path.exists():
        print(f"[ERROR] Excel file does not exist: {excel_path}")
        return False
    
    # Load Excel data
    try:
        if path.suffix.lower() in [".xlsm", ".xls"]:
            engine = None  # Use default Excel engine
        else:
            engine = "openpyxl"
        
        df = pd.read_excel(path, engine=engine)
        print(f"[OK] Excel file read successfully: {len(df)} rows of data")
    except Exception as e:
        print(f"[ERROR] Failed to read Excel file: {e}")
        return False
    
    if df.empty:
        print("[ERROR] Excel file is empty")
        return False
    
    # Perform validations
    all_errors = []
    
    # 1. Column mapping validation
    col_errors = _validate_column_mapping(df, colmap)
    all_errors.extend(col_errors)
    
    # 2. Data type validation
    type_errors = _validate_data_types(df, colmap)
    all_errors.extend(type_errors)
    
    # 3. Required fields validation
    req_errors = _validate_required_fields(df, colmap)
    all_errors.extend(req_errors)
    
    # 4. Data range validation
    range_errors = _validate_data_ranges(df, colmap)
    all_errors.extend(range_errors)
    
    # Print results
    _print_error_list(all_errors)
    
    # Print summary and return result
    success = _print_validation_summary(len(all_errors), 0)
    return success


def _validate_column_mapping(df: pd.DataFrame, colmap: dict) -> list:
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


def _validate_data_types(df: pd.DataFrame, colmap: dict) -> list:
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


def _validate_required_fields(df: pd.DataFrame, colmap: dict) -> list:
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


def _validate_data_ranges(df: pd.DataFrame, colmap: dict) -> list:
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


def _print_error_list(errors: list, title: str = "Error List"):
    """Print formatted error list"""
    if errors:
        print(f"\n[ERROR] {title}:")
        for i, error in enumerate(errors, 1):
            print(f"   {i}. {error}")


def _print_validation_summary(total_errors: int, total_warnings: int) -> bool:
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