import React, { useState } from "react";
import { ArrowUpRight, Sparkles } from "lucide-react";
import { formatINR } from "../lib/api";

export interface ProductCardData {
  id: string;
  name: string;
  category: string;
  image_url: string;
  price: number;
  buy_link: string;
  badgeText?: string;
  isPrimaryMatch?: boolean;
}

interface ProductCardProps {
  product: ProductCardData;
  compact?: boolean;
}

export const ProductCard: React.FC<ProductCardProps> = ({
  product,
  compact = false,
}) => {
  const [imgFailed, setImgFailed] = useState(false);

  return (
    <article
      className={[
        "group bg-white rounded-2xl overflow-hidden border transition-all duration-300 flex flex-col justify-between",
        product.isPrimaryMatch
          ? "border-[#D93027] ring-2 ring-[#F7BAA7] shadow-[0_14px_32px_-12px_rgba(217,48,39,0.25)]"
          : "border-[#887D4C]/18 hover:border-[#E58575] shadow-[0_8px_24px_-12px_rgba(35,31,29,0.1)] hover:shadow-[0_16px_34px_-12px_rgba(229,133,117,0.25)]",
        compact ? "w-[235px] sm:w-[255px] shrink-0" : "w-full",
      ].join(" ")}
    >
      <div>
        <div
          className={[
            "relative overflow-hidden bg-[#F5EDE4]",
            compact ? "h-40" : "aspect-[4/4]",
          ].join(" ")}
        >
          {!imgFailed && product.image_url ? (
            <img
              src={product.image_url}
              alt={product.name}
              loading="lazy"
              onError={() => setImgFailed(true)}
              className="w-full h-full object-contain p-3 bg-white transition-transform duration-500 group-hover:scale-105"
            />
          ) : (
            <div className="w-full h-full flex flex-col items-center justify-center p-4 text-center pinspo-soft-wash">
              <span className="font-serif text-xl text-[#718679] font-semibold">
                {product.category}
              </span>
              <span className="text-[11px] text-[#6B605B] mt-1">
                Pinspo Curated Find
              </span>
            </div>
          )}

          <div className="absolute top-2.5 left-2.5 right-2.5 flex items-center justify-between gap-1.5 pointer-events-none">
            <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-[#718679]/90 text-white backdrop-blur-sm truncate">
              {product.category}
            </span>
            {product.badgeText && (
              <span
                className={[
                  "inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold backdrop-blur-sm shrink-0",
                  product.isPrimaryMatch
                    ? "bg-[#D93027] text-white"
                    : "bg-[#EDB95E]/90 text-[#231F1D]",
                ].join(" ")}
              >
                {product.isPrimaryMatch && <Sparkles className="w-2.5 h-2.5" />}
                {product.badgeText}
              </span>
            )}
          </div>
        </div>

        <div className={compact ? "p-3.5 pb-2" : "p-4 pb-2"}>
          <h4
            title={product.name}
            className={[
              "font-medium text-[#231F1D] line-clamp-2 leading-snug",
              compact ? "text-xs sm:text-sm min-h-[2.4rem]" : "text-sm min-h-[2.6rem]",
            ].join(" ")}
          >
            {product.name}
          </h4>
        </div>
      </div>

      <div
        className={[
          "flex items-center justify-between gap-2 pt-2 border-t border-[#F5EDE4]",
          compact ? "px-3.5 pb-3.5" : "px-4 pb-4",
        ].join(" ")}
      >
        <span className="font-bold text-[#231F1D] text-sm sm:text-base">
          {formatINR(product.price)}
        </span>

        <a
          href={product.buy_link}
          target="_blank"
          rel="noopener noreferrer"
          className={[
            "inline-flex items-center gap-1 px-3 py-1.5 rounded-full text-xs font-semibold transition-colors",
            product.isPrimaryMatch
              ? "bg-[#D93027] hover:bg-[#B8251E] text-white"
              : "bg-[#F5EDE4] hover:bg-[#E58575] text-[#231F1D] hover:text-white",
          ].join(" ")}
        >
          <span>Buy</span>
          <ArrowUpRight className="w-3.5 h-3.5" />
        </a>
      </div>
    </article>
  );
};
