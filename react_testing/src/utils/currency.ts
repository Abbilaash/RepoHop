/** Round a fractional cent amount to whole cents (banker-free simple rounding). */
export function roundCents(amount: number): number {
  return Math.round(amount);
}

/** Format an integer cent amount as a localized currency string, e.g. 475 -> "$4.75". */
export function formatPrice(cents: number, currency: string = "USD"): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
  }).format(cents / 100);
}