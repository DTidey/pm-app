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
  // Packet 105 (KX-07): the pending state of a card write. The colours of the In Progress chip.
  pending: "bg-progress-soft text-progress",
  // Packet 099 (CSP-01): one variant for each name of the select option palette.
  "option-grey": "bg-option-grey-soft text-option-grey",
  "option-red": "bg-option-red-soft text-option-red",
  "option-orange": "bg-option-orange-soft text-option-orange",
  "option-yellow": "bg-option-yellow-soft text-option-yellow",
  "option-green": "bg-option-green-soft text-option-green",
  "option-teal": "bg-option-teal-soft text-option-teal",
  "option-blue": "bg-option-blue-soft text-option-blue",
  "option-purple": "bg-option-purple-soft text-option-purple",
  "option-pink": "bg-option-pink-soft text-option-pink",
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
