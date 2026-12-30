import { logError, logInfo } from "../utils/logger";
import { MENU_ITEMS } from "../data/menuData";
import type { MenuItem } from "../types/menu";
import type { OrderSummary } from "../types/cart";

/** Receipt returned by a successfully placed order. */
export interface OrderReceipt {
  orderId: string;
  totalCents: number;
}

/** Fetch the shop menu. Currently resolves from local mock data. */
export async function fetchMenu(): Promise<MenuItem[]> {
  logInfo("ordersApi", "fetching /api/menu (mock)");
  try {
    const response = await fetch("/api/menu");
    if (!response.ok) {
      logError("ordersApi", `menu fetch failed: ${response.status}`);
      return MENU_ITEMS;
    }
    return (await response.json()) as MenuItem[];
  } catch {
    return MENU_ITEMS;
  }
}

/** Submit an order summary to the backend and return a receipt. */
export async function submitOrder(summary: OrderSummary): Promise<OrderReceipt> {
  logInfo("ordersApi", `submitting order for ${summary.totalCents} cents`);
  const response = await fetch("/api/orders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(summary),
  });
  if (!response.ok) {
    throw new Error(`order failed with status ${response.status}`);
  }
  const receipt = (await response.json()) as OrderReceipt;
  return receipt;
}