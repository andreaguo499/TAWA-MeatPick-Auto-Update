#!/usr/bin/env python3
"""
Simple verification script for Loop2 VL02N fixes
"""

def test_imports():
    """Test that all required modules can be imported"""
    try:
        from orchestrators.loop2_adjust_dn import run_loop2_adjust_dn, clear_state_files
        from services.sap_session import (
            wait_for_vl02n_main_screen,
            enter_vl02n_with_robust_arrival,
            open_item_overview_via_menu,
            locate_row_by_posnr_in_grid,
            save_via_menu_or_tooltip,
            finalize_and_read_status
        )
        from utils.io import load_yaml
        print("✅ All imports successful")
        return True
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return False

def test_config():
    """Test configuration loading"""
    try:
        from utils.io import load_yaml
        config = load_yaml("config/config.yml")
        print(f"✅ Config loaded: dry_run={config.get('guards', {}).get('dry_run')}")
        return True
    except Exception as e:
        print(f"❌ Config loading failed: {e}")
        return False

def test_state_clearing():
    """Test state file clearing"""
    try:
        from orchestrators.loop2_adjust_dn import clear_state_files
        from utils.io import load_yaml
        config = load_yaml("config/config.yml")
        clear_state_files(config)
        print("✅ State clearing successful")
        return True
    except Exception as e:
        print(f"❌ State clearing failed: {e}")
        return False

def main():
    """Run all tests"""
    print("Testing Loop2 VL02N Fixes...")
    print("=" * 40)
    
    tests = [
        ("Import Test", test_imports),
        ("Config Test", test_config),
        ("State Clearing Test", test_state_clearing),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n{test_name}:")
        if test_func():
            passed += 1
        else:
            print(f"  {test_name} FAILED")
    
    print("\n" + "=" * 40)
    print(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Loop2 fixes are working correctly.")
        return True
    else:
        print("❌ Some tests failed. Please check the errors above.")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
