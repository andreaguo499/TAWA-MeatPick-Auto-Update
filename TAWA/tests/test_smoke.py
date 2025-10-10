import unittest
import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

class TestTAWAModules(unittest.TestCase):
    """Basic smoke tests for TAWA modules"""
    
    def test_imports(self):
        """Test that all modules can be imported"""
        try:
            from utils import types, io_excel, rules, helpers
            from services import sap_session, lt11, lt21, vl02n, lt03, lt23, sap_fake
            from orchestrators import main, loop1_confirm, loop2_adjust_dn, loop3_create_confirm_to
            from reports import build_exception_report, build_plan
            print("✓ All modules imported successfully")
        except ImportError as e:
            self.fail(f"Failed to import modules: {e}")
    
    def test_config_loading(self):
        """Test configuration loading"""
        try:
            from utils.io_excel import load_yaml
            config = load_yaml("config/config.yml")
            self.assertIsInstance(config, dict)
            self.assertIn("env", config)
            self.assertIn("warehouse_default", config)
            print("✓ Configuration loaded successfully")
        except Exception as e:
            self.fail(f"Failed to load configuration: {e}")
    
    def test_column_mapping(self):
        """Test column mapping loading"""
        try:
            from utils.io_excel import load_yaml
            colmap = load_yaml("config/column_map.yml")
            self.assertIsInstance(colmap, dict)
            self.assertIn("columns", colmap)
            print("✓ Column mapping loaded successfully")
        except Exception as e:
            self.fail(f"Failed to load column mapping: {e}")
    
    def test_types(self):
        """Test type definitions"""
        try:
            from utils.types import Row, Decision, Result, ErrorCode, Severity, Action
            from utils.rules import decide_initial_to_confirmation
            
            # Test Row type
            row = Row(
                to_number="123456",
                to_item="10",
                ob_number="987654321",
                order_qty=100.0,
                picked_qty=100.0,
                uom="EA",
                site="SITE1",
                material="MAT001"
            )
            self.assertEqual(row["to_number"], "123456")
            
            # Test Decision type
            decision = decide_initial_to_confirmation(row)
            self.assertIn("action", decision)
            self.assertIn("reason", decision)
            self.assertIn("to_recreate", decision)
            self.assertIn("actual_qty", decision)
            
            print("✓ Types and rules working correctly")
        except Exception as e:
            self.fail(f"Failed to test types: {e}")
    
    def test_dry_run_simulation(self):
        """Test dry-run simulation"""
        try:
            from services.sap_fake import simulate_dry_run_result
            
            row = {
                "to_number": "2611950",
                "to_item": "10",
                "order_qty": 100.0,
                "picked_qty": 100.0
            }
            decision = {
                "action": "CONFIRM_POST",
                "actual_qty": 100.0
            }
            
            result = simulate_dry_run_result(row, decision, "SC1")
            self.assertIn("success", result)
            self.assertIn("code", result)
            self.assertIn("message", result)
            self.assertIn("severity", result)
            
            print("✓ Dry-run simulation working correctly")
        except Exception as e:
            self.fail(f"Failed to test dry-run simulation: {e}")
    
    def test_helpers(self):
        """Test helper functions"""
        try:
            from utils.helpers import norm_num, parse_statusbar, format_duration_ms
            
            # Test norm_num
            self.assertEqual(norm_num(123), "123")
            self.assertEqual(norm_num(123.0), "123")
            self.assertEqual(norm_num(123.5), "123.5")
            
            # Test parse_statusbar
            parsed = parse_statusbar("Success message")
            self.assertIn("severity", parsed)
            self.assertIn("code", parsed)
            
            # Test format_duration_ms
            self.assertEqual(format_duration_ms(500), "500ms")
            self.assertEqual(format_duration_ms(1500), "1.5s")
            
            print("✓ Helper functions working correctly")
        except Exception as e:
            self.fail(f"Failed to test helpers: {e}")

class TestCLI(unittest.TestCase):
    """Test CLI functionality"""
    
    def test_cli_help(self):
        """Test CLI help output"""
        try:
            import subprocess
            result = subprocess.run([
                sys.executable, "-m", "orchestrators.main", "--help"
            ], capture_output=True, text=True, timeout=10)
            
            self.assertIn("TAWA Orchestrator", result.stdout)
            self.assertIn("--env", result.stdout)
            self.assertIn("--dry-run", result.stdout)
            self.assertIn("--input", result.stdout)
            self.assertIn("--run", result.stdout)
            
            print("✓ CLI help working correctly")
        except Exception as e:
            self.fail(f"Failed to test CLI help: {e}")

if __name__ == "__main__":
    print("Running TAWA Smoke Tests...")
    print("=" * 50)
    
    # Run tests
    unittest.main(verbosity=2)
    
    print("=" * 50)
    print("Smoke tests completed!")
