"""
orders.py — Order placement logic (wraps BinanceClient).
Builds order params, calls the client, and returns structured results.
"""

from typing import Any, Dict, Optional

from bot.client import BinanceClient, BinanceClientError
from bot.logging_config import setup_logger

logger = setup_logger("orders")


class OrderResult:
    """Structured wrapper around a Binance order response."""

    def __init__(self, raw: Dict[str, Any]):
        self.raw = raw
        self.order_id: int = raw.get("orderId", 0)
        self.symbol: str = raw.get("symbol", "")
        self.side: str = raw.get("side", "")
        self.order_type: str = raw.get("type", "")
        self.status: str = raw.get("status", "")
        self.price: str = raw.get("price", "0")
        self.stop_price: str = raw.get("stopPrice", "0")
        self.orig_qty: str = raw.get("origQty", "0")
        self.executed_qty: str = raw.get("executedQty", "0")
        self.avg_price: str = raw.get("avgPrice", "0")
        self.time_in_force: str = raw.get("timeInForce", "")
        self.update_time: int = raw.get("updateTime", 0)

    def display(self) -> str:
        lines = [
            "─" * 52,
            f"  ORDER RESPONSE",
            "─" * 52,
            f"  Order ID     : {self.order_id}",
            f"  Symbol       : {self.symbol}",
            f"  Side         : {self.side}",
            f"  Type         : {self.order_type}",
            f"  Status       : {self.status}",
            f"  Orig Qty     : {self.orig_qty}",
            f"  Executed Qty : {self.executed_qty}",
            f"  Avg Price    : {self.avg_price}",
        ]
        if self.price and self.price != "0":
            lines.append(f"  Limit Price  : {self.price}")
        if self.stop_price and self.stop_price != "0":
            lines.append(f"  Stop Price   : {self.stop_price}")
        if self.time_in_force:
            lines.append(f"  Time in Force: {self.time_in_force}")
        lines.append("─" * 52)
        return "\n".join(lines)


def _build_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
) -> Dict[str, Any]:
    params: Dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": quantity,
    }

    if order_type == "LIMIT":
        if price is None:
            raise ValueError("price is required for LIMIT orders.")
        params["price"] = price
        params["timeInForce"] = "GTC"

    elif order_type == "STOP_MARKET":
        if stop_price is None:
            raise ValueError("stop_price is required for STOP_MARKET orders.")
        params["stopPrice"] = stop_price

    return params


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
) -> OrderResult:
    """
    Build and place an order. Returns an OrderResult on success.
    Raises BinanceClientError on API failure.
    """
    params = _build_params(symbol, side, order_type, quantity, price, stop_price)

    logger.info(
        "Placing %s %s order | symbol=%s qty=%s price=%s stop=%s",
        side, order_type, symbol, quantity, price, stop_price,
    )
    logger.debug("Order params: %s", params)

    raw = client.place_order(**params)
    result = OrderResult(raw)

    logger.info(
        "Order placed successfully | orderId=%s status=%s executedQty=%s avgPrice=%s",
        result.order_id, result.status, result.executed_qty, result.avg_price,
    )
    return result
