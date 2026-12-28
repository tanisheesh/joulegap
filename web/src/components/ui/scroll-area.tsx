import type { ReactNode } from "react";

interface ScrollAreaProps {
  label: string;
  className?: string;
  children: ReactNode;
}

/** Wide content scrolls inside this box, also with the keyboard. */
export function ScrollArea({ label, className = "", children }: ScrollAreaProps) {
  return (
    <div tabIndex={0} role="region" aria-label={label} className={`overflow-auto ${className}`}>
      {children}
    </div>
  );
}
