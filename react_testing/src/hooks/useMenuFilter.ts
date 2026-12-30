import { useMemo, useState } from "react";
import { logDebug } from "../utils/logger";
import type { Category, MenuItem } from "../types/menu";

/** Filter settings driven by the MenuFilterBar controls. */
export interface MenuFilterOptions {
  search: string;
  category: Category | "all";
  dietary: string[];
}

/** Pure filtering logic, kept separate from the hook so it is unit-testable. */
export function filterMenuItems(items: MenuItem[], options: MenuFilterOptions): MenuItem[] {
  const needle = options.search.trim().toLowerCase();
  return items.filter((item) => {
    if (options.category !== "all" && item.category !== options.category) {
      return false;
    }
    if (options.dietary.length > 0) {
      const hasTag = options.dietary.every((tag) => item.dietaryTags.includes(tag));
      if (!hasTag) {
        return false;
      }
    }
    if (needle && !item.name.toLowerCase().includes(needle)) {
      return false;
    }
    return true;
  });
}

/** Menu search + category + dietary filter state and derived list. */
export function useMenuFilter(items: MenuItem[]) {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState<Category | "all">("all");
  const [dietary, setDietary] = useState<string[]>([]);

  const filtered = useMemo(
    () => filterMenuItems(items, { search, category, dietary }),
    [items, search, category, dietary]
  );

  function toggleDietary(tag: string) {
    setDietary((current) =>
      current.includes(tag) ? current.filter((t) => t !== tag) : [...current, tag]
    );
    logDebug("menuFilter", "dietary tags toggled");
  }

  return { filtered, search, setSearch, category, setCategory, dietary, toggleDietary };
}