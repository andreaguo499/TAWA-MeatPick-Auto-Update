#!/usr/bin/env python3
"""
Test script for Enhanced Loop2 functionality

Tests the FRD-compliant Loop2 implementation with:
- UOM rules (LB vs non-LB)
- Organic Chicken special cases
- Exception handling
- Inventory weight sync
- LT21 to VL02N jump functionality
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from datetime import datetime

# Mock the SAP session dependencies for testing
class MockSession:
    def __init__(self):
        self.Info = type('Info', (), {'Transaction': 'VL02N'})()
    
    def findById(self, path, strict=True):
        return type('MockElement', (), {'text': '1234567890', 'SetFocus': lambda: None, 'maximize': lambda: None})()

def mock_get_session():
    return MockSession()

# Mock the SAP services
sys.modules['src.services.sap_session'] = type('MockModule', (), {'get_session': mock_get_session})()
sys.modules['src.services.lt21'] = type('MockModule', (), {
    'get_delivery_by_to': lambda to, item: ('1234567890', '000001'),
    'get_dn_and_jump_to_vl02n': lambda to, item, warehouse: {'success': True, 'ob': '1234567890', 'posnr': '000001'}
})()
sys.modules['src.services.vl02n'] = type('MockModule', (), {
    'open_vl02n_and_load_dn': lambda session, vbeln: None,
    'locate_item': lambda session, article, posnr6: 'ARTICLE',
    'set_lfimg_and_handle_msg150': lambda session, qty: (qty, 0.0, 'Success'),
    'back_to_overview': lambda session: None,
    'save_vl02n': lambda session: None
})()

from src.orchestrators.loop2_adjust_dn import (
    _is_organic_chicken, _is_meat_material, _apply_uom_rules,
    _handle_organic_chicken_special_case, _handle_inventory_weight_sync,
    run_loop2_adjust_dn, run_loop2_enhanced_with_lt21_jump
)

def test_organic_chicken_detection():
    """Test organic chicken material detection"""
    print("=== Testing Organic Chicken Detection ===")
    
    test_cases = [
        ("ORGANIC_CHICKEN_001", True),
        ("ORG_CHK_002", True),
        ("CHICKEN_ORG_003", True),
        ("ORGANIC_CHK_004", True),
        ("REGULAR_CHICKEN_001", False),
        ("BEEF_001", False),
        ("PACKAGING_001", False)
    ]
    
    for material, expected in test_cases:
        result = _is_organic_chicken(material)
        status = "PASS" if result == expected else "FAIL"
        print(f"{status} {material}: {result} (expected {expected})")

def test_meat_material_detection():
    """Test meat material detection"""
    print("\n=== Testing Meat Material Detection ===")
    
    test_cases = [
        ("BEEF_001", True),
        ("PORK_002", True),
        ("CHICKEN_003", True),
        ("LAMB_004", True),
        ("TURKEY_005", True),
        ("MEAT_006", True),
        ("PACKAGING_001", False),
        ("ORGANIC_CHICKEN_001", True)  # Contains CHICKEN
    ]
    
    for material, expected in test_cases:
        result = _is_meat_material(material)
        status = "PASS" if result == expected else "FAIL"
        print(f"{status} {material}: {result} (expected {expected})")

def test_uom_rules():
    """Test UOM rules application"""
    print("\n=== Testing UOM Rules ===")
    
    test_cases = [
        # (uom, handwritten_qty, printed_qty, material, expected_action, expected_final_qty)
        ("LB", 25.5, 25.0, "CHICKEN_001", "UPDATE", 25.5),
        ("LB", 20.0, 25.0, "BEEF_001", "UPDATE", 20.0),
        ("EA", 95.0, 100.0, "PACKAGING_001", "UPDATE", 95.0),
        ("EA", 105.0, 100.0, "PACKAGING_002", "SKIP", 100.0),
        ("CV", 50.0, 50.0, "CONTAINER_001", "UPDATE", 50.0),
        ("CV", 60.0, 50.0, "CONTAINER_002", "SKIP", 50.0)
    ]
    
    for uom, handwritten, printed, material, expected_action, expected_final_qty in test_cases:
        result = _apply_uom_rules(uom, handwritten, printed, material)
        action_ok = result["action"] == expected_action
        qty_ok = result["final_qty"] == expected_final_qty
        status = "PASS" if action_ok and qty_ok else "FAIL"
        print(f"{status} {uom}: {handwritten} vs {printed} -> {result['action']} ({result['final_qty']})")
        if not (action_ok and qty_ok):
            print(f"    Expected: {expected_action} ({expected_final_qty})")

def test_organic_chicken_special_case():
    """Test organic chicken special case handling"""
    print("\n=== Testing Organic Chicken Special Cases ===")
    
    test_cases = [
        # (handwritten_qty, printed_qty, material, expected_action, expected_residual)
        (20.0, 25.0, "ORGANIC_CHICKEN_001", "UPDATE_WITH_EXCEPTION", 5.0),
        (25.0, 25.0, "ORGANIC_CHICKEN_002", "UPDATE", 0.0),
        (30.0, 25.0, "ORGANIC_CHICKEN_003", "UPDATE", 0.0)
    ]
    
    for handwritten, printed, material, expected_action, expected_residual in test_cases:
        result = _handle_organic_chicken_special_case(handwritten, printed, material)
        action_ok = result["action"] == expected_action
        residual_ok = result.get("residual_qty", 0) == expected_residual
        status = "PASS" if action_ok and residual_ok else "FAIL"
        print(f"{status} {material}: {handwritten} vs {printed} -> {result['action']}")
        if result.get("residual_qty"):
            print(f"    Residual: {result['residual_qty']} (expected {expected_residual})")

def test_inventory_weight_sync():
    """Test inventory weight sync functionality"""
    print("\n=== Testing Inventory Weight Sync ===")
    
    test_cases = [
        # (material, final_qty, uom, dry_run, expected_action)
        ("CHICKEN_001", 25.5, "LB", True, "SIMULATED"),
        ("CHICKEN_002", 20.0, "LB", False, "NOT_IMPLEMENTED"),
        ("PACKAGING_001", 100.0, "EA", True, "SKIP"),
        ("BEEF_001", 15.0, "LB", True, "SIMULATED")
    ]
    
    for material, final_qty, uom, dry_run, expected_action in test_cases:
        result = _handle_inventory_weight_sync(material, final_qty, uom, dry_run)
        action_ok = result["action"] == expected_action
        status = "PASS" if action_ok else "FAIL"
        print(f"{status} {material} ({uom}): {final_qty} -> {result['action']}")
        print(f"    Message: {result['message']}")

def create_test_data():
    """Create test data for Loop2 processing"""
    test_data = [
        {
            "to": "2610749",
            "item": "001",
            "ob": "1234567890",
            "material": "ORGANIC_CHICKEN_001",
            "picked_qty": 20.0,
            "order_qty": 25.0,
            "uom": "LB",
            "to_recreate": True
        },
        {
            "to": "2610750",
            "item": "002", 
            "ob": "1234567890",
            "material": "BEEF_001",
            "picked_qty": 15.0,
            "order_qty": 15.0,
            "uom": "LB",
            "to_recreate": True
        },
        {
            "to": "2610751",
            "item": "003",
            "ob": "1234567890", 
            "material": "PACKAGING_001",
            "picked_qty": 95.0,
            "order_qty": 100.0,
            "uom": "EA",
            "to_recreate": True
        },
        {
            "to": "2610752",
            "item": "004",
            "ob": "1234567890",
            "material": "PACKAGING_002", 
            "picked_qty": 105.0,
            "order_qty": 100.0,
            "uom": "EA",
            "to_recreate": True
        }
    ]
    
    return pd.DataFrame(test_data)

def test_loop2_processing():
    """Test the main Loop2 processing function"""
    print("\n=== Testing Loop2 Processing ===")
    
    # Create test data
    test_df = create_test_data()
    
    # Test configuration
    config = {
        "guards": {"dry_run": True},
        "warehouse_default": "SC1",
        "logging": {"run_log": "logs/test_run_log.csv"},
        "column_map": {
            "columns": {
                "to_number": "to",
                "to_item": "item", 
                "ob_number": "ob",
                "article": "material",
                "picked_qty": "picked_qty",
                "uom": "uom",
                "status_col": "status",
                "diff_col": "diff",
                "printed_qty": "order_qty"
            }
        }
    }
    
    try:
        # Test the enhanced Loop2 function
        result = run_loop2_adjust_dn(test_df, config)
        
        print(f"PASS Loop2 processing completed")
        print(f"  Total: {result['total']}")
        print(f"  Success: {result['success']}")
        print(f"  Failed: {result['failed']}")
        print(f"  Skipped: {result['skipped']}")
        print(f"  Exceptions: {result['exceptions_by_code']}")
        
        if result.get('exceptions'):
            print(f"  Exception details:")
            for exc in result['exceptions']:
                print(f"    - {exc['material']}: {exc['exception_type']} - {exc['reason']}")
        
        return True
        
    except Exception as e:
        print(f"FAIL Loop2 processing failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_loop2_enhanced_with_lt21_jump():
    """Test the enhanced Loop2 with LT21 jump functionality"""
    print("\n=== Testing Enhanced Loop2 with LT21 Jump ===")
    
    # Create test data
    test_df = create_test_data()
    
    # Test configuration
    config = {
        "guards": {"dry_run": True},
        "warehouse_default": "SC1",
        "logging": {"run_log": "logs/test_run_log.csv"},
        "column_map": {
            "columns": {
                "to_number": "to",
                "to_item": "item",
                "ob_number": "ob", 
                "article": "material",
                "picked_qty": "picked_qty",
                "uom": "uom",
                "status_col": "status",
                "diff_col": "diff",
                "printed_qty": "order_qty"
            }
        }
    }
    
    try:
        # Test the enhanced Loop2 function with LT21 jump
        result = run_loop2_enhanced_with_lt21_jump(test_df, config)
        
        print(f"PASS Enhanced Loop2 with LT21 jump completed")
        print(f"  Total: {result['total']}")
        print(f"  Success: {result['success']}")
        print(f"  Failed: {result['failed']}")
        print(f"  Skipped: {result['skipped']}")
        print(f"  Exceptions: {result['exceptions_by_code']}")
        
        if result.get('exceptions'):
            print(f"  Exception details:")
            for exc in result['exceptions']:
                print(f"    - {exc['material']}: {exc['exception_type']} - {exc['reason']}")
        
        return True
        
    except Exception as e:
        print(f"FAIL Enhanced Loop2 with LT21 jump failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests"""
    print("Enhanced Loop2 Functionality Tests")
    print("=" * 50)
    
    # Run individual function tests
    test_organic_chicken_detection()
    test_meat_material_detection()
    test_uom_rules()
    test_organic_chicken_special_case()
    test_inventory_weight_sync()
    
    # Run integration tests
    test_loop2_processing()
    test_loop2_enhanced_with_lt21_jump()
    
    print("\n" + "=" * 50)
    print("All tests completed!")

if __name__ == "__main__":
    main()
