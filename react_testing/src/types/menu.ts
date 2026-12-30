/** Product categories shown as filter chips in the menu bar. */
export type Category = "coffee" | "cold" | "pastry";

/** Milk customization options available for espresso drinks. */
export type MilkOption = "whole" | "oat" | "almond" | "none";

/** Cup sizes with price multipliers applied in utils/pricing. */
export type SizeOption = "small" | "medium" | "large";

/** A single sellable menu item. */
export interface MenuItem {
  id: string;
  name: string;
  description: string;
  category: Category;
  basePriceCents: number;
  sizes: SizeOption[];
  milkOptions: MilkOption[];
  dietaryTags: string[];
  inStock: boolean;
}