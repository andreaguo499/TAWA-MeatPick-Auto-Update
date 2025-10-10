import unittest
import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

class TestServices(unittest.TestCase):
    """Test services module functionality"""
    
    def test_sap_fake_session(self):
        """Test fake SAP session"""
        try:
            from services.sap_fake import get_fake_session, FakeSession, FakeControl
            
            session = get_fake_session()
            self.assertIsInstance(session, FakeSession)
            
            # Test fake control
            control = session.FindById("wnd[0]/usr/txtTEST")
            self.assertIsInstance(control, FakeControl)
            
            # Test properties
            control.text = "test"
            self.assertEqual(control.text, "test")
            
            print("✓ Fake SAP session working correctly")
        except Exception as e:
            self.fail(f"Failed to test fake SAP session: {e}")
    
    def test_lt11_functions(self):
        """Test LT11 service functions"""
        try:
            from services import lt11
            
            # Test function signatures
            self.assertTrue(callable(lt11.confirm_post))
            self.assertTrue(callable(lt11.confirm_postwithdif))
            self.assertTrue(callable(lt11.confirm_torecreate))
            
            print("✓ LT11 service functions available")
        except Exception as e:
            self.fail(f"Failed to test LT11 functions: {e}")
    
    def test_other_services(self):
        """Test other service functions"""
        try:
            from services import lt21, vl02n, lt03, lt23
            
            # Test function signatures
            self.assertTrue(callable(lt21.get_dn_item_by_to))
            self.assertTrue(callable(vl02n.update_delivery))
            self.assertTrue(callable(lt03.create_to_by_dn))
            self.assertTrue(callable(lt23.list_open_to_by_dn))
            
            print("✓ All service functions available")
        except Exception as e:
            self.fail(f"Failed to test service functions: {e}")

class TestUtils(unittest.TestCase):
    """Test utils module functionality"""
    
    def test_io_excel(self):
        """Test Excel I/O functions"""
        try:
            from utils.io_excel import load_yaml, format_timestamp
            
            # Test YAML loading
            config = load_yaml("config/config.yml")
            self.assertIsInstance(config, dict)
            
            # Test timestamp formatting
            timestamp = format_timestamp()
            self.assertIsInstance(timestamp, str)
            self.assertIn("2025", timestamp)  # Should contain current year
            
            print("✓ I/O functions working correctly")
        except Exception as e:
            self.fail(f"Failed to test I/O functions: {e}")
    
    def test_rules(self):
        """Test business rules"""
        try:
            from utils.rules import decide_initial_to_confirmation, should_retry, is_authorization_error
            
            # Test decision logic
            row = {
                "order_qty": 100.0,
                "picked_qty": 100.0
            }
            decision = decide_initial_to_confirmation(row)
            self.assertEqual(decision["action"], "CONFIRM_POST")
            
            # Test retry logic
            self.assertTrue(should_retry("UI_CONTROL_NOT_FOUND"))
            self.assertFalse(should_retry("SUCCESS"))
            
            # Test authorization check
            self.assertTrue(is_authorization_error("AUTH_NOT_AUTHORIZED"))
            self.assertFalse(is_authorization_error("SUCCESS"))
            
            print("✓ Business rules working correctly")
        except Exception as e:
            self.fail(f"Failed to test business rules: {e}")

if __name__ == "__main__":
    print("Running TAWA Unit Tests...")
    print("=" * 50)
    
    # Run tests
    unittest.main(verbosity=2)
    
    print("=" * 50)
    print("Unit tests completed!")
