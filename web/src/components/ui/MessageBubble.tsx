import type { HTMLAttributes } from "react";

interface MessageBubbleProps extends HTMLAttributes<HTMLDivElement> {
  role: "user" | "assistant";
  timestamp?: string;
}

export function MessageBubble({
  role,
  timestamp,
  children,
  className = "",
  ...props
}: MessageBubbleProps) {
  const isUser = role === "user";

  return (
    <div
      className={`max-w-[85%] rounded-2xl p-4 ${
        isUser
          ? "ml-auto bg-atlas-600 text-white"
          : "mr-auto border border-slate-200 bg-white text-slate-800"
      } ${className}`}
      {...props}
    >
      <div>{children}</div>
      {timestamp && <p className="mt-2 text-xs opacity-70">{timestamp}</p>}
    </div>
  );
}
