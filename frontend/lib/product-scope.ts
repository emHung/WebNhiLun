export const SIMPLE_MODE = process.env.NEXT_PUBLIC_APP_MODE !== "full";

const deferredPages = [
  "/stories",
  "/favorites",
  "/admin/stories",
  "/admin/theme-settings",
];

export function isEnabledPath(href: string): boolean {
  const path = href.split(/[?#]/, 1)[0];
  return (
    !SIMPLE_MODE ||
    !deferredPages.some(
      (prefix) => path === prefix || path.startsWith(`${prefix}/`),
    )
  );
}
