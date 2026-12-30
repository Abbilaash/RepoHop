import { useState } from "react";
import { CartProvider } from "./context/CartContext";
import { MENU_ITEMS } from "./data/menuData";
import { useMenuFilter } from "./hooks/useMenuFilter";
import { readEnv } from "./config/constants";
import { Header } from "./components/Header";
import { Hero } from "./components/Hero";
import { MenuFilterBar } from "./components/MenuFilterBar";
import { MenuGrid } from "./components/MenuGrid";
import { CartDrawer } from "./components/CartDrawer";

/** Root application: menu browsing plus the slide-out cart. */
export function App() {
  const [cartOpen, setCartOpen] = useState(false);
  const env = readEnv();
  const { filtered, search, setSearch, category, setCategory, dietary, toggleDietary } =
    useMenuFilter(MENU_ITEMS);

  return (
    <CartProvider>
      <div className="app">
        <Header onOpenCart={() => setCartOpen(true)} />
        <Hero apiBaseUrl={env.apiBaseUrl} />
        <MenuFilterBar
          search={search}
          category={category}
          dietary={dietary}
          onSearchChange={setSearch}
          onCategoryChange={setCategory}
          onDietaryToggle={toggleDietary}
        />
        <MenuGrid items={filtered} />
        <CartDrawer open={cartOpen} onClose={() => setCartOpen(false)} />
      </div>
    </CartProvider>
  );
}