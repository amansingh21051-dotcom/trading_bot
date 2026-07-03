"""
Thin wrapper around python-binance's Client, pinned to the Binance Futures
Testnet (USDT-M). Keeping this as its own layer means orders.py never has
to know how credentials are loaded or how the SDK is configured.
"""

import os

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceOrderException
from requests.exceptions import RequestException

from bot.logging_config import get_logger

logger = get_logger(__name__)

FUTURES_TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class ClientError(Exception):
    """Raised when the Binance client cannot be created or reached."""


def build_futures_testnet_client(api_key: str = None, api_secret: str = None) -> Client:
    """
    Build a python-binance Client configured for the Futures Testnet.

    Credentials are taken from the arguments if provided, otherwise from
    the BINANCE_TESTNET_API_KEY / BINANCE_TESTNET_API_SECRET environment
    variables (see .env.example).
    """
    api_key = api_key or os.getenv("BINANCE_TESTNET_API_KEY")
    api_secret = api_secret or os.getenv("BINANCE_TESTNET_API_SECRET")

    if not api_key or not api_secret:
        raise ClientError(
            "Missing API credentials. Set BINANCE_TESTNET_API_KEY and "
            "BINANCE_TESTNET_API_SECRET (env vars or a .env file), or pass "
            "--api-key / --api-secret on the command line."
        )

    try:
        client = Client(api_key, api_secret, testnet=True)
        # python-binance's own testnet flag targets the SPOT testnet host;
        # the Futures (USDT-M) testnet needs its own base URL, set explicitly
        # as required by the task spec.
        client.FUTURES_URL = FUTURES_TESTNET_BASE_URL + "/fapi"
        logger.debug("Binance Futures Testnet client created (base_url=%s)", client.FUTURES_URL)
        return client
    except (BinanceAPIException, BinanceOrderException, RequestException) as exc:
        logger.error("Failed to create Binance client: %s", exc)
        raise ClientError(f"Could not initialize Binance client: {exc}") from exc
