import { logWarn } from "../utils/logger";

/** Sales tax rate applied to the discounted subtotal. */
export const TAX_RATE = 0.0825;

/** Store opening hours (24h local time), used for the open/closed badge. */
export const STORE_HOURS = { open: 7, close: 19 } as const;

/** Default display currency when VITE_STORE_CURRENCY is unset. */
export const CURRENCY = "USD";

/** Order subtotal (in cents) at which delivery becomes free. */
export const FREE_DELIVERY_THRESHOLD_CENTS = 2500;

/** Runtime environment configuration read from Vite env vars. */
export interface AppEnv {
  apiBaseUrl: string;
  currency: string;
  loyaltyEnabled: boolean;
}

/** Read VITE_* variables injected by Vite at build time. */
export function readEnv(): AppEnv {
  const env = import.meta.env;
  if (!env.VITE_API_BASE_URL) {
    logWarn("config", "VITE_API_BASE_URL is not set; falling back to /api");
  }
  return {
    apiBaseUrl: env.VITE_API_BASE_URL ?? "/api",
    currency: env.VITE_STORE_CURRENCY ?? CURRENCY,
    loyaltyEnabled: env.VITE_LOYALTY_ENABLED === "true",
  };
}