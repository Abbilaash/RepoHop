import { describe, expect, it } from "vitest";
import { formatPrice, roundCents } from "../src/utils/currency";

describe("roundCents", () => {
  it("rounds half up to whole cents", () => {
    expect(roundCents(4.5)).toBe(5);
    expect(roundCents(4.4)).toBe(4);
  });
});

describe("formatPrice", () => {
  it("formats cents as US dollars", () => {
    expect(formatPrice(475)).toBe("$4.75");
    expect(formatPrice(0)).toBe("$0.00");
    expect(formatPrice(123456)).toBe("$1,234.56");
  });
});