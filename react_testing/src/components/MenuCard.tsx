import { useState } from "react";
import { useCart } from "../context/CartContext";
import { calculateItemPrice, OAT_MILK_SURCHARGE_CENTS } from "../utils/pricing";
import { formatPrice } from "../utils/currency";
import { logInfo } from "../utils/logger";
import type { MenuItem, MilkOption, SizeOption } from "../types/menu";

/** Item card with size/milk customization and an add-to-cart button. */
export function MenuCard({ item }: { item: MenuItem }) {
  const { addItem } = useCart();
  const [size, setSize] = useState<SizeOption>(item.sizes[0]);
  const [milk, setMilk] = useState<MilkOption>(item.milkOptions[0]);
  const price = calculateItemPrice(item.basePriceCents, size, milk);

  function handleAdd() {
    addItem(item, size, milk, price);
    logInfo("MenuCard", `added ${item.name} (${size}/${milk})`);
  }

  return (
    <article className={item.inStock ? "menu-card" : "menu-card out-of-stock"}>
      <h3 className="menu-card-name">{item.name}</h3>
      <p className="menu-card-desc">{item.description}</p>
      <div className="menu-card-controls">
        <label>
          Size
          <select value={size} onChange={(e) => setSize(e.target.value as SizeOption)}>
            {item.sizes.map((option) => (
              <option key={option} value={option}>{option}</option>
            ))}
          </select>
        </label>
        <label>
          Milk
          <select value={milk} onChange={(e) => setMilk(e.target.value as MilkOption)}>
            {item.milkOptions.map((option) => (
              <option key={option} value={option}>{option}</option>
            ))}
          </select>
        </label>
      </div>
      <div className="menu-card-footer">
        <span className="menu-card-price">
          {formatPrice(price)}
          {milk === "oat" && (
            <span className="oat-surcharge-note"> (+{formatPrice(OAT_MILK_SURCHARGE_CENTS)} oat)</span>
          )}
        </span>
        <button
          type="button"
          className="add-button"
          disabled={!item.inStock}
          onClick={handleAdd}
        >
          {item.inStock ? "Add" : "Sold out"}
        </button>
      </div>
    </article>
  );
}