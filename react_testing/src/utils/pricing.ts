import { TAX_RATE } from "../config/constants";
import { logInfo } from "../utils/logger";
import { roundCents } from "./currency";
import type { CartItem, DiscountCode, OrderSummary } from "../types/cart";
import type { MilkOption, SizeOption } from "../types/menu";

/** Price multipliers per cup size, applied to the item base price. */
const SIZE_MULTIPLIER: Record<SizeOption, number> = {
  small: 1.0,
  medium: 1.15,
  large: 1.3,
};

/** Extra charge in cents for swapping to oat milk. */
export const OAT_MILK_SURCHARGE_CENTS = 75;

/** Coupons the store currently honors. Codes are stored upper-case. */
export const AVAILABLE_COUPONS: DiscountCode[] = [
  { code: "BREW10", percentOff: 10 },
  { code: "LATTE25", percentOff: 25 },
];

/** Compute the unit price in cents for one customized menu item. */
export function calculateItemPrice(
  basePriceCents: number,
  size: SizeOption,
  milk: MilkOption
): number {
  const adjusted = basePriceCents * SIZE_MULTIPLIER[size];
  const withMilk = milk === "oat" ? adjusted + OAT_MILK_SURCHARGE_CENTS : adjusted;
  return roundCents(withMilk);
}

/** Look up a coupon by code. Matching is case-INSENSITIVE ("brew10" matches "BREW10"). */
export function findCoupon(
  code: string,
  coupons: DiscountCode[] = AVAILABLE_COUPONS
): DiscountCode | null {
  const needle = code.trim().toLowerCase();
  return coupons.find((candidate) => candidate.code.toLowerCase() === needle) ?? null;
}

/** Compute the discount amount in cents for a cart subtotal. Returns 0 when no coupon applies. */
export function applyDiscount(subtotalCents: number, code: string | null): number {
  const discount = code ? findCoupon(code) : null;
  if (!discount) {
    return 0;
  }
  return roundCents((subtotalCents * discount.percentOff) / 100);
}

/** Compute the full order summary (subtotal, discount, tax, total, item count). */
export function calculateTotals(
  items: CartItem[],
  couponCode: string | null
): OrderSummary {
  const subtotalCents = items.reduce(
    (sum, line) => sum + line.unitPriceCents * line.quantity,
    0
  );
  const discountCents = applyDiscount(subtotalCents, couponCode);
  const taxableCents = subtotalCents - discountCents;
  const taxCents = roundCents(taxableCents * TAX_RATE);
  const itemCount = items.reduce((sum, line) => sum + line.quantity, 0);
  logInfo("pricing", `totals: subtotal=${subtotalCents} tax=${taxCents}`);
  return {
    subtotalCents,
    discountCents,
    taxCents,
    totalCents: taxableCents + taxCents,
    itemCount,
  };
}