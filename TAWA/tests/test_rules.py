"""
Tests for rules.decide_initial_to_confirmation function
Covers all three branches: picked=0, picked<=order, picked>order
"""
import pytest
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from rules.decision_model import decide_initial_to_confirmation
from utils.types import Row


class TestDecideInitialToConfirmation:
    """Test cases for decide_initial_to_confirmation function"""
    
    def test_picked_zero(self):
        """Test case when picked quantity is 0"""
        row: Row = {
            "to_number": "TO123",
            "to_item": "10",
            "ob_number": "OB456",
            "order_qty": 100.0,
            "picked_qty": 0.0,
            "uom": "EA",
            "site": "SC1"
        }
        
        decision = decide_initial_to_confirmation(row)
        
        assert decision["action"] == "CONFIRM_ZERO"
        assert decision["reason"] == "picked=0"
        assert decision["to_recreate"] is False
        assert decision["actual_qty"] == 0.0
    
    def test_picked_less_than_order(self):
        """Test case when picked quantity is less than order quantity"""
        row: Row = {
            "to_number": "TO123",
            "to_item": "10",
            "ob_number": "OB456",
            "order_qty": 100.0,
            "picked_qty": 80.0,
            "uom": "EA",
            "site": "SC1"
        }
        
        decision = decide_initial_to_confirmation(row)
        
        assert decision["action"] == "CONFIRM_ACTUAL"
        assert decision["reason"] == "picked<=order"
        assert decision["to_recreate"] is False
        assert decision["actual_qty"] == 80.0
    
    def test_picked_equal_to_order(self):
        """Test case when picked quantity equals order quantity"""
        row: Row = {
            "to_number": "TO123",
            "to_item": "10",
            "ob_number": "OB456",
            "order_qty": 100.0,
            "picked_qty": 100.0,
            "uom": "EA",
            "site": "SC1"
        }
        
        decision = decide_initial_to_confirmation(row)
        
        assert decision["action"] == "CONFIRM_ACTUAL"
        assert decision["reason"] == "picked<=order"
        assert decision["to_recreate"] is False
        assert decision["actual_qty"] == 100.0
    
    def test_picked_greater_than_order(self):
        """Test case when picked quantity is greater than order quantity"""
        row: Row = {
            "to_number": "TO123",
            "to_item": "10",
            "ob_number": "OB456",
            "order_qty": 100.0,
            "picked_qty": 120.0,
            "uom": "EA",
            "site": "SC1"
        }
        
        decision = decide_initial_to_confirmation(row)
        
        assert decision["action"] == "CONFIRM_ZERO"
        assert decision["reason"] == "picked>order -> post_with_diff/to_recreate"
        assert decision["to_recreate"] is True
        assert decision["actual_qty"] == 0.0
    
    def test_picked_zero_with_string_input(self):
        """Test case when picked quantity is 0 as string"""
        row: Row = {
            "to_number": "TO123",
            "to_item": "10",
            "ob_number": "OB456",
            "order_qty": 100.0,
            "picked_qty": "0",  # String input
            "uom": "EA",
            "site": "SC1"
        }
        
        decision = decide_initial_to_confirmation(row)
        
        assert decision["action"] == "CONFIRM_ZERO"
        assert decision["reason"] == "picked=0"
        assert decision["to_recreate"] is False
        assert decision["actual_qty"] == 0.0
    
    def test_picked_none_input(self):
        """Test case when picked quantity is None"""
        row: Row = {
            "to_number": "TO123",
            "to_item": "10",
            "ob_number": "OB456",
            "order_qty": 100.0,
            "picked_qty": None,  # None input
            "uom": "EA",
            "site": "SC1"
        }
        
        decision = decide_initial_to_confirmation(row)
        
        assert decision["action"] == "CONFIRM_ZERO"
        assert decision["reason"] == "picked=0"
        assert decision["to_recreate"] is False
        assert decision["actual_qty"] == 0.0
    
    def test_edge_case_small_differences(self):
        """Test edge cases with small decimal differences"""
        # Test case: picked slightly less than order
        row: Row = {
            "to_number": "TO123",
            "to_item": "10",
            "ob_number": "OB456",
            "order_qty": 100.0,
            "picked_qty": 99.99,
            "uom": "EA",
            "site": "SC1"
        }
        
        decision = decide_initial_to_confirmation(row)
        
        assert decision["action"] == "CONFIRM_ACTUAL"
        assert decision["reason"] == "picked<=order"
        assert decision["to_recreate"] is False
        assert decision["actual_qty"] == 99.99
        
        # Test case: picked slightly more than order
        row["picked_qty"] = 100.01
        
        decision = decide_initial_to_confirmation(row)
        
        assert decision["action"] == "CONFIRM_ZERO"
        assert decision["reason"] == "picked>order -> post_with_diff/to_recreate"
        assert decision["to_recreate"] is True
        assert decision["actual_qty"] == 0.0
