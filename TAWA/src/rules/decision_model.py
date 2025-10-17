from src.utils.types import Row, Decision

# Standard signal enumeration for statistics and idempotency
SIGNAL_ENUM = {
    1: "POST",           # Picked = Ordered
    2: "POSTWITHDIF",    # Picked > Ordered  
    3: "TORECREATE"      # Picked = 0 or Picked < Ordered
}

def decide_initial_to_confirmation(r: Row) -> Decision:
    picked = r.get("picked_qty", 0) or 0
    order  = r.get("order_qty", 0) or 0

    # 正确的业务逻辑（根据用户需求）:
    # 1) picked = ordered → POST (正常确认，数量一致)
    # 2) picked < ordered → POSTWITHDIF (短拣，带差异标记)
    # 3) picked > ordered → TORECREATE (超拣，用0确认并标记 TO RECREATE)
    # 4) picked = 0 → TORECREATE (零拣，退回库存)
    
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
            reason="picked=ordered -> normal_confirmation",
            to_recreate=False,
            actual_qty=order  # 正常确认订单数量
        )
    elif picked < order:
        # 短拣：picked < ordered，带差异确认
        return Decision(
            action="CONFIRM_POSTWITHDIF",
            reason="picked<ordered -> short_pick_with_difference",
            to_recreate=False,
            actual_qty=picked  # 确认实际拣货数量
        )
    else:  # picked > order
        # 超拣：picked > ordered，先用实际picked数量确认，然后标记需要重建TO
        return Decision(
            action="CONFIRM_TORECREATE",
            reason="picked>ordered -> confirm_with_picked_then_recreate",
            to_recreate=True,
            actual_qty=picked  # 用实际picked数量确认，不是0
        )
