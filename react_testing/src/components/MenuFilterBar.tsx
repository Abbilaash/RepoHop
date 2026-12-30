import type { Category } from "../types/menu";

const CATEGORIES: Array<Category | "all"> = ["all", "coffee", "cold", "pastry"];
const DIETARY_TAGS = ["vegan", "vegetarian", "gluten-free"];

/** Search input plus category chips and dietary toggles. */
export function MenuFilterBar({
  search,
  category,
  dietary,
  onSearchChange,
  onCategoryChange,
  onDietaryToggle,
}: {
  search: string;
  category: Category | "all";
  dietary: string[];
  onSearchChange: (value: string) => void;
  onCategoryChange: (value: Category | "all") => void;
  onDietaryToggle: (tag: string) => void;
}) {
  return (
    <div className="filter-bar">
      <input
        type="search"
        className="menu-search"
        placeholder="Search the menu..."
        value={search}
        onChange={(event) => onSearchChange(event.target.value)}
      />
      <div className="category-chips">
        {CATEGORIES.map((value) => (
          <button
            key={value}
            type="button"
            className={value === category ? "chip active" : "chip"}
            onClick={() => onCategoryChange(value)}
          >
            {value}
          </button>
        ))}
      </div>
      <div className="dietary-chips">
        {DIETARY_TAGS.map((tag) => (
          <button
            key={tag}
            type="button"
            className={dietary.includes(tag) ? "chip dietary active" : "chip dietary"}
            onClick={() => onDietaryToggle(tag)}
          >
            {tag}
          </button>
        ))}
      </div>
    </div>
  );
}