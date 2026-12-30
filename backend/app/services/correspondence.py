"""Case-specific wording for current and previously stored reports."""

from app.domain.finance import BILL, SLA, STALL, CONFLICT


def draft_for(case):
    if case.get("email"):
        return case["email"]
    # Nothing in an unmatched shipment proves the customer or carrier is at fault.
    return (
        f"Subject: Verify source records for {case['order']}\n\n"
        "Hello Operations team,\n\n"
        f"Please review the following discrepancy for order {case['order']}.\n\n"
        f"{case['detail']}\n\n"
        "Please compare the ERP export with the tracking and billing records. "
        "Confirm the correct order reference and send any corrected records before we approve a charge or contact the customer.\n\n"
        "SwiftShip Operations"
    )


def guidance(case):
    reason = case["reason"]
    policy = case.get("policy_evidence", {})
    tolerance = policy.get("tolerance_usd", "1.00")
    stall_hours = policy.get("stall_hours", 48)
    if case["type"] == BILL and case["impact"] == "0.00":
        return (
            "The applied credit brought this invoice within the permitted amount.",
            "Keep the credit note with the invoice. No further dispute is due.",
        )
    if case["type"] == BILL:
        if reason.startswith("Additional freight"):
            return (
                "This is a second freight charge for the same shipment. The entire additional bill is flagged, even if part of it would fit the contract rate.",
                "Compare both invoices and request proof of a separate shipment. If the carrier cannot substantiate it, dispute the additional charge.",
            )
        if reason.startswith("Cancelled"):
            return (
                "The ERP marks the shipment as cancelled, so the policy allows no freight fee.",
                "Check the cancellation timestamp and ask the carrier for a credit or evidence of service.",
            )
        return (
            f"After applicable credits, the invoice exceeds the agreed rate by more than the USD {tolerance} tolerance. The full excess is at risk.",
            "Verify the contract and credit entries, then send the carrier dispute draft if the difference remains.",
        )
    if case["type"] == SLA:
        return (
            "The delivery missed its promised window. The exposure uses the larger of the tier penalty and the related refund claim, so the two are not added together.",
            "Confirm the delivery scans and any refund already issued before sending the customer update.",
        )
    if case["type"] == STALL:
        return (
            f"The latest active scan is more than {stall_hours} hours old. A tracking gap does not prove the shipment is lost or establish a separate financial loss.",
            "Ask dispatch for a fresh scan and an updated arrival estimate, then update the customer.",
        )
    if reason.startswith("No ERP match"):
        return (
            "There is no matching valid ERP order. The reference may be missing or the order may have failed validation.",
            "Check quarantine and confirm the order reference with Operations before approving any related charge.",
        )
    return (
        "The source records do not establish a reliable shipment history or billing decision.",
        "Compare the original rows, correct the conflicting fields and replay the affected records.",
    )
