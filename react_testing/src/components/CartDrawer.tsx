import { useState } from "react";
import { useCart } from "../context/CartContext";
import { calculateTotals } from "../utils/pricing";
import { FREE_DELIVERY_THRESHOLD_CENTS } from "../config/constants";
import { formatPrice } from "../utils/currency";
import { logInfo } from "../utils/logger";
import { CheckoutModal } from "./CheckoutModal";

/** Slide-out cart with quantity controls, coupon input and totals. */
export function CartDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { items, couponCode, removeItem, updateQuantity, applyCoupon, clearCart } = useCart();
  const [couponInput, setCouponInput] = useState("");
  const [checkoutOpen, setCheckoutOpen] = useState(false);
  const summary = calculateTotals(items, couponCode);

  function handleApplyCoupon() {
    applyCoupon(couponInput.trim() || null);
    logInfo("CartDrawer", `coupon attempt: ${couponInput}`);
    setCouponInput("");
  }

  if (!open) {
    return null;
  }

  return (
    <aside className="cart-drawer">
      <div className="cart-drawer-header">
        <h2>Your order</h2>
        <button type="button" className="close-button" onClick={onClose}>×</button>
      </div>
      <ul className="cart-lines">
        {items.map((line) => (
          <li key={line.lineId} className="cart-line">
            <span className="cart-line-name">
              {line.item.name} · {line.size} · {line.milk}
            </span>
            <span className="cart-line-qty">
              <button type="button" onClick={() => updateQuantity(line.lineId, line.quantity - 1)}>-</button>
              {line.quantity}
              <button type="button" onClick={() => updateQuantity(line.lineId, line.quantity + 1)}>+</button>
            </span>
            <span className="cart-line-price">{formatPrice(line.unitPriceCents * line.quantity)}</span>
            <button type="button" className="remove-button" onClick={() => removeItem(line.lineId)}>remove</button>
          </li>
        ))}
      </ul>
      <div className="coupon-row">
        <input
          type="text"
          placeholder="Coupon code"
          value={couponInput}
          onChange={(e) => setCouponInput(e.target.value)}
        />
        <button type="button" onClick={handleApplyCoupon}>Apply</button>
      </div>
      {summary.subtotalCents >= FREE_DELIVERY_THRESHOLD_CENTS && (
        <p className="free-delivery-banner">
          You&apos;ve unlocked free delivery on orders over {formatPrice(FREE_DELIVERY_THRESHOLD_CENTS)}!
        </p>
      )}
      <dl className="cart-totals">
        <dt>Subtotal</dt><dd>{formatPrice(summary.subtotalCents)}</dd>
        <dt>Discount</dt><dd>-{formatPrice(summary.discountCents)}</dd>
        <dt>Tax</dt><dd>{formatPrice(summary.taxCents)}</dd>
        <dt>Total</dt><dd>{formatPrice(summary.totalCents)}</dd>
      </dl>
      <div className="cart-actions">
        <button type="button" className="clear-button" onClick={clearCart}>Clear</button>
        <button
          type="button"
          className="checkout-button"
          disabled={items.length === 0}
          onClick={() => setCheckoutOpen(true)}
        >
          Checkout
        </button>
      </div>
      {checkoutOpen && (
        <CheckoutModal summary={summary} onClose={() => setCheckoutOpen(false)} />
      )}
    </aside>
  );
}