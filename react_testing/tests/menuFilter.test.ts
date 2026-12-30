import { describe, expect, it } from "vitest";
import { filterMenuItems } from "../src/hooks/useMenuFilter";
import { MENU_ITEMS } from "../src/data/menuData";

describe("filterMenuItems", () => {
  it("returns everything with default options", () => {
    const result = filterMenuItems(MENU_ITEMS, { search: "", category: "all", dietary: [] });
    expect(result).toHaveLength(MENU_ITEMS.length);
  });

  it("filters by category", () => {
    const result = filterMenuItems(MENU_ITEMS, { search: "", category: "pastry", dietary: [] });
    expect(result.every((item) => item.category === "pastry")).toBe(true);
    expect(result).toHaveLength(2);
  });

  it("matches search case-insensitively on the name", () => {
    const result = filterMenuItems(MENU_ITEMS, { search: "COLD", category: "all", dietary: [] });
    expect(result.map((item) => item.id)).toEqual(["cold-brew"]);
  });

  it("requires every dietary tag to be present", () => {
    const result = filterMenuItems(MENU_ITEMS, {
      search: "",
      category: "all",
      dietary: ["vegan", "gluten-free"],
    });
    expect(result).toHaveLength(0);
  });
});