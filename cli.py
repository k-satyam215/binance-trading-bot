#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet trading bot.

Examples:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
    python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.01 \\
        --price 61000 --stop-price 60900
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run
"""

import argparse
import os
import sys

from dotenv import load_dotenv

load_dotenv()  # loads BINANCE_API_KEY / BINANCE_API_SECRET from a local .env file, if present

from bot.logging_config import get_logger
from bot.validators import validate_order_input, ValidationError
from bot.client import FuturesTestnetClient, MockFuturesClient, ClientError
from bot.orders import OrderManager

logger = get_logger()


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Place MARKET / LIMIT / STOP_LIMIT orders on Binance Futures Testnet (USDT-M).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"],
                         help="Order side")
    parser.add_argument("--type", dest="order_type", required=True,
                         choices=["MARKET", "LIMIT", "STOP_LIMIT", "market", "limit", "stop_limit"],
                         help="Order type")
    parser.add_argument("--quantity", required=True, type=float, help="Order quantity")
    parser.add_argument("--price", type=float, default=None,
                         help="Order price (required for LIMIT and STOP_LIMIT)")
    parser.add_argument("--stop-price", type=float, default=None,
                         help="Stop trigger price (required for STOP_LIMIT)")
    parser.add_argument("--dry-run", action="store_true",
                         help="Simulate the order locally without calling the real API "
                              "(no network calls, no real funds involved)")
    parser.add_argument("--yes", "-y", action="store_true",
                         help="Skip the confirmation prompt before submitting the order")
    return parser.parse_args(argv)


def confirm(order: dict) -> bool:
    print("\n--- Order Request Summary ---")
    print(f"  Symbol     : {order['symbol']}")
    print(f"  Side       : {order['side']}")
    print(f"  Type       : {order['order_type']}")
    print(f"  Quantity   : {order['quantity']}")
    if order.get("price") is not None:
        print(f"  Price      : {order['price']}")
    if order.get("stop_price") is not None:
        print(f"  Stop Price : {order['stop_price']}")
    print("------------------------------")

    answer = input("Submit this order? [y/N]: ").strip().lower()
    return answer == "y"


def print_response(response: dict) -> None:
    print("\n--- Order Response ---")
    print(f"  Order ID     : {response.get('orderId')}")
    print(f"  Status       : {response.get('status')}")
    print(f"  Executed Qty : {response.get('executedQty')}")
    print(f"  Avg Price    : {response.get('avgPrice', 'N/A')}")
    print("-----------------------")


def main(argv=None) -> int:
    args = parse_args(argv)

    try:
        order = validate_order_input(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        logger.error("Input validation failed: %s", exc)
        print(f"\n[FAILURE] Invalid input: {exc}")
        return 1

    if not args.yes and not confirm(order):
        print("Order cancelled by user.")
        logger.info("Order cancelled by user before submission: %s", order)
        return 0

    try:
        if args.dry_run:
            client = MockFuturesClient()
        else:
            api_key = os.environ.get("BINANCE_API_KEY")
            api_secret = os.environ.get("BINANCE_API_SECRET")
            client = FuturesTestnetClient(api_key, api_secret)

        manager = OrderManager(client)
        response = manager.place_order(order)

    except ClientError as exc:
        logger.error("Order placement failed: %s", exc)
        print(f"\n[FAILURE] {exc}")
        return 1
    except Exception as exc:  # noqa: BLE001 - final safety net so the CLI never stack-traces on the user
        logger.exception("Unexpected error while placing order")
        print(f"\n[FAILURE] Unexpected error: {exc}")
        return 1

    print_response(response)
    print(f"\n[SUCCESS] {order['order_type']} {order['side']} order for "
          f"{order['quantity']} {order['symbol']} submitted.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
