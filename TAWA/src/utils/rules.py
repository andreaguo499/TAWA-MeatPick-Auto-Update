from utils.types import Row, Decision

def decide_initial_to_confirmation(r: Row) -> Decision:
    """
    Determine TO confirmation strategy based on order quantity and picked quantity
    
    Args:
        r: Row data containing order_qty and picked_qty
        
    Returns:
        Decision: Decision result
    """
    picked = float(r.get("picked_qty", 0) or 0)
    order  = float(r.get("order_qty", 0) or 0)

    # Following VBA script decision logic:
    # 1) ordered = picked → POST (normal confirmation, no difference indicator)
    # 2) ordered > picked → POSTWITHDIF (difference confirmation, set difference indicator)
    # 3) ordered < picked → TORECREATE (0 confirmation, set difference indicator)
    if order == picked:
        return Decision(
            action="CONFIRM_POST",
            reason="ordered=picked",
            to_recreate=False,
            actual_qty=order  # Use ordered quantity
        )
    elif order > picked:
        return Decision(
            action="CONFIRM_POSTWITHDIF",
            reason="ordered>picked",
            to_recreate=False,
            actual_qty=picked  # Use picked quantity
        )
    else:  # order < picked
        return Decision(
            action="CONFIRM_TORECREATE",
            reason="ordered<picked -> to_recreate=true",
            to_recreate=True,
            actual_qty=0.0
        )

def should_retry(result_code: str) -> bool:
    """Check if the result code indicates a retryable error"""
    retryable_codes = ["UI_CONTROL_NOT_FOUND", "TIMEOUT_OR_NETWORK"]
    return result_code in retryable_codes

def is_authorization_error(result_code: str) -> bool:
    """Check if the result code indicates an authorization error"""
    return result_code == "AUTH_NOT_AUTHORIZED"
