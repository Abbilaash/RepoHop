import { useCart } from "../context/CartContext";
import { STORE_HOURS } from "../config/constants";
import { logDebug } from "../utils/logger";

/** Brand header with live cart badge and store open/closed status. */
export function Header({ onOpenCart }: { onOpenCart: () => void }) {
  const { items } = useCart();
  const count = items.reduce((sum, line) => sum + line.quantity, 0);
  const hour = new Date().getHours();
  const isOpen = hour >= STORE_HOURS.open && hour < STORE_HOURS.close;
  logDebug("Header", `cart badge count=${count}`);

  return (
    <header className="site-header">
      <div className="brand">
        <span className="brand-mark">BrewHub</span>
        <span className="brand-tag">neighborhood coffee</span>
      </div>
      <div className="header-right">
        <span className={isOpen ? "store-status open" : "store-status closed"}>
          {isOpen ? "Open now" : "Closed"}
        </span>
        <button type="button" className="cart-button" onClick={onOpenCart}>
          Cart ({count})
        </button>
      </div>
    </header>
  );
}