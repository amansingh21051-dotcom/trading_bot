#!/usr/bin/env python3
"""
CLI entry point for the Simplified Trading Bot (Binance Futures Testnet).

Examples:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 50000
    python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.01 --price 49000 --stop-price 49500
"""

import argparse
import sys

from dotenv import load_dotenv

from bot.client import ClientError, build_futures_testnet_client
from bot.logging_config import get_logger
from bot.orders import OrderExecutionError, place_order
from bot.validators import ValidationError, validate_order_request

logger = get_logger(__name__)


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Place MARKET or LIMIT orders on Binance Futures Testnet (USDT-M)."
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, help="BUY or SELL")
    parser.add_argument(
        "--type", dest="order_type", required=True, help="MARKET, LIMIT, or STOP_LIMIT"
    )
    parser.add_argument("--quantity", required=True, help="Order quantity")
    parser.add_argument("--price", default=None, help="Limit price (required for LIMIT and STOP_LIMIT)")
    parser.add_argument(
        "--stop-price",
        default=None,
        help="Trigger price (required for STOP_LIMIT) — order activates once market reaches this price",
    )
    parser.add_argument(
        "--api-key", default=None, help="Binance Futures Testnet API key (overrides env var)"
    )
    parser.add_argument(
        "--api-secret", default=None, help="Binance Futures Testnet API secret (overrides env var)"
    )
    return parser.parse_args(argv)


def main(argv=None) -> int:
    load_dotenv()  # picks up .env if present, no-op otherwise
    args = parse_args(argv)

    try:
        order = validate_order_request(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        logger.error("Validation failed: %s", exc)
        print(f"Invalid input: {exc}")
        return 1

    try:
        client = build_futures_testnet_client(args.api_key, args.api_secret)
    except ClientError as exc:
        logger.error("Client setup failed: %s", exc)
        print(f"Setup error: {exc}")
        return 1

    try:
        place_order(client, order)
    except OrderExecutionError:
        # Already logged and printed inside orders.place_order.
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
