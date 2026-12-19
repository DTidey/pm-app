import { mergeProps } from "@base-ui/react/merge-props"
import { useRender } from "@base-ui/react/use-render"
import { cn } from "cn"

// Packet 064: shadcn/ui Badge (base-nova, Base UI) as the Studio chip. One variant for each
// workflow state and one for a team. Each text colour has 4.5:1 or more on its background
// (spec 064). The variants are a plain map, not class-variance-authority.
const BASE =
  "inline-flex h-5 w-fit shrink-0 items-center gap-1.5 rounded-full px-2 text-[0.71875rem] font-semibold whitespace-nowrap"

const VARIANTS = {
  team: "bg-muted text-muted-foreground",
  todo: "bg-todo-soft text-todo",
  in_progress: "bg-progress-soft text-progress",
  blocked: "bg-blocked-soft text-blocked",
  done: "bg-done-soft text-done",
} as const

type BadgeVariant = keyof typeof VARIANTS

function badgeVariants({ variant = "team" }: { variant?: BadgeVariant } = {}) {
  return cn(BASE, VARIANTS[variant])
}

function Badge({
  className,
  variant = "team",
  render,
  ...props
}: useRender.ComponentProps<"span"> & { variant?: BadgeVariant }) {
  return useRender({
    defaultTagName: "span",
    props: mergeProps<"span">(
      {
        className: cn(badgeVariants({ variant }), className),
      },
      props
    ),
    render,
    state: {
      slot: "badge",
      variant,
    },
  })
}

export { Badge, badgeVariants }
