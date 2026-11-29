import { SIMPLE_MODE } from "@/lib/product-scope";
import { Suspense } from "react";

export default async function Page() {
  if (SIMPLE_MODE) {
    const { SimpleProfilePage } = await import("@/components/simple/SimpleProfilePage");
    return <Suspense><SimpleProfilePage /></Suspense>;
  }
  const { ProfilePage } = await import("@/components/portal/ProfilePage");
  return <Suspense><ProfilePage /></Suspense>;
}
