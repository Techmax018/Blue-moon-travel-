"""In-process operator state shared by API and execution authorization."""

OPERATOR_STATE = {
    "mode": "paper",
    "kill_switch": False,
    "live_trading_enabled": False,
}
