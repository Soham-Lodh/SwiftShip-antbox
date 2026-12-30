export function searchCases(rows, query) {
  const terms = query.toLowerCase().trim().split(/\s+/).filter(Boolean);
  if (!terms.length) return rows;
  return rows.filter((x) => {
    const text = [
      x.order,
      x.shipment,
      x.customer,
      x.carrier,
      x.tier,
      x.type,
      x.invoice,
      x.payment,
      x.state,
      x.detail,
      x.action,
      x.id,
      x.email,
      x.impact,
    ]
      .join(" ")
      .toLowerCase();
    return terms.every((term) => text.includes(term));
  });
}
