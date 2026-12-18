// Packet 064: the working name of the product, in one place, so it can change later. The page
// heading and the accessible name use PRODUCT_NAME. The visible wordmark ("pm·app", the dot in the
// accent colour) uses WORDMARK. index.html holds the same name in its <title> and the favicon.
export const PRODUCT_NAME = "pm-app";

export const WORDMARK = { before: "pm", dot: "·", after: "app" } as const;
