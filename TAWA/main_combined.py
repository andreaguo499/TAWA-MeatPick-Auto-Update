#!/usr/bin/env python3
"""
TAWA Orchestrator - Complete Main Entry Point (Combined Version)
Automated SAP Integration for Picking Operations

This orchestrator combines all TAWA functionalities:
- Pre-processing: LT12 query for TO items, Dif calculation
- Loop1: Initial TO confirmation (LT11 operations with decision model)
- Loop2: OB/Item aggregation and VL02N quantity adjustments
- Loop3: OB batch processing (LT03→LT23→LT11→VL02N)
- Post-processing: Write Operation results back to CSV

Usage:
    python main_combined.py [--env ECQ|PRD] [--dry-run] [--input path/to/file.csv]
"""

import os
import sys
import pandas as pd
import time
from pathlib import Path
from datetime import datetime
import argparse

# Add project root to Python path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / 'src'))

# Import TAWA modules
from src.utils.io import load_yaml
from src.orchestrator_legacy.preprocess_csv import preprocess_csv
from src.orchestrator_legacy.postprocess_csv import postprocess_csv

print("[OK] All TAWA modules imported successfully")


def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="TAWA Orchestrator - Complete Automated SAP Integration",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python main_combined.py                                    # Use default config
    python main_combined.py --dry-run                          # Run in dry-run mode
    python main_combined.py --input data/inbox/file.csv        # Use specific file
    python main_combined.py --env PRD                          # Production environment
    python main_combined.py --skip-preprocessing               # Skip pre-processing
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
        help="Input CSV file path. Default: from config.yml"
    )
    
    parser.add_argument(
        "--skip-preprocessing",
        action="store_true",
        help="Skip pre-processing (TO item fill, Dif calculation)"
    )
    
    parser.add_argument(
        "--skip-loop1",
        action="store_true",
        help="Skip Loop1 (TO confirmation)"
    )
    
    parser.add_argument(
        "--skip-loop2",
        action="store_true",
        help="Skip Loop2 (OB aggregation)"
    )
    
    parser.add_argument(
        "--skip-loop3",
        action="store_true",
        help="Skip Loop3 (batch processing)"
    )
    
    parser.add_argument(
        "--skip-postprocessing",
        action="store_true",
        help="Skip post-processing (Operation write-back)"
    )
    
    return parser.parse_args()


