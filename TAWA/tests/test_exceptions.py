import pandas as pd
from pathlib import Path
from datetime import datetime

def add_test_exceptions():
    """
    Add test exception records to run_log.csv for testing exception report generation
    """
    # Read existing run log
    run_log_path = "logs/run_log.csv"
    if not Path(run_log_path).exists():
        print("Run log file not found")
        return
    
    df = pd.read_csv(run_log_path)
    print(f"Current run log has {len(df)} records")
    
    # Create test exception records
    test_exceptions = [
        {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "to": "2611999.0",
            "item": "1.0",
            "material": "TEST001",
            "order_qty": 1.0,
            "picked_qty": 0.5,
            "action": "CONFIRM_ACTUAL",
            "reason": "picked<=order",
            "to_recreate": False,
            "statusbar": "Authorization error: S#077, not authorized for LT11",
            "code": "AUTH_NOT_AUTHORIZED",
            "severity": "HIGH",
            "exception_message": "User lacks LT11 transaction authorization"
        },
        {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "to": "2611998.0",
            "item": "2.0",
            "material": "TEST002",
            "order_qty": 2.0,
            "picked_qty": 0.0,
            "action": "CONFIRM_ZERO",
            "reason": "picked=0",
            "to_recreate": False,
            "statusbar": "Insufficient stock: Available qty 0, Required qty 2.0",
            "code": "INSUFFICIENT_STOCK",
            "severity": "HIGH",
            "exception_message": "Stock level insufficient for transfer order"
        },
        {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "to": "2611997.0",
            "item": "3.0",
            "material": "TEST003",
            "order_qty": 2.0,
            "picked_qty": 1.5,
            "action": "CONFIRM_ACTUAL",
            "reason": "picked<=order",
            "to_recreate": False,
            "statusbar": "UI control not found: Confirm button ID changed",
            "code": "UI_CONTROL_NOT_FOUND",
            "severity": "MEDIUM",
            "exception_message": "SAP GUI control ID mismatch"
        },
        {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "to": "2611996.0",
            "item": "4.0",
            "material": "TEST004",
            "order_qty": 3.0,
            "picked_qty": 3.5,
            "action": "CONFIRM_ZERO",
            "reason": "picked>order -> post_with_diff/to_recreate",
            "to_recreate": True,
            "statusbar": "TO creation failed: Source storage location invalid",
            "code": "CREATE_TO_FAILED",
            "severity": "HIGH",
            "exception_message": "Transfer order creation failed due to invalid parameters"
        },
        {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "to": "2611995.0",
            "item": "5.0",
            "material": "TEST005",
            "order_qty": 1.0,
            "picked_qty": 1.0,
            "action": "CONFIRM_ACTUAL",
            "reason": "picked<=order",
            "to_recreate": False,
            "statusbar": "PGI failed: Delivery document not found",
            "code": "PGI_FAILED",
            "severity": "HIGH",
            "exception_message": "Post goods issue operation failed"
        }
    ]
    
    # Convert to DataFrame and append to existing data
    exception_df = pd.DataFrame(test_exceptions)
    combined_df = pd.concat([df, exception_df], ignore_index=True)
    
    # Save updated run log
    combined_df.to_csv(run_log_path, index=False)
    print(f"Added {len(test_exceptions)} test exception records")
    print(f"Updated run log now has {len(combined_df)} records")
    
    # Print summary of added exceptions
    print("\nAdded exception types:")
    for exc in test_exceptions:
        print(f"  - {exc['code']}: {exc['statusbar']}")

if __name__ == "__main__":
    add_test_exceptions()

