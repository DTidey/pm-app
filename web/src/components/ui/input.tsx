import * as React from "react"
import { Input as InputPrimitive } from "@base-ui/react/input"
import { cn } from "cn"

// Packet 064: shadcn/ui Input (base-nova, Base UI) with the Studio tokens. The border uses the
// control token (3:1, WCAG 1.4.11). The focus outline comes from the base :focus-visible rule.
function Input({ className, type, ...props }: React.ComponentProps<"input">) {
  return (
    <InputPrimitive
      type={type}
      data-slot="input"
      className={cn(
        "h-8 w-full min-w-0 rounded-control border border-input bg-card px-2.5 py-1 text-base text-foreground transition-colors placeholder:text-muted-foreground disabled:cursor-not-allowed disabled:opacity-55 aria-invalid:border-destructive wide:text-sm",
        className
      )}
      {...props}
    />
  )
}

export { Input }
