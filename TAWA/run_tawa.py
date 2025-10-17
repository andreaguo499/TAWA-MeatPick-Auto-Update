#!/usr/bin/env python3
"""
TAWA Unified Startup Script
Automatically selects appropriate processing flow based on requirements
"""

import sys
import argparse
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / 'src'))


def print_banner():
    print("="*80)
    print(" "*20 + "TAWA - Transfer Order Warehouse Automation")
    print(" "*30 + "Unified Startup Script")
    print("="*80)


def main():
    print_banner()
    
    parser = argparse.ArgumentParser(
        description="TAWA Unified Startup Script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Usage Scenarios:

1. Simple Mode (Recommended): Preprocess + Main Process + Postprocess
   python run_tawa.py --mode simple
   
2. Full Mode: Complete flow including Loop1-3
   python run_tawa.py --mode full
   
3. Preprocess Only: Fill TO item and calculate Dif
   python run_tawa.py --mode preprocess
   
4. Postprocess Only: Write Operation column
   python run_tawa.py --mode postprocess

Options:
   --dry-run              Simulation mode, no real SAP calls
   --input FILE           Specify input file
   --env ECQ|PRD          Specify environment (default ECQ)
        """
    )
    
    parser.add_argument(
        "--mode",
        choices=["simple", "full", "preprocess", "postprocess"],
        default="full",
        help="Run mode (default: full - complete flow)"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulation mode"
    )
    
    parser.add_argument(
        "--input",
        type=str,
        help="Input file path"
    )
    
    parser.add_argument(
        "--env",
        choices=["ECQ", "PRD"],
        default="ECQ",
        help="Environment (default: ECQ)"
    )
    
    args = parser.parse_args()
    
    print(f"\nRun mode: {args.mode}")
    print(f"Environment: {args.env}")
    print(f"Dry run mode: {args.dry_run}")
    if args.input:
        print(f"Input file: {args.input}")
    print()
    
    # Execute corresponding script based on mode
    if args.mode == "simple":
        print("[INFO] Running simple mode (preprocess + main process + postprocess)")
        print("[INFO] Executing: python -m src.orchestrator_legacy.main")
        
        # Build command line arguments
        cmd_args = []
        if args.env:
            cmd_args.extend(["--env", args.env])
        if args.dry_run:
            cmd_args.append("--dry-run=true")
        else:
            cmd_args.append("--dry-run=false")
        if args.input:
            cmd_args.extend(["--input", args.input])
        
        # Import and run
        import subprocess
        cmd = [sys.executable, "-m", "src.orchestrator_legacy.main"] + cmd_args
        result = subprocess.run(cmd, cwd=Path(__file__).parent)
        sys.exit(result.returncode)
        
    elif args.mode == "full":
        print("[INFO] Running full mode (Loop1 + Loop2 + Loop3)")
        print("[INFO] Executing: python main.py")
        
        # Import and run main.py from root directory
        import subprocess
        cmd_args = []
        if args.env:
            cmd_args.extend(["--env", args.env])
        if args.dry_run:
            cmd_args.append("--dry-run")
        if args.input:
            cmd_args.extend(["--input", args.input])
        
        cmd = [sys.executable, "main.py"] + cmd_args
        result = subprocess.run(cmd, cwd=Path(__file__).parent)
        sys.exit(result.returncode)
        
    elif args.mode == "preprocess":
        print("[INFO] Running preprocess only")
        from src.orchestrator_legacy.preprocess_csv import preprocess_csv
        from src.utils.io import load_yaml
        
        # Load config
        config = load_yaml("config/config.yml")
        input_file = args.input or config.get('data', {}).get('inbox_csv_backup', 
                                                              'data/inbox/OCR_for_Picking_New.csv')
        lgnum = config.get('warehouse_default', 'SC1')
        
        print(f"Input file: {input_file}")
        print(f"Warehouse: {lgnum}")
        
        success = preprocess_csv(
            csv_path=input_file,
            lgnum=lgnum,
            fill_to_items=True,
            calc_dif=True
        )
        
        if success:
            print("\n✓ Preprocessing completed successfully")
            sys.exit(0)
        else:
            print("\n✗ Preprocessing failed")
            sys.exit(1)
            
    elif args.mode == "postprocess":
        print("[INFO] Running postprocess only")
        from src.orchestrator_legacy.postprocess_csv import postprocess_csv
        from src.utils.io import load_yaml
        
        # Load config
        config = load_yaml("config/config.yml")
        input_file = args.input or config.get('data', {}).get('inbox_csv_backup', 
                                                              'data/inbox/OCR_for_Picking_New.csv')
        runlog_path = config.get('logging', {}).get('run_log', 'logs/ecq_run_log.csv')
        
        print(f"Input file: {input_file}")
        print(f"Run log: {runlog_path}")
        
        success = postprocess_csv(
            csv_path=input_file,
            runlog_path=runlog_path,
            summarize=config.get('create_summary', True)
        )
        
        if success:
            print("\n✓ Postprocessing completed successfully")
            sys.exit(0)
        else:
            print("\n✗ Postprocessing failed")
            sys.exit(1)


if __name__ == "__main__":
    main()

