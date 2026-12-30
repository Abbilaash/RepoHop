import { createContext, useContext, useMemo, useState, type ReactNode } from "react";
import { logInfo } from "../utils/logger";
import type { CartItem } from "../types/cart";
import type { MenuItem, MilkOption, SizeOption } from "../types/menu";

/** Public surface of the cart, exposed through useCart(). */
export interface CartState {
  items: CartItem[];
  couponCode: string | null;
  addItem: (item: MenuItem, size: SizeOption, milk: MilkOption, unitPriceCents: number) => void;
  removeItem: (lineId: string) => void;
  updateQuantity: (lineId: string, quantity: number) => void;
  applyCoupon: (code: string | null) => void;
  clearCart: () => void;
}

const CartContext = createContext<CartState | null>(null);

let nextLineId = 1;

/** Provider holding cart state for the whole app tree. */
export function CartProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<CartItem[]>([]);
  const [couponCode, setCouponCode] = useState<string | null>(null);

  function addItem(item: MenuItem, size: SizeOption, milk: MilkOption, unitPriceCents: number) {
    setItems((current) => {
      const existing = current.find(
        (line) => line.item.id === item.id && line.size === size && line.milk === milk
      );
      if (existing) {
        return current.map((line) =>
          line.lineId === existing.lineId
            ? { ...line, quantity: line.quantity + 1 }
            : line
        );
      }
      logInfo("cart", `added ${item.name} (${size}/${milk})`);
      return [...current, { lineId: `line-${nextLineId++}`, item, size, milk, quantity: 1, unitPriceCents }];
    });
  }

  function removeItem(lineId: string) {
    setItems((current) => current.filter((line) => line.lineId !== lineId));
  }

  function updateQuantity(lineId: string, quantity: number) {
    if (quantity <= 0) {
      removeItem(lineId);
      return;
    }
    setItems((current) =>
      current.map((line) => (line.lineId === lineId ? { ...line, quantity } : line))
    );
  }

  function applyCoupon(code: string | null) {
    setCouponCode(code);
    logInfo("cart", `coupon set to ${code ?? "none"}`);
  }

  function clearCart() {
    setItems([]);
    setCouponCode(null);
  }

  const state = useMemo<CartState>(
    () => ({ items, couponCode, addItem, removeItem, updateQuantity, applyCoupon, clearCart }),
    [items, couponCode]
  );

  return <CartContext.Provider value={state}>{children}</CartContext.Provider>;
}

/** Access the cart state; throws when used outside a CartProvider. */
export function useCart(): CartState {
  const context = useContext(CartContext);
  if (!context) {
    throw new Error("useCart must be used within a CartProvider");
  }
  return context;
}