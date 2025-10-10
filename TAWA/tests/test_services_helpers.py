"""
Tests for services.helpers.parse_statusbar function
Covers TO_CONFIRMED, AUTH_NOT_AUTHORIZED, INSUFFICIENT_STOCK keywords
"""
import pytest
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from services.helpers import parse_statusbar


class TestParseStatusbar:
    """Test cases for parse_statusbar function"""
    
    def test_to_confirmed_keyword(self):
        """Test TO_CONFIRMED keyword detection"""
        test_cases = [
            "Transfer order has been confirmed successfully",
            "TO has been confirmed",
            "The order has been confirmed",
            "HAS BEEN CONFIRMED",
            "has been confirmed"
        ]
        
        for text in test_cases:
            result = parse_statusbar(text)
            assert result["code"] == "TO_CONFIRMED"
            assert result["severity"] == "INFO"
    
    def test_auth_not_authorized_keyword(self):
        """Test AUTH_NOT_AUTHORIZED keyword detection"""
        test_cases = [
            "User is not authorized to perform this action",
            "Unauthorized access denied",
            "S#077: Authorization check failed",
            "S077: Not authorized",
            "Authorization error occurred",
            "Permission denied for this operation",
            "Access denied to resource"
        ]
        
        for text in test_cases:
            result = parse_statusbar(text)
            assert result["code"] == "AUTH_NOT_AUTHORIZED"
            assert result["severity"] == "HIGH"
    
    def test_insufficient_stock_keyword(self):
        """Test INSUFFICIENT_STOCK keyword detection"""
        test_cases = [
            "Only 5 available in stock",
            "Only 100.5 available",
            "MessageNumber=150: Insufficient stock",
            "MESSAGENUMBER=150",
            "only 0 available",
            "Only 999.99 available in warehouse"
        ]
        
        for text in test_cases:
            result = parse_statusbar(text)
            assert result["code"] == "INSUFFICIENT_STOCK"
            assert result["severity"] == "HIGH"
    
    def test_empty_or_none_input(self):
        """Test handling of empty or None input"""
        test_cases = ["", None]
        
        for text in test_cases:
            result = parse_statusbar(text)
            assert result["code"] == "UNKNOWN"
            assert result["severity"] == "UNKNOWN"
    
    def test_case_insensitive_matching(self):
        """Test that keyword matching is case insensitive"""
        # Test TO_CONFIRMED
        result = parse_statusbar("HAS BEEN CONFIRMED")
        assert result["code"] == "TO_CONFIRMED"
        
        # Test AUTH_NOT_AUTHORIZED
        result = parse_statusbar("NOT AUTHORIZED")
        assert result["code"] == "AUTH_NOT_AUTHORIZED"
        
        # Test INSUFFICIENT_STOCK
        result = parse_statusbar("ONLY 10 AVAILABLE")
        assert result["code"] == "INSUFFICIENT_STOCK"
    
    def test_other_status_codes(self):
        """Test other status codes to ensure they work correctly"""
        # TO_NOT_FOUND
        result = parse_statusbar("Transfer order not found")
        assert result["code"] == "TO_NOT_FOUND"
        assert result["severity"] == "HIGH"
        
        # MATERIAL_NOT_FOUND
        result = parse_statusbar("Material not found")
        assert result["code"] == "MATERIAL_NOT_FOUND"
        assert result["severity"] == "HIGH"
        
        # WAREHOUSE_NOT_FOUND
        result = parse_statusbar("Warehouse not found")
        assert result["code"] == "WAREHOUSE_NOT_FOUND"
        assert result["severity"] == "HIGH"
        
        # QUANTITY_ERROR
        result = parse_statusbar("Quantity exceeds available")
        assert result["code"] == "QUANTITY_ERROR"
        assert result["severity"] == "HIGH"
        
        # SYSTEM_ERROR
        result = parse_statusbar("System error occurred")
        assert result["code"] == "SYSTEM_ERROR"
        assert result["severity"] == "HIGH"
        
        # WARNING
        result = parse_statusbar("Warning: Check data")
        assert result["code"] == "WARNING"
        assert result["severity"] == "MEDIUM"
        
        # SUCCESS
        result = parse_statusbar("Operation completed successfully")
        assert result["code"] == "SUCCESS"
        assert result["severity"] == "INFO"
    
    def test_priority_ordering(self):
        """Test that higher priority keywords are matched first"""
        # AUTH_NOT_AUTHORIZED should take precedence over other keywords
        result = parse_statusbar("Not authorized - material not found")
        assert result["code"] == "AUTH_NOT_AUTHORIZED"
        
        # INSUFFICIENT_STOCK should take precedence over generic errors
        result = parse_statusbar("Only 5 available - system error")
        assert result["code"] == "INSUFFICIENT_STOCK"
    
    def test_complex_status_messages(self):
        """Test complex real-world status messages"""
        # Complex TO confirmation message
        result = parse_statusbar("Transfer order 123456 has been confirmed successfully")
        assert result["code"] == "TO_CONFIRMED"
        
        # Complex authorization error
        result = parse_statusbar("S#077: User not authorized to access LT11 transaction")
        assert result["code"] == "AUTH_NOT_AUTHORIZED"
        
        # Complex insufficient stock message
        result = parse_statusbar("MessageNumber=150: Only 25.5 pieces available in storage location")
        assert result["code"] == "INSUFFICIENT_STOCK"
