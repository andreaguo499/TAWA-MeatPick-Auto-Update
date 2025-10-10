"""
Tests for services.vl02n.parse_message_150 function
Tests parsing of available quantity from typical status bar text
"""
import pytest
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from services.vl02n import parse_message_150


class TestParseMessage150:
    """Test cases for parse_message_150 function"""
    
    def test_only_available_pattern(self):
        """Test 'Only X available' pattern"""
        test_cases = [
            ("Only 5 available", 5.0),
            ("Only 100 available", 100.0),
            ("Only 25.5 available", 25.5),
            ("Only 0 available", 0.0),
            ("Only 999.99 available", 999.99)
        ]
        
        for text, expected in test_cases:
            result = parse_message_150(text)
            assert result == expected, f"Failed for text: '{text}'"
    
    def test_number_available_pattern(self):
        """Test 'X available' pattern"""
        test_cases = [
            ("5 available", 5.0),
            ("100 available", 100.0),
            ("25.5 available", 25.5),
            ("0 available", 0.0),
            ("999.99 available", 999.99)
        ]
        
        for text, expected in test_cases:
            result = parse_message_150(text)
            assert result == expected, f"Failed for text: '{text}'"
    
    def test_available_colon_pattern(self):
        """Test 'Available: X' pattern"""
        test_cases = [
            ("Available: 5", 5.0),
            ("Available: 100", 100.0),
            ("Available: 25.5", 25.5),
            ("Available: 0", 0.0),
            ("Available: 999.99", 999.99)
        ]
        
        for text, expected in test_cases:
            result = parse_message_150(text)
            assert result == expected, f"Failed for text: '{text}'"
    
    def test_stock_colon_pattern(self):
        """Test 'Stock: X' pattern"""
        test_cases = [
            ("Stock: 5", 5.0),
            ("Stock: 100", 100.0),
            ("Stock: 25.5", 25.5),
            ("Stock: 0", 0.0),
            ("Stock: 999.99", 999.99)
        ]
        
        for text, expected in test_cases:
            result = parse_message_150(text)
            assert result == expected, f"Failed for text: '{text}'"
    
    def test_case_insensitive_matching(self):
        """Test that pattern matching is case insensitive"""
        test_cases = [
            ("ONLY 5 AVAILABLE", 5.0),
            ("only 100 available", 100.0),
            ("Available: 25.5", 25.5),
            ("STOCK: 0", 0.0)
        ]
        
        for text, expected in test_cases:
            result = parse_message_150(text)
            assert result == expected, f"Failed for text: '{text}'"
    
    def test_complex_real_world_messages(self):
        """Test complex real-world status bar messages"""
        test_cases = [
            ("MessageNumber=150: Only 25.5 pieces available in storage location SC1", 25.5),
            ("Error: Only 100 units available for material 123456", 100.0),
            ("Warning - Stock: 0 pieces remaining in warehouse", 0.0),
            ("Available: 999.99 EA in storage location", 999.99),
            ("Only 5.0 available - insufficient stock warning", 5.0)
        ]
        
        for text, expected in test_cases:
            result = parse_message_150(text)
            assert result == expected, f"Failed for text: '{text}'"
    
    def test_no_match_cases(self):
        """Test cases where no quantity should be extracted"""
        test_cases = [
            "Transfer order has been confirmed",
            "Not authorized to perform this action",
            "System error occurred",
            "No available quantity information",
            "Stock check failed",
            "Invalid material number",
            "Warehouse not found"
        ]
        
        for text in test_cases:
            result = parse_message_150(text)
            assert result is None, f"Should return None for text: '{text}', but got: {result}"
    
    def test_empty_or_none_input(self):
        """Test handling of empty or None input"""
        test_cases = ["", None]
        
        for text in test_cases:
            result = parse_message_150(text)
            assert result is None, f"Should return None for text: '{text}'"
    
    def test_invalid_number_formats(self):
        """Test handling of invalid number formats"""
        test_cases = [
            "Only abc available",
            "Available: xyz",
            "Stock: 12.34.56",
            "Only -5 available",
            "Available: 1,000,000"  # Comma separated numbers
        ]
        
        for text in test_cases:
            result = parse_message_150(text)
            assert result is None, f"Should return None for invalid format: '{text}', but got: {result}"
    
    def test_multiple_matches(self):
        """Test that first match is returned when multiple patterns match"""
        # This should match the first pattern and return 5.0
        text = "Only 5 available and stock: 10"
        result = parse_message_150(text)
        assert result == 5.0
    
    def test_decimal_precision(self):
        """Test decimal number precision"""
        test_cases = [
            ("Only 5.0 available", 5.0),
            ("Only 5.00 available", 5.0),
            ("Only 5.123 available", 5.123),
            ("Only 5.123456789 available", 5.123456789)
        ]
        
        for text, expected in test_cases:
            result = parse_message_150(text)
            assert result == expected, f"Failed for text: '{text}'"
    
    def test_whitespace_handling(self):
        """Test handling of various whitespace scenarios"""
        test_cases = [
            ("Only  5  available", 5.0),  # Multiple spaces
            ("Only\t5\tavailable", 5.0),  # Tabs
            ("Only\n5\navailable", 5.0),  # Newlines
            ("  Only 5 available  ", 5.0),  # Leading/trailing spaces
        ]
        
        for text, expected in test_cases:
            result = parse_message_150(text)
            assert result == expected, f"Failed for text: '{text}'"
