import { describe, expect, it } from "vitest";
import {
  applyDiscount,
  calculateItemPrice,
  calculateTotals,
  findCoupon,
} from "../src/utils/pricing";
import type { CartItem } from "../src/types/cart";
import { MENU_ITEMS } from "../src/data/menuData";

const latte = MENU_ITEMS.find((item) => item.id === "latte")!;

describe("calculateItemPrice", () => {
  it("applies the small size multiplier unchanged", () => {
    expect(calculateItemPrice(400, "small", "whole")).toBe(400);
  });

  it("applies the large size multiplier rounded to cents", () => {
    expect(calculateItemPrice(425, "large", "whole")).toBe(553);
  });

  it("adds the oat milk surcharge on top of the size multiplier", () => {
    expect(calculateItemPrice(425, "medium", "oat")).toBe(564);
    expect(calculateItemPrice(425, "medium", "almond")).toBe(489);
  });
});

describe("findCoupon / applyDiscount", () => {
  it("finds an exact coupon code", () => {
    expect(findCoupon("BREW10")?.percentOff).toBe(10);
  });

  it("matches coupon codes case-insensitively", () => {
    expect(findCoupon("brew10")?.percentOff).toBe(10);
    expect(findCoupon("  Latte25 ")?.percentOff).toBe(25);
  });

  it("returns null for unknown codes", () => {
    expect(findCoupon("NOPE")).toBeNull();
  });

  it("computes the discount amount", () => {
    expect(applyDiscount(1000, "BREW10")).toBe(100);
    expect(applyDiscount(1000, null)).toBe(0);
  });
});

describe("calculateTotals", () => {
  const line: CartItem = {
    lineId: "line-1",
    item: latte,
    size: "medium",
    milk: "whole",
    quantity: 2,
    unitPriceCents: 489,
  };

  it("sums subtotal, tax and total", () => {
    const summary = calculateTotals([line], null);
    expect(summary.subtotalCents).toBe(978);
    expect(summary.discountCents).toBe(0);
    expect(summary.taxCents).toBe(81);
    expect(summary.totalCents).toBe(1059);
    expect(summary.itemCount).toBe(2);
  });

  it("applies a coupon before tax", () => {
    const summary = calculateTotals([line], "BREW10");
    expect(summary.discountCents).toBe(98);
    expect(summary.taxCents).toBe(73);
  });
});