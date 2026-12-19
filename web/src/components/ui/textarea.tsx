import * as React from "react"
import { cn } from "cn"

// Packet 064: shadcn/ui Textarea (base-nova) with the Studio tokens.
function Textarea({ className, ...props }: React.ComponentProps<"textarea">) {
  return (
    <textarea
      data-slot="textarea"
      className={cn(
        "min-h-28 w-full resize-y rounded-control border border-input bg-card px-2.5 py-2 text-base text-foreground transition-colors placeholder:text-muted-foreground disabled:cursor-not-allowed disabled:opacity-55 aria-invalid:border-destructive wide:text-sm",
        className
      )}
      {...props}
    />
  )
}

export { Textarea }
