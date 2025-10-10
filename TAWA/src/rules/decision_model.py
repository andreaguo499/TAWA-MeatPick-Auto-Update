from utils.types import Row, Decision

# Standard signal enumeration for statistics and idempotency
SIGNAL_ENUM = {
    1: "POST",           # Picked = Ordered
    2: "POSTWITHDIF",    # Picked > Ordered  
    3: "TORECREATE"      # Picked = 0 or Picked < Ordered
}

def decide_initial_to_confirmation(r: Row) -> Decision:
    picked = r.get("picked_qty", 0) or 0
    order  = r.get("order_qty", 0) or 0

    # FRD decision logic:
    # 1) picked = 0 → TORECREATE (回零并打差异标记，返回库存)
    # 2) picked = ordered → POST (按订单量确认)
    # 3) picked > ordered → POSTWITHDIF (按Picked确认+差异)
    # 4) picked < ordered → TORECREATE (回零确认，待后续重建TO)
    if picked == 0:
        return Decision(
            action="CONFIRM_TORECREATE",
            reason="picked=0 -> return_to_stock",
            to_recreate=True,
            actual_qty=0
        )
    elif picked == order:
        return Decision(
            action="CONFIRM_POST",
            reason="picked=ordered",
            to_recreate=False,
            actual_qty=order  # Use ordered quantity
        )
    elif picked > order:
        return Decision(
            action="CONFIRM_POSTWITHDIF",
            reason="picked>ordered",
            to_recreate=False,
            actual_qty=picked  # Use picked quantity
        )
    else:  # picked < order
        return Decision(
            action="CONFIRM_TORECREATE",
            reason="picked<ordered -> to_recreate=true",
            to_recreate=True,
            actual_qty=0
        )
