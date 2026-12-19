import * as React from "react"
import { cn } from "cn"

// Packet 064: shadcn/ui Label (base-nova, a native label element) with the Studio tokens.
function Label({ className, ...props }: React.ComponentProps<"label">) {
  return (
    <label
      data-slot="label"
      className={cn(
        "text-[0.8125rem] leading-snug font-semibold text-muted-foreground peer-disabled:cursor-not-allowed peer-disabled:opacity-55",
        className
      )}
      {...props}
    />
  )
}

export { Label }
