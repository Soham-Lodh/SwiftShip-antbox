"""Pure what-if analysis service used by the dashboard API."""

from app.domain.ledger import simulate


def estimate_savings(cases, *, billing=0, sla=0, orphan=0):
    """Return a Decimal-safe savings estimate from already verified cases.

    The service deliberately accepts reconciled cases rather than raw request
    data, so the API cannot turn a client-provided amount into a financial fact.
    """
    return simulate(cases, billing=billing, sla=sla, orphan=orphan)
