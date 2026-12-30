import { MenuCard } from "./MenuCard";
import type { MenuItem } from "../types/menu";

/** Responsive grid rendering the filtered menu items. */
export function MenuGrid({ items }: { items: MenuItem[] }) {
  if (items.length === 0) {
    return <p className="menu-empty">No items match your filters.</p>;
  }
  return (
    <div className="menu-grid">
      {items.map((item) => (
        <MenuCard key={item.id} item={item} />
      ))}
    </div>
  );
}