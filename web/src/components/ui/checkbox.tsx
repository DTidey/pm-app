import * as React from "react"
import { cn } from "cn"

// Packet 096 (spec 065 section e): a native <input type="checkbox"> with the packet 064 tokens.
// The native input keeps the browser keyboard and screen reader behaviour (Space toggles it,
// and the label names it). The base rule in index.css sets its size and `accent-color`.
function Checkbox({ className, ...props }: Omit<React.ComponentProps<"input">, "type">) {
  return (
    <input
      type="checkbox"
      data-slot="checkbox"
      className={cn(
        "shrink-0 rounded-control border-input accent-primary disabled:cursor-not-allowed",
        className
      )}
      {...props}
    />
  )
}

export { Checkbox }
