import type { HTMLAttributes } from "react";

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  title?: string;
}

export function Card({
  title,
  children,
  className = "",
  ...props
}: CardProps) {
  return (
    <section
      className={`rounded-xl border border-slate-200 bg-white p-5 shadow-sm ${className}`}
      {...props}
    >
      {title && (
        <h2 className="mb-3 text-lg font-semibold text-text-primary">
          {title}
        </h2>
      )}
      {children}
    </section>
  );
}
