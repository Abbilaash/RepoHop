import { useState } from "react";
import { submitOrder } from "../api/ordersApi";
import { formatPrice } from "../utils/currency";
import { useCart } from "../context/CartContext";
import { logError, logInfo } from "../utils/logger";
import type { OrderSummary } from "../types/cart";

/** Order confirmation dialog that submits the summary to the orders API. */
export function CheckoutModal({ summary, onClose }: { summary: OrderSummary; onClose: () => void }) {
  const { clearCart } = useCart();
  const [receiptId, setReceiptId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handlePlaceOrder() {
    try {
      const receipt = await submitOrder(summary);
      setReceiptId(receipt.orderId);
      clearCart();
      logInfo("CheckoutModal", `order placed: ${receipt.orderId}`);
    } catch (err) {
      const message = err instanceof Error ? err.message : "unknown error";
      setError(`Could not place order: ${message}`);
      logError("CheckoutModal", message);
    }
  }

  return (
    <div className="checkout-modal">
      <div className="checkout-card">
        <h2>{receiptId ? "Order confirmed" : "Confirm order"}</h2>
        {receiptId ? (
          <p>Receipt {receiptId} — see you soon!</p>
        ) : (
          <>
            <p>Total due: <strong>{formatPrice(summary.totalCents)}</strong></p>
            {error && <p className="checkout-error">{error}</p>}
            <button type="button" className="place-button" onClick={handlePlaceOrder}>
              Place order
            </button>
          </>
        )}
        <button type="button" className="close-button" onClick={onClose}>Close</button>
      </div>
    </div>
  );
}