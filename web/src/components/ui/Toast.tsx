import type { HTMLAttributes } from "react";

type ToastVariant = "success" | "error" | "info";

interface ToastProps extends HTMLAttributes<HTMLDivElement> {
  variant?: ToastVariant;
  title: string;
  message: string;
}

const styles: Record<ToastVariant, string> = {
  success: "border-green-300 bg-green-50 text-green-900",
  error: "border-red-300 bg-red-50 text-red-900",
  info: "border-blue-300 bg-blue-50 text-blue-900",
};

export function Toast({
  variant = "info",
  title,
  message,
  className = "",
  ...props
}: ToastProps) {
  return (
    <div
      role="status"
      className={`rounded-lg border p-4 ${styles[variant]} ${className}`}
      {...props}
    >
      <p className="font-semibold">{title}</p>
      <p className="mt-1 text-sm">{message}</p>
    </div>
  );
}
