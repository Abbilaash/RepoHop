import type { MenuItem, MilkOption, SizeOption } from "./menu";

/** One line in the shopping cart: an item plus its customization. */
export interface CartItem {
  lineId: string;
  item: MenuItem;
  size: SizeOption;
  milk: MilkOption;
  quantity: number;
  unitPriceCents: number;
}

/** A promotional discount code with a percentage off. */
export interface DiscountCode {
  code: string;
  percentOff: number;
}

/** Computed money breakdown for the cart / checkout. */
export interface OrderSummary {
  subtotalCents: number;
  discountCents: number;
  taxCents: number;
  totalCents: number;
  itemCount: number;
}