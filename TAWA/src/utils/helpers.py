import time
import re
from typing import Dict, Any, Optional
from datetime import datetime

def parse_statusbar(status_text: str) -> Dict[str, Any]:
    """
    Parse SAP status bar text and extract error code and severity level
    
    Args:
        status_text: SAP status bar text
        
    Returns:
        dict: Dictionary containing parse results
    """
    if not status_text:
        return {"severity": "INFO", "code": "UNKNOWN", "message": status_text}
    
    # Convert to uppercase for matching
    status_upper = status_text.upper()
    
    # Check for critical errors
    if any(keyword in status_upper for keyword in ["ERROR", "NOT AUTHORIZED", "S#077"]):
        return {
            "severity": "HIGH",
            "code": "AUTH_NOT_AUTHORIZED" if "NOT AUTHORIZED" in status_upper or "S#077" in status_upper else "SYSTEM_ERROR",
            "message": status_text
        }
    
    # Check for warnings
    if any(keyword in status_upper for keyword in ["WARNING", "WARN"]):
        return {
            "severity": "WARNING",
            "code": "WARNING",
            "message": status_text
        }
    
    # Check for success messages
    if any(keyword in status_upper for keyword in ["SUCCESS", "COMPLETED", "CONFIRMED"]):
        return {
            "severity": "INFO",
            "code": "TO_CONFIRMED",
            "message": status_text
        }
    
    # Default case
    return {
        "severity": "INFO",
        "code": "UNKNOWN",
        "message": status_text
    }

def execute_with_retry(func, max_retries: int = 3, **kwargs):
    """
    Execute a function with retry logic for specific error codes
    
    Args:
        func: Function to execute
        max_retries: Maximum number of retries (default: 3)
        **kwargs: Arguments to pass to the function
        
    Returns:
        Result from function execution
    """
    from utils.rules import should_retry
    
    retry_delays = [1, 2, 4]  # 1s, 2s, 4s delays
    
    for attempt in range(max_retries + 1):
        try:
            start_time = time.time()
            result = func(**kwargs)
            duration_ms = int((time.time() - start_time) * 1000)
            
            # Add execution time
            result["duration_ms"] = duration_ms
            
            # If result is successful or not retryable, return immediately
            if result.get("success", False) or not should_retry(result.get("code", "")):
                if attempt > 0:
                    print(f"[SUCCESS] Operation succeeded after {attempt} retries")
                result["retry_count"] = attempt
                return result
            
            # If this is the last attempt, return the result
            if attempt == max_retries:
                print(f"[FAILED] Operation failed after {max_retries} retries")
                result["retry_count"] = attempt
                return result
            
            # Wait before retrying
            delay = retry_delays[min(attempt, len(retry_delays) - 1)]
            print(f"[RETRY] Attempt {attempt + 1} failed with code '{result.get('code', '')}', retrying in {delay}s...")
            time.sleep(delay)
            
        except Exception as e:
            if attempt == max_retries:
                print(f"[ERROR] Operation failed after {max_retries} retries with exception: {e}")
                return {
                    "success": False,
                    "message": f"Exception after {max_retries} retries: {str(e)}",
                    "code": "SYSTEM_ERROR",
                    "severity": "HIGH",
                    "retry_count": attempt,
                    "duration_ms": 0
                }
            
            delay = retry_delays[min(attempt, len(retry_delays) - 1)]
            print(f"[RETRY] Attempt {attempt + 1} failed with exception: {e}, retrying in {delay}s...")
            time.sleep(delay)

def norm_num(x):
    """
    Normalize number format, preserving original data format
    Example: 2611950 -> "2611950", 1 -> "1", 1.5 -> "1.5"
    Does not change original data format, just ensures conversion to string
    """
    try:
        # If integer, convert directly to string
        if isinstance(x, int):
            return str(x)
        # If float, check if it's an integer
        elif isinstance(x, float):
            if x.is_integer():
                return str(int(x))
            else:
                return str(x)
        # Other cases, convert directly to string
        else:
            return str(x).strip()
    except Exception:
        return str(x).strip()

def format_duration_ms(duration_ms: int) -> str:
    """Format duration in milliseconds to human readable string"""
    if duration_ms < 1000:
        return f"{duration_ms}ms"
    elif duration_ms < 60000:
        return f"{duration_ms/1000:.1f}s"
    else:
        minutes = int(duration_ms / 60000)
        seconds = (duration_ms % 60000) / 1000
        return f"{minutes}m{seconds:.1f}s"
