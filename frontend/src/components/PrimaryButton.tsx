import React from "react";

interface PrimaryButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "crimson" | "sage" | "glass" | "outline";
  size?: "md" | "lg";
  children: React.ReactNode;
}

export const PrimaryButton: React.FC<PrimaryButtonProps> = ({
  variant = "crimson",
  size = "md",
  className = "",
  disabled,
  children,
  ...rest
}) => {
  const sizeStyles =
    size === "lg"
      ? "px-7 py-3.5 text-base font-semibold"
      : "px-5 py-2.5 text-sm font-semibold";

  const variantStyles: Record<NonNullable<PrimaryButtonProps["variant"]>, string> = {
    crimson:
      "bg-gradient-to-r from-[#D93027] via-[#E58575] to-[#D93027] bg-[length:200%_100%] hover:bg-right text-white shadow-[0_10px_24px_-6px_rgba(217,48,39,0.45)]",
    sage:
      "bg-[#718679] hover:bg-[#5F7367] text-white shadow-[0_8px_20px_-6px_rgba(113,134,121,0.5)]",
    glass:
      "bg-white/90 hover:bg-white text-[#231F1D] backdrop-blur-md border border-white/60 shadow-[0_10px_30px_rgba(35,31,29,0.16)]",
    outline:
      "bg-white/70 hover:bg-[#F5EDE4] text-[#231F1D] border border-[#887D4C]/30",
  };

  return (
    <button
      disabled={disabled}
      className={[
        "inline-flex items-center justify-center gap-2 rounded-full transition-all duration-300 active:scale-[0.98] disabled:opacity-45 disabled:pointer-events-none",
        sizeStyles,
        variantStyles[variant],
        className,
      ].join(" ")}
      {...rest}
    >
      {children}
    </button>
  );
};
