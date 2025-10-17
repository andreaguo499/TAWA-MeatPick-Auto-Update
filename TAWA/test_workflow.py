"""
Test script for TAWA workflow improvements
Tests pre-processing, main processing, and post-processing
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_preprocessing():
    """Test pre-processing: Fill TO items and calculate Dif"""
    print("\n" + "="*80)
    print("TEST 1: PRE-PROCESSING")
    print("="*80)
    
    from orchestrator_legacy.preprocess_csv import preprocess_csv
    
    csv_path = Path(r"D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New.csv")
    
    if not csv_path.exists():
        print(f"✗ CSV not found: {csv_path}")
        return False
    
    try:
        result = preprocess_csv(
            csv_path=str(csv_path),
            lgnum="SC1",
            fill_to_items=True,
            calc_dif=True
        )
        
        if result:
            print("✓ Pre-processing test PASSED")
            return True
        else:
            print("✗ Pre-processing test FAILED")
            return False
            
    except Exception as e:
        print(f"✗ Pre-processing test FAILED with error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_postprocessing():
    """Test post-processing: Write Operation to CSV"""
    print("\n" + "="*80)
    print("TEST 2: POST-PROCESSING")
    print("="*80)
    
    from orchestrator_legacy.postprocess_csv import postprocess_csv
    
    csv_path = Path(r"D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New.csv")
    runlog_path = Path(r"D:\File\AI\TAWA\logs\ecq_run_log.csv")
    
    if not csv_path.exists():
        print(f"✗ CSV not found: {csv_path}")
        return False
    
    if not runlog_path.exists():
        print(f"⚠ Run log not found: {runlog_path}")
        print("  This is expected if main processing hasn't run yet")
        return True  # Not a failure, just skip
    
    try:
        result = postprocess_csv(
            csv_path=str(csv_path),
            runlog_path=str(runlog_path),
            summarize=True
        )
        
        if result:
            print("✓ Post-processing test PASSED")
            return True
        else:
            print("✗ Post-processing test FAILED")
            return False
            
    except Exception as e:
        print(f"✗ Post-processing test FAILED with error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_dif_calculation():
    """Test Dif column calculation"""
    print("\n" + "="*80)
    print("TEST 3: DIF COLUMN CALCULATION")
    print("="*80)
    
    from orchestrator_legacy.preprocess_csv import calculate_dif_column
    import pandas as pd
    
    csv_path = Path(r"D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New.csv")
    
    if not csv_path.exists():
        print(f"✗ CSV not found: {csv_path}")
        return False
    
    try:
        # Read CSV before calculation
        df_before = pd.read_csv(csv_path)
        
        # Calculate Dif
        result = calculate_dif_column(str(csv_path))
        
        if result:
            # Read CSV after calculation
            df_after = pd.read_csv(csv_path)
            
            # Verify Dif column exists
            if 'Dif' in df_after.columns:
                print("✓ Dif column exists")
                
                # Verify calculation
                df_after['Ordered'] = pd.to_numeric(df_after['Ordered'], errors='coerce').fillna(0)
                df_after['Picked'] = pd.to_numeric(df_after['Picked'], errors='coerce').fillna(0)
                df_after['Dif_expected'] = df_after['Ordered'] - df_after['Picked']
                
                # Check if Dif matches expected
                if (df_after['Dif'] == df_after['Dif_expected']).all():
                    print("✓ Dif column calculation is correct")
                    print("✓ Dif column calculation test PASSED")
                    return True
                else:
                    print("✗ Dif column calculation mismatch")
                    return False
            else:
                print("✗ Dif column not found")
                return False
        else:
            print("✗ Dif column calculation test FAILED")
            return False
            
    except Exception as e:
        print(f"✗ Dif column calculation test FAILED with error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_decision_model():
    """Test decision model logic"""
    print("\n" + "="*80)
    print("TEST 4: DECISION MODEL")
    print("="*80)
    
    from rules.decision_model import decide_initial_to_confirmation
    
    test_cases = [
        {
            "name": "Picked = Ordered",
            "row": {"picked_qty": 100, "order_qty": 100},
            "expected_action": "CONFIRM_POST",
            "expected_to_recreate": False
        },
        {
            "name": "Picked > Ordered",
            "row": {"picked_qty": 120, "order_qty": 100},
            "expected_action": "CONFIRM_POSTWITHDIF",
            "expected_to_recreate": False
        },
        {
            "name": "Picked < Ordered",
            "row": {"picked_qty": 80, "order_qty": 100},
            "expected_action": "CONFIRM_TORECREATE",
            "expected_to_recreate": True
        },
        {
            "name": "Picked = 0",
            "row": {"picked_qty": 0, "order_qty": 100},
            "expected_action": "CONFIRM_TORECREATE",
            "expected_to_recreate": True
        }
    ]
    
    all_passed = True
    
    for test in test_cases:
        decision = decide_initial_to_confirmation(test["row"])
        
        if decision["action"] == test["expected_action"] and decision["to_recreate"] == test["expected_to_recreate"]:
            print(f"✓ {test['name']}: PASSED")
        else:
            print(f"✗ {test['name']}: FAILED")
            print(f"  Expected: {test['expected_action']}, to_recreate={test['expected_to_recreate']}")
            print(f"  Got: {decision['action']}, to_recreate={decision['to_recreate']}")
            all_passed = False
    
    if all_passed:
        print("✓ Decision model test PASSED")
    else:
        print("✗ Decision model test FAILED")
    
    return all_passed

def main():
    """Run all tests"""
    print("\n" + "="*80)
    print("TAWA WORKFLOW IMPROVEMENTS - TEST SUITE")
    print("="*80)
    
    results = {
        "Decision Model": test_decision_model(),
        "Dif Calculation": test_dif_calculation(),
        "Pre-processing": test_preprocessing(),
        "Post-processing": test_postprocessing()
    }
    
    print("\n" + "="*80)
    print("TEST RESULTS SUMMARY")
    print("="*80)
    
    for test_name, result in results.items():
        status = "✓ PASSED" if result else "✗ FAILED"
        print(f"{test_name}: {status}")
    
    all_passed = all(results.values())
    
    print("\n" + "="*80)
    if all_passed:
        print("ALL TESTS PASSED ✓")
    else:
        print("SOME TESTS FAILED ✗")
    print("="*80)
    
    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

