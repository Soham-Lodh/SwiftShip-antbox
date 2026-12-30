from pathlib import Path
from decimal import Decimal
import json

POLICY = json.loads(Path(__file__).with_name("policy.json").read_text())


def rules(carrier, policy=POLICY):
    scoped = policy["carrier_overrides"].get(carrier, {})
    result = {
        **policy,
        **scoped,
        "penalty": {**policy["penalty"], **scoped.get("penalty", {})},
    }
    if (
        not result["version"]
        or result["stall_hours"] <= 0
        or Decimal(result["tolerance"]) < 0
        or any(not 0 <= Decimal(v) <= 1 for v in result["penalty"].values())
    ):
        raise ValueError("Invalid financial policy")
    return result


for carrier in ["", *POLICY["carrier_overrides"]]:
    rules(carrier)
if (
    any(Decimal(rate) <= 0 for rate in POLICY["fx"].values())
    or Decimal(POLICY["fx"]["USD"]) != 1
):
    raise ValueError("Invalid FX rates")
