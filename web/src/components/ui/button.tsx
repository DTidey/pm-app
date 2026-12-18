import * as React from "react"
import { cn } from "cn"

// Packet 064: shadcn/ui Button (base-nova), themed with the Studio tokens. The variants
// are plain maps, not class-variance-authority, so clsx stays out of the lock file (spec 064).
// The focus outline comes from the base :focus-visible rule (3 px, ring colour). It renders a
// native <button>, not the Base UI Button: Base UI adds tabindex="0" and its own key handlers, and
// the board tests check that the controls keep the plain native behaviour (spec 064).
// Round 2: a disabled or aria-disabled button changes the colours of its text, border and fill,
// never its opacity. An aria-disabled button keeps the focus, so its 3 px outline stays at full
// strength (6.26:1 on card, 5.35:1 on muted). Its text keeps 4.85:1 or more (spec 064).
const BASE =
  "inline-flex shrink-0 items-center justify-center gap-1.5 rounded-control border font-semibold whitespace-nowrap no-underline transition-colors select-none disabled:cursor-progress aria-disabled:cursor-default [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4"

// The hover look applies only to a button that acts: not disabled and not aria-disabled. The
// class names are literal, because Tailwind finds classes by scanning the source text.
const VARIANTS = {
  default:
    "border-primary bg-primary text-primary-foreground hover:enabled:not-aria-disabled:bg-primary/90 disabled:border-border disabled:bg-muted disabled:text-muted-foreground aria-disabled:border-border aria-disabled:bg-muted aria-disabled:text-muted-foreground",
  outline:
    "border-input bg-card text-foreground hover:enabled:not-aria-disabled:border-foreground hover:enabled:not-aria-disabled:bg-muted disabled:border-border disabled:text-muted-foreground aria-disabled:border-border aria-disabled:text-muted-foreground",
  // The card controls: foreground text, so the dimmed state differs and still has 4.5:1.
  ghost:
    "border-transparent bg-transparent text-foreground hover:enabled:not-aria-disabled:bg-muted disabled:text-muted-foreground aria-disabled:text-muted-foreground",
  destructive:
    "border-destructive bg-card text-destructive hover:enabled:not-aria-disabled:bg-blocked-soft disabled:border-border disabled:text-muted-foreground aria-disabled:border-border aria-disabled:text-muted-foreground",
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
