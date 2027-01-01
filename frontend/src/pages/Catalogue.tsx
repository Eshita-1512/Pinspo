import React, { useEffect, useMemo, useState } from "react";
import { Search, SlidersHorizontal, ShoppingBag, AlertCircle } from "lucide-react";
import {
  fetchCategories,
  fetchProducts,
  type Product,
} from "../lib/api";
import { CategoryFilter } from "../components/CategoryFilter";
import { ProductCard } from "../components/ProductCard";

export const Catalogue: React.FC = () => {
  const [categories, setCategories] = useState<string[]>([]);
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [products, setProducts] = useState<Product[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [sortBy, setSortBy] = useState<"featured" | "price-asc" | "price-desc">(
    "featured"
  );
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchCategories()
      .then(setCategories)
      .catch(() => {
        /* Categories will fallback to derived product categories if endpoint unreachable */
      });
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);

    fetchProducts({ category: selectedCategory, limit: 450 })
      .then((items) => {
        if (!cancelled) {
          setProducts(items);
          if (categories.length === 0) {
            const unique = Array.from(new Set(items.map((i) => i.category)));
            setCategories(unique);
          }
          setLoading(false);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Could not load products from http://localhost:8000."
          );
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [selectedCategory]);

  const filteredProducts = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const list = products.filter((p) => {
      if (!q) return true;
      return (
        p.name.toLowerCase().includes(q) ||
        p.category.toLowerCase().includes(q) ||
        (p.style_tags ?? "").toLowerCase().includes(q)
      );
    });

    if (sortBy === "price-asc") {
      return [...list].sort((a, b) => (a.price || 999999) - (b.price || 999999));
    }
    if (sortBy === "price-desc") {
      return [...list].sort((a, b) => b.price - a.price);
    }
    return list;
  }, [products, searchQuery, sortBy]);

  return (
    <main className="min-h-screen pt-28 pb-24 px-4 sm:px-8">
      <div className="max-w-6xl mx-auto space-y-8">
        {/* Editorial Catalogue Banner */}
        <section className="rounded-3xl p-7 sm:p-10 pinspo-soft-wash border border-[#718679]/25 flex flex-col md:flex-row md:items-end justify-between gap-6">
          <div>
            <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-[0.2em] text-[#718679]">
              <ShoppingBag className="w-3.5 h-3.5 text-[#D93027]" />
              Curated Storefront
            </span>
            <h1 className="font-serif text-4xl sm:text-5xl font-semibold text-[#231F1D] mt-2">
              The Pinspo Catalogue
            </h1>
            <p className="text-sm sm:text-base text-[#4A433F] max-w-xl mt-2">
              Every piece indexed in our pgvector Visual RAG store — ready to
              filter by category, search by vibe, and shop directly.
            </p>
          </div>

          <div className="px-4 py-2 rounded-full bg-white/85 border border-[#887D4C]/20 text-xs sm:text-sm font-semibold text-[#231F1D] self-start md:self-auto shadow-sm">
            {loading ? "Loading pieces..." : `${filteredProducts.length} pieces`}
          </div>
        </section>

        {/* Search + Sort Controls */}
        <section className="space-y-4">
          <div className="flex flex-col sm:flex-row gap-3">
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-[#6B605B] absolute left-4 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search lamps, desk mats, shelves, minimal, IKEA..."
                className="w-full pl-11 pr-4 py-3 rounded-full bg-white border border-[#887D4C]/25 focus:border-[#E58575] focus:outline-none text-sm text-[#231F1D] placeholder:text-[#6B605B]/70 shadow-sm"
              />
            </div>

            <div className="relative inline-flex items-center">
              <SlidersHorizontal className="w-4 h-4 text-[#6B605B] absolute left-4 pointer-events-none" />
              <select
                value={sortBy}
                onChange={(e) =>
                  setSortBy(
                    e.target.value as "featured" | "price-asc" | "price-desc"
                  )
                }
                className="pl-10 pr-8 py-3 rounded-full bg-white border border-[#887D4C]/25 focus:border-[#E58575] focus:outline-none text-sm font-medium text-[#231F1D] shadow-sm cursor-pointer"
              >
                <option value="featured">Sort: Featured</option>
                <option value="price-asc">Price: Low to High</option>
                <option value="price-desc">Price: High to Low</option>
              </select>
            </div>
          </div>

          <CategoryFilter
            categories={categories}
            selectedCategory={selectedCategory}
            onSelectCategory={setSelectedCategory}
          />
        </section>

        {/* Product Grid */}
        {error ? (
          <div className="rounded-3xl bg-white border border-[#D93027]/30 p-10 text-center">
            <AlertCircle className="w-8 h-8 text-[#D93027] mx-auto mb-3" />
            <h3 className="font-serif text-2xl font-semibold text-[#231F1D]">
              Backend Catalogue Offline
            </h3>
            <p className="text-sm text-[#6B605B] max-w-md mx-auto mt-1.5">
              Make sure Docker Postgres (`pinspo-db`) and FastAPI (`uvicorn main:app --reload --port 8000`) are running so your 383 seeded products can load.
            </p>
          </div>
        ) : loading ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-5">
            {Array.from({ length: 8 }).map((_, idx) => (
              <div
                key={idx}
                className="rounded-2xl bg-white border border-[#887D4C]/15 p-4 space-y-3 animate-pulse"
              >
                <div className="aspect-square rounded-xl bg-[#F5EDE4]" />
                <div className="h-4 bg-[#F5EDE4] rounded w-3/4" />
                <div className="h-4 bg-[#F5EDE4] rounded w-1/2" />
              </div>
            ))}
          </div>
        ) : filteredProducts.length === 0 ? (
          <div className="rounded-3xl bg-white border border-[#887D4C]/20 p-12 text-center">
            <h3 className="font-serif text-2xl font-semibold text-[#231F1D]">
              No matching pieces found
            </h3>
            <p className="text-sm text-[#6B605B] mt-1">
              Try clearing your search or switching to another category pill.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-5">
            {filteredProducts.map((item) => (
              <ProductCard
                key={item.id}
                product={{
                  id: item.id,
                  name: item.name,
                  category: item.category,
                  image_url: item.image_url,
                  price: item.price,
                  buy_link: item.buy_link,
                }}
              />
            ))}
          </div>
        )}
      </div>
    </main>
  );
};
