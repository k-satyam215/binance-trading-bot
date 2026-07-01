"""
Order construction and placement logic, decoupled from both the CLI and the
raw Binance client so it can be tested/reused independently.
"""

from bot.logging_config import get_logger

logger = get_logger()


class OrderManager:
    def __init__(self, client):
        self._client = client

    def build_request(self, order: dict) -> dict:
        """Turn normalized/validated order input into a Binance API request payload."""
        request = {
            "symbol": order["symbol"],
            "side": order["side"],
            "quantity": order["quantity"],
        }

        order_type = order["order_type"]
        if order_type == "MARKET":
            request["type"] = "MARKET"
        elif order_type == "LIMIT":
            request["type"] = "LIMIT"
            request["price"] = order["price"]
            request["timeInForce"] = "GTC"
        elif order_type == "STOP_LIMIT":
            # Bonus: third order type
            request["type"] = "STOP"
            request["price"] = order["price"]
            request["stopPrice"] = order["stop_price"]
            request["timeInForce"] = "GTC"
        else:
            raise ValueError(f"Unsupported order type: {order_type}")

        return request

    def place_order(self, order: dict) -> dict:
        """Build the request, log the summary, submit it, and return the response."""
        request = self.build_request(order)

        logger.info(
            "Order request summary -> symbol=%s side=%s type=%s qty=%s price=%s stop_price=%s",
            order["symbol"], order["side"], order["order_type"],
            order["quantity"], order.get("price"), order.get("stop_price"),
        )

        response = self._client.create_order(**request)
        return response
