// Packet 064: logo concept 2, "Moving card" (docs/design/logo-concepts.html, symbol m2). A card
// steps out of one column into the next. Decorative: the heading text names the product.
// assets/favicon.svg holds the same drawing in fixed colours.
export function BrandMark({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 64 64" aria-hidden="true" focusable="false">
      <rect width="64" height="64" rx="15" className="fill-primary" />
      <rect x="11" y="15" width="20" height="14" rx="3.5" className="fill-card" opacity=".45" />
      <rect x="11" y="34" width="20" height="14" rx="3.5" className="fill-card" opacity=".45" />
      <rect x="33" y="24" width="20" height="14" rx="3.5" className="fill-card" />
      <path
        d="M27 31h4"
        className="stroke-card"
        strokeWidth="3"
        strokeLinecap="round"
        opacity=".9"
      />
    </svg>
  );
}
