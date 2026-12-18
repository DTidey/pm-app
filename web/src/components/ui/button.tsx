import * as React from "react"
import { cn } from "cn"

// Packet 064: shadcn/ui Button (base-nova), themed with the Studio tokens. The variants
// are plain maps, not class-variance-authority, so clsx stays out of the lock file (spec 064).
// The focus outline comes from the base :focus-visible rule (3 px, ring colour). It renders a
// native <button>, not the Base UI Button: Base UI adds tabindex="0" and its own key handlers, and
// the board tests check that the controls keep the plain native behaviour (spec 064).
const BASE =
  "inline-flex shrink-0 items-center justify-center gap-1.5 rounded-control border font-semibold whitespace-nowrap no-underline transition-colors select-none disabled:cursor-progress disabled:opacity-55 aria-disabled:opacity-55 [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4"

const VARIANTS = {
  default: "border-primary bg-primary text-primary-foreground hover:enabled:bg-primary/90",
  outline:
    "border-input bg-card text-foreground hover:enabled:border-foreground hover:enabled:bg-muted",
  ghost:
    "border-transparent bg-transparent text-muted-foreground hover:enabled:bg-muted hover:enabled:text-foreground",
  destructive: "border-destructive bg-card text-destructive hover:enabled:bg-blocked-soft",
} as const

const SIZES = {
  default: "h-8 px-3 text-sm",
  sm: "h-7 px-2.5 text-[0.8125rem]",
  // The small card controls. A narrow screen gets a larger tap target (WCAG 2.5.8).
  xs: "h-6 px-2 text-xs narrow:h-9 narrow:px-3",
} as const

type ButtonLook = {
  variant?: keyof typeof VARIANTS
  size?: keyof typeof SIZES
}

function buttonVariants({ variant = "default", size = "default" }: ButtonLook = {}) {
  return cn(BASE, VARIANTS[variant], SIZES[size])
}

function Button({
  className,
  variant = "default",
  size = "default",
  ...props
}: React.ComponentProps<"button"> & ButtonLook) {
  return (
    <button
      data-slot="button"
      className={cn(buttonVariants({ variant, size }), className)}
      {...props}
    />
  )
}

export { Button, buttonVariants }
