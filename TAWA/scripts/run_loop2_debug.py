#!/usr/bin/env python3
"""
Loop2 Debug Script - Contains debugging, testing, and utility functions
that were removed from the production Loop2 orchestrator.

This script provides:
1. Loop1 checkpoint clearing
2. LT21→VL02N jump testing
3. Interactive debugging options
4. Declarative output for development
"""

import json
import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.orchestrators.loop2_adjust_dn import run_loop2_adjust_dn
from src.services.lt21 import get_dn_and_jump_to_vl02n


def clear_loop1_checkpoints():
    """Clear Loop1 checkpoints to force reprocessing"""
    print("\n=== CLEARING LOOP1 CHECKPOINTS ===")
    
    # Clear Loop1 checkpoints
    checkpoint_path = Path("state/checkpoints.json")
    if checkpoint_path.exists():
        with open(checkpoint_path, 'r', encoding='utf-8') as f:
            checkpoints = json.load(f)
        
        # Clear Loop1 checkpoints
        loop1_keys = [k for k in checkpoints.keys() if '_loop1' in k or 'loop1' in k.lower()]
        for key in loop1_keys:
            del checkpoints[key]
            print(f"Cleared checkpoint: {key}")
        
        with open(checkpoint_path, 'w', encoding='utf-8') as f:
            json.dump(checkpoints, f, ensure_ascii=False, indent=2)
        
        print(f"✓ Cleared {len(loop1_keys)} Loop1 checkpoints")
    else:
        print("No checkpoint file found")
    
    # Also clear the run log to start fresh
    run_log_path = Path("D:/File/AI/TAWA/logs/ecq_run_log_backup.csv")
    if run_log_path.exists():
        run_log_path.unlink()
        print("✓ Cleared run log file")


def test_lt21_vl02n_jump():
    """Test LT21→VL02N jump directly with sample data"""
    print("\n=== TESTING LT21→VL02N JUMP DIRECTLY ===")
    
    # Test with sample data that should generate TORECREATE records
    test_to_number = "2611950"
    test_to_item = "1" 
    test_warehouse = "SC1"
    
    try:
        print(f"Testing LT21→VL02N jump:")
        print(f"  TO Number: {test_to_number}")
        print(f"  TO Item: {test_to_item}")
        print(f"  Warehouse: {test_warehouse}")
        
        # Test the jump mechanism
        result = get_dn_and_jump_to_vl02n(test_to_number, test_to_item, test_warehouse)
        
        print(f"\nJump Result:")
        print(f"  Success: {result['success']}")
        print(f"  Code: {result.get('code', 'N/A')}")
        print(f"  Message: {result.get('message', 'N/A')}")
        
        if result['success']:
            print(f"  DN Number: {result.get('ob', 'N/A')}")
            print(f"  DN Item: {result.get('posnr', 'N/A')}")
            print(f"  Jump Code: {result.get('jump_code', 'N/A')}")
            print(f"  Jump Message: {result.get('jump_message', 'N/A')}")
            print("\n✓ LT21→VL02N jump successful!")
            print("You should now be in VL02N transaction.")
        else:
            print("\n✗ LT21→VL02N jump failed")
            print("Check the error message above for details.")
            
        return result
            
    except Exception as e:
        print(f"✗ Error testing LT21→VL02N jump: {e}")
        import traceback
        traceback.print_exc()
        return None


def run_loop2_debug():
    """Run Loop2 with debugging capabilities"""
    print("\n" + "=" * 60)
    print("RUNNING LOOP2 - Adjust DN Quantities")
    print("=" * 60)
    
    # Load config
    try:
        import yaml
        config_path = Path("config/config.yml")
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
        else:
            print("✗ No configuration file found")
            return None
    except Exception as e:
        print(f"✗ Error loading config: {e}")
        return None
    
    try:
        # Loop2 reads from run_log.csv (created by Loop1)
        # It doesn't need the original dataframe
        summary = run_loop2_adjust_dn(dataframe=None, config=config)
        
        print("\nLoop2 Summary:")
        print(f"  Total: {summary.get('total', 0)}")
        print(f"  Success: {summary.get('success', 0)}")
        print(f"  Failed: {summary.get('failed', 0)}")
        print(f"  Skipped: {summary.get('skipped', 0)}")
        
        if 'exceptions_by_code' in summary:
            print(f"  Exceptions: {summary['exceptions_by_code']}")
        
        return summary
        
    except Exception as e:
        print(f"✗ Error running Loop2: {e}")
        import traceback
        traceback.print_exc()
        return None


def clear_loop2_checkpoints():
    """Clear Loop2 checkpoints only"""
    print("\n=== CLEARING LOOP2 CHECKPOINTS ===")
    
    checkpoint_path = Path("state/checkpoints.json")
    if checkpoint_path.exists():
        with open(checkpoint_path, 'r', encoding='utf-8') as f:
            checkpoints = json.load(f)
        
        # Clear Loop2 checkpoints
        loop2_keys = [k for k in checkpoints.keys() if '_loop2' in k or 'loop2' in k.lower()]
        for key in loop2_keys:
            del checkpoints[key]
            print(f"Cleared checkpoint: {key}")
        
        with open(checkpoint_path, 'w', encoding='utf-8') as f:
            json.dump(checkpoints, f, ensure_ascii=False, indent=2)
        
        print(f"✓ Cleared {len(loop2_keys)} Loop2 checkpoints")
    else:
        print("No checkpoint file found")


def show_run_log_status():
    """Show current run log status"""
    print("\n=== RUN LOG STATUS ===")
    
    log_dir = Path("logs")
    if not log_dir.exists():
        print("No logs directory found")
        return
    
    run_log_files = list(log_dir.glob("*run_log*.csv"))
    if not run_log_files:
        print("No run log files found")
        return
    
    for log_file in run_log_files:
        try:
            import pandas as pd
            df = pd.read_csv(log_file)
            print(f"\n{log_file.name}:")
            print(f"  Records: {len(df)}")
            if 'to_recreate' in df.columns:
                to_recreate_count = df['to_recreate'].sum() if df['to_recreate'].dtype == bool else (df['to_recreate'] == True).sum()
                print(f"  TORECREATE: {to_recreate_count}")
            print(f"  Columns: {list(df.columns)}")
        except Exception as e:
            print(f"  Error reading {log_file.name}: {e}")


def main():
    """Main debug menu"""
    print("\n" + "=" * 60)
    print("LOOP2 DEBUG OPTIONS")
    print("=" * 60)
    print("1. clear_loop1_checkpoints() - Clear Loop1 checkpoints to force fresh processing")
    print("2. clear_loop2_checkpoints() - Clear Loop2 checkpoints only")
    print("3. test_lt21_vl02n_jump() - Test LT21→VL02N jump directly")
    print("4. run_loop2_debug() - Run full Loop2 workflow")
    print("5. show_run_log_status() - Show current run log status")
    print("\nNote: If Loop2 shows 0 records, run clear_loop1_checkpoints() first,")
    print("then run Loop1 again to generate TORECREATE records.")
    
    while True:
        try:
            choice = input("\nEnter choice (1-5, or 'q' to quit): ").strip()
            
            if choice.lower() == 'q':
                break
            elif choice == '1':
                clear_loop1_checkpoints()
            elif choice == '2':
                clear_loop2_checkpoints()
            elif choice == '3':
                test_lt21_vl02n_jump()
            elif choice == '4':
                run_loop2_debug()
            elif choice == '5':
                show_run_log_status()
            else:
                print("Invalid choice. Please enter 1-5 or 'q'.")
                
        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    main()
