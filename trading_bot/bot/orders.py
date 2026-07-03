"""
Order placement logic: turns a validated order request into a call against
the Binance Futures Testnet API, logging the request and response (or
error) at every step.
"""

from binance.exceptions import BinanceAPIException, BinanceOrderException
from requests.exceptions import RequestException

from bot.logging_config import get_logger

logger = get_logger(__name__)


class OrderExecutionError(Exception):
    """Raised when an order could not be placed, wrapping the root cause."""


def _build_order_kwargs(order: dict) -> dict:
    """Translate our internal order dict into futures_create_order kwargs."""
    kwargs = {
        "symbol": order["symbol"],
        "side": order["side"],
        "quantity": order["quantity"],
    }

    if order["order_type"] == "LIMIT":
        kwargs["type"] = "LIMIT"
        kwargs["price"] = order["price"]
        kwargs["timeInForce"] = "GTC"  # Good-Til-Cancelled, standard default for LIMIT

    elif order["order_type"] == "STOP_LIMIT":
        # Binance Futures calls this order type "STOP": it triggers a LIMIT
        # order once the mark price crosses stopPrice.
        kwargs["type"] = "STOP"
        kwargs["price"] = order["price"]
        kwargs["stopPrice"] = order["stop_price"]
        kwargs["timeInForce"] = "GTC"

    else:  # MARKET
        kwargs["type"] = "MARKET"

    return kwargs


def place_order(client, order: dict) -> dict:
    """
    Place a MARKET or LIMIT order on Binance Futures Testnet.

    `order` must already be the normalized dict returned by
    validators.validate_order_request().

    Returns the raw response dict from Binance on success.
    Raises OrderExecutionError on any failure (API error, order rejection,
    or network failure).
    """
    kwargs = _build_order_kwargs(order)

    logger.info("Order request: %s", kwargs)
    print("\n--- Order Request Summary ---")
    for key, value in kwargs.items():
        print(f"{key:12}: {value}")

    try:
        response = client.futures_create_order(**kwargs)
        logger.info("Order response: %s", response)

        print("\n--- Order Response ---")
        print(f"orderId      : {response.get('orderId')}")
        print(f"status       : {response.get('status')}")
        print(f"executedQty  : {response.get('executedQty')}")
        print(f"avgPrice     : {response.get('avgPrice', 'N/A')}")
        print("\nSUCCESS: order placed on Binance Futures Testnet.\n")

        return response

    except BinanceOrderException as exc:
        logger.error("Order rejected by Binance: %s", exc)
        print(f"\nFAILURE: order rejected — {exc}\n")
        raise OrderExecutionError(str(exc)) from exc

    except BinanceAPIException as exc:
        logger.error("Binance API error: %s", exc)
        print(f"\nFAILURE: API error — {exc}\n")
        raise OrderExecutionError(str(exc)) from exc

    except RequestException as exc:
        logger.error("Network error while contacting Binance: %s", exc)
        print(f"\nFAILURE: network error — {exc}\n")
        raise OrderExecutionError(str(exc)) from exc

    except Exception as exc:  # last-resort safety net, still logged
        logger.exception("Unexpected error while placing order")
        print(f"\nFAILURE: unexpected error — {exc}\n")
        raise OrderExecutionError(str(exc)) from exc
