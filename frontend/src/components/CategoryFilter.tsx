import React from "react";

interface CategoryFilterProps {
  categories: string[];
  selectedCategory: string | null;
  onSelectCategory: (category: string | null) => void;
}

export const CategoryFilter: React.FC<CategoryFilterProps> = ({
  categories,
  selectedCategory,
  onSelectCategory,
}) => {
  return (
    <div className="flex items-center gap-2 overflow-x-auto pb-2 pinspo-shelf-scroll">
      <button
        type="button"
        onClick={() => onSelectCategory(null)}
        className={[
          "px-4 py-2 rounded-full text-xs sm:text-sm font-semibold whitespace-nowrap transition-all border",
          selectedCategory === null
            ? "bg-[#D93027] text-white border-[#D93027] shadow-sm"
            : "bg-white hover:bg-[#F7BAA7]/30 text-[#4A433F] border-[#887D4C]/25",
        ].join(" ")}
      >
        All Pieces
      </button>

      {categories.map((cat) => {
        const active = selectedCategory === cat;
        return (
          <button
            key={cat}
            type="button"
            onClick={() => onSelectCategory(cat)}
            className={[
              "px-4 py-2 rounded-full text-xs sm:text-sm font-semibold whitespace-nowrap transition-all border",
              active
                ? "bg-[#718679] text-white border-[#718679] shadow-sm"
                : "bg-white hover:bg-[#F7BAA7]/30 text-[#4A433F] border-[#887D4C]/25",
            ].join(" ")}
          >
            {cat}
          </button>
        );
      })}
    </div>
  );
};
