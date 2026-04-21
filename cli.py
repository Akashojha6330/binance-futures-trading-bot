"""
cli.py — Command-line entry point for the Binance Futures Testnet trading bot.

Usage examples:
  python cli.py --symbol BTCUSDT --side BUY  --type MARKET --qty 0.001
  python cli.py --symbol ETHUSDT --side SELL --type LIMIT  --qty 0.01 --price 3000
  python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --qty 0.001 --stop-price 60000
"""

import argparse
import os
import sys

from bot.client import BinanceClient, BinanceClientError
from bot.logging_config import setup_logger, LOG_FILE
from bot.orders import place_order
from bot.validators import (
    ValidationError,
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)

logger = setup_logger("cli")

# ──────────────────────────────────────────────────────────────────── #
#  Helpers                                                             #
# ──────────────────────────────────────────────────────────────────── #

def _banner():
    print("=" * 52)
    print("  Binance Futures Testnet — Trading Bot")
    print("=" * 52)


def _print_request_summary(symbol, side, order_type, quantity, price, stop_price):
    print("\n  ORDER REQUEST SUMMARY")
    print("─" * 52)
    print(f"  Symbol     : {symbol}")
    print(f"  Side       : {side}")
    print(f"  Type       : {order_type}")
    print(f"  Quantity   : {quantity}")
    if price:
        print(f"  Price      : {price}")
    if stop_price:
        print(f"  Stop Price : {stop_price}")
    print("─" * 52)


def _get_credentials() -> tuple[str, str]:
    """
    Reads API key and secret from env vars or prompts the user.
    Env vars: BINANCE_API_KEY, BINANCE_API_SECRET
    """
    api_key = os.environ.get("BINANCE_API_KEY") or input("Enter Binance API Key    : ").strip()
    api_secret = os.environ.get("BINANCE_API_SECRET") or input("Enter Binance API Secret: ").strip()

    if not api_key or not api_secret:
        print("\n[ERROR] API key and secret cannot be empty.")
        sys.exit(1)

    return api_key, api_secret


# ──────────────────────────────────────────────────────────────────── #
#  Main                                                                #
# ──────────────────────────────────────────────────────────────────── #

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet (USDT-M)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Market buy:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --qty 0.001

  Limit sell:
    python cli.py --symbol ETHUSDT --side SELL --type LIMIT --qty 0.01 --price 3000

  Stop-market sell (bonus):
    python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --qty 0.001 --stop-price 60000
        """,
    )

    parser.add_argument("--symbol",     required=True,  help="Trading pair (e.g., BTCUSDT)")
    parser.add_argument("--side",       required=True,  help="BUY or SELL")
    parser.add_argument("--type",       required=True,  dest="order_type", help="MARKET, LIMIT, or STOP_MARKET")
    parser.add_argument("--qty",        required=True,  help="Order quantity")
    parser.add_argument("--price",      required=False, default=None, help="Limit price (required for LIMIT orders)")
    parser.add_argument("--stop-price", required=False, default=None, dest="stop_price", help="Stop price (required for STOP_MARKET orders)")

    return parser


def main():
    _banner()

    parser = build_parser()
    args = parser.parse_args()

    # ── Validate inputs ──────────────────────────────────────────── #
    try:
        symbol     = validate_symbol(args.symbol)
        side       = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity   = validate_quantity(args.qty)
        price      = validate_price(args.price, order_type)
        stop_price = validate_stop_price(args.stop_price, order_type)
    except ValidationError as exc:
        print(f"\n[VALIDATION ERROR] {exc}")
        logger.error("Validation error: %s", exc)
        sys.exit(1)

    _print_request_summary(symbol, side, order_type, quantity, price, stop_price)

    # ── Credentials ──────────────────────────────────────────────── #
    api_key, api_secret = _get_credentials()

    # ── Connect & ping ───────────────────────────────────────────── #
    client = BinanceClient(api_key, api_secret)
    print("\n  Connecting to Binance Futures Testnet...")

    if not client.ping():
        print("[ERROR] Cannot reach Binance Futures Testnet. Check your network.")
        logger.error("Ping failed — testnet unreachable.")
        sys.exit(1)

    print("  ✓ Connected.\n")

    # ── Place order ──────────────────────────────────────────────── #
    try:
        result = place_order(
            client,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
        print(result.display())
        print(f"\n  ✅  SUCCESS — Order placed! (ID: {result.order_id})")

    except BinanceClientError as exc:
        print(f"\n  ❌  FAILED — {exc}")
        logger.error("Order failed: %s", exc)
        sys.exit(1)

    except Exception as exc:
        print(f"\n  ❌  UNEXPECTED ERROR — {exc}")
        logger.exception("Unexpected error during order placement.")
        sys.exit(1)

    print(f"\n  Log file: {LOG_FILE}")


if __name__ == "__main__":
    main()