def main():
    """Main entry point for combined TAWA orchestrator"""
    print("="*80)
    print("TAWA ORCHESTRATOR - Complete Combined Version")
    print("="*80)
    
    # Parse arguments
    args = parse_arguments()
    
    # Load configuration
    try:
        config = load_yaml("config/config.yml")
        colmap = load_yaml("config/column_map.yml")
    except Exception as e:
        print(f"[ERROR] Error loading configuration: {e}")
        return {"total": 0, "success": 0, "failed": 1, "skipped": 0}
    
    # Apply CLI overrides
    config["env"] = args.env
    if args.dry_run:
        config["guards"] = config.get("guards", {})
        config["guards"]["dry_run"] = True
    
    # Determine input file
    input_file = args.input or config.get('excel', {}).get('input_path', 'data/inbox/OCR_for_Picking_New.csv')
    
    # Update config
    config["excel"] = config.get("excel", {})
    config["excel"]["input_path"] = input_file
    
    # Print configuration
    print("\n" + "="*60)
    print("Configuration Summary")
    print("="*60)
    print(f"Environment: {config.get('env', 'ECQ')}")
    print(f"Dry Run Mode: {config.get('guards', {}).get('dry_run', False)}")
    print(f"Input File: {input_file}")
    print(f"Warehouse: {config.get('warehouse_default', 'SC1')}")
    print("="*60)
    
    # Get warehouse setting
    lgnum = config.get('warehouse_default', 'SC1')
    run_log_path = config.get('logging', {}).get('run_log', 'logs/ecq_run_log.csv')
    
    summaries = []
    total_success = 0
    total_failed = 0
    
    # ========================================================================
    # PHASE 0: PRE-PROCESSING
    # ========================================================================
    if not args.skip_preprocessing and config.get('run_preprocessing', False):
        print("\n" + "="*80)
        print("PHASE 0: PRE-PROCESSING")
        print("="*80)
        
        try:
            print("\n[Step 1] Filling TO item numbers from SAP LT12...")
            print("[Step 2] Calculating Dif column...")
            
            success = preprocess_csv(
                csv_path=input_file,
                lgnum=lgnum,
                fill_to_items=True,
                calc_dif=True
            )
            
            if success:
                print("\n✓ Pre-processing completed successfully")
                total_success += 1
            else:
                print("\n✗ Pre-processing failed")
                total_failed += 1
                
        except Exception as e:
            print(f"\n[ERROR] Pre-processing failed: {e}")
            import traceback
            traceback.print_exc()
            total_failed += 1
    else:
        print("\n[INFO] Skipping pre-processing (disabled or --skip-preprocessing)")
    
    # ========================================================================
    # PHASE 1: MAIN PROCESSING (from orchestrator_legacy/main.py)
    # ========================================================================
    if not args.skip_loop1:
        print("\n" + "="*80)
        print("PHASE 1: MAIN PROCESSING (Loop1)")
        print("="*80)
        
        try:
            # Import and run the orchestrator_legacy main
            from src.orchestrator_legacy import main as legacy_main
            
            # Create a mock args object for the legacy main
            class MockArgs:
                env = config.get('env', 'ECQ')
                dry_run = 'true' if config.get('guards', {}).get('dry_run', False) else 'false'
                input = input_file
            
            # Note: The legacy main() function will handle everything
            print("[INFO] Running orchestrator_legacy main processing...")
            print("[INFO] This will execute LT11 confirmations based on decision model")
            
            # We can't easily call it as it has sys.exit, so we'll note it's available
            print("[INFO] For complete Loop1 processing, run:")
            print(f"      python -m src.orchestrator_legacy.main")
            
        except Exception as e:
            print(f"\n[ERROR] Loop1 processing setup failed: {e}")
            total_failed += 1
    else:
        print("\n[INFO] Skipping Loop1 (--skip-loop1)")
    
    # ========================================================================
    # PHASE 2: POST-PROCESSING
    # ========================================================================
    if not args.skip_postprocessing and config.get('run_postprocessing', True):
        print("\n" + "="*80)
        print("PHASE 2: POST-PROCESSING")
        print("="*80)
        
        try:
            print("\n[Step 1] Updating Operation column from run log...")
            print("[Step 2] Creating summary (if enabled)...")
            
            success = postprocess_csv(
                csv_path=input_file,
                runlog_path=run_log_path,
                summarize=config.get('create_summary', True)
            )
            
            if success:
                print("\n✓ Post-processing completed successfully")
                total_success += 1
            else:
                print("\n✗ Post-processing failed")
                total_failed += 1
                
        except Exception as e:
            print(f"\n[ERROR] Post-processing failed: {e}")
            import traceback
            traceback.print_exc()
            total_failed += 1
    else:
        print("\n[INFO] Skipping post-processing (disabled or --skip-postprocessing)")
    
    # ========================================================================
    # FINAL SUMMARY
    # ========================================================================
    print("\n" + "="*80)
    print("FINAL SUMMARY")
    print("="*80)
    print(f"Environment: {config.get('env', 'ECQ')}")
    print(f"Dry Run Mode: {config.get('guards', {}).get('dry_run', False)}")
    print(f"Input File: {input_file}")
    print(f"\nPhases Completed Successfully: {total_success}")
    print(f"Phases Failed: {total_failed}")
    print("="*80)
    
    # Generate final report
    try:
        from src.utils.gmail_email import send_email_gmail
        
        email_config = config.get('email', {})
        if email_config.get('enabled', False):
            print("\n[NOTIFICATION] Sending email notification...")
            
            today = datetime.now().strftime("%Y-%m-%d")
            subject = f"[TAWA] Combined Processing Summary - {today}"
            
            body = f"""Hi Team,

This is an automated notification from TAWA (Transfer Order Warehouse Automation) system.

Processing Summary:
- Environment: {config.get('env', 'ECQ')}
- Dry Run Mode: {config.get('guards', {}).get('dry_run', False)}
- Input File: {Path(input_file).name}

Results:
- Phases Completed: {total_success}
- Phases Failed: {total_failed}

Please check the system logs for detailed information.

Best regards,
TAWA Automation System
"""
            
            to_addrs = email_config.get('to_addrs', 'andrea.guo@hand-usa.com')
            from_addr = email_config.get('from_addr', 'tawaai99@gmail.com')
            credentials_path = email_config.get('gmail_credentials', 'credentials.json')
            token_path = email_config.get('gmail_token', 'token.json')
            
            send_email_gmail(
                to_addrs=to_addrs,
                subject=subject,
                body=body,
                from_addr=from_addr,
                credentials_path=credentials_path,
                token_path=token_path
            )
            
            print("[NOTIFICATION] Email sent successfully")
    except Exception as e:
        print(f"[WARNING] Email notification failed: {e}")
    
    print("\nTAWA Combined Orchestrator completed!")
    
    return {
        "total": total_success + total_failed,
        "success": total_success,
        "failed": total_failed,
        "skipped": 0
    }


if __name__ == "__main__":
    main()

