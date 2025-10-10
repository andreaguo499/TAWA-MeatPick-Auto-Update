#!/usr/bin/env python3
"""
Test script for the new VBA-aligned VL02N workflow
"""

from services.sap_session import get_session
from services.vl02n import vl02n_change_qty, update_delivery

def test_vba_workflow():
    """Test the VBA-aligned workflow with a single item"""
    
    # Test parameters - adjust these based on your test data
    vbeln = "801312985"  # Delivery note number
    posnr = "30"         # Item number
    qty = "0.3"          # New quantity
    
    print(f"Testing VBA-aligned workflow:")
    print(f"  VBELN: {vbeln}")
    print(f"  POSNR: {posnr}")
    print(f"  Qty: {qty}")
    print()
    
    try:
        # Test the direct workflow function
        print("=== Testing direct vl02n_change_qty function ===")
        session = get_session()
        vl02n_change_qty(session, vbeln, posnr, qty)
        print("✓ Direct workflow completed successfully")
        
    except Exception as e:
        print(f"✗ Direct workflow failed: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print()
    
    try:
        # Test the main update_delivery function
        print("=== Testing update_delivery function ===")
        result = update_delivery(vbeln, posnr, float(qty))
        
        if result["success"]:
            print("✓ update_delivery completed successfully")
            print(f"  Code: {result['code']}")
            print(f"  Message: {result['message']}")
            if result.get("available"):
                print(f"  Available qty: {result['available']}")
        else:
            print("✗ update_delivery failed")
            print(f"  Code: {result['code']}")
            print(f"  Message: {result['message']}")
            
    except Exception as e:
        print(f"✗ update_delivery failed with exception: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_vba_workflow()

