import { SIMPLE_MODE } from "@/lib/product-scope";
import { Suspense } from "react";

export default async function Page() {
  if (SIMPLE_MODE) {
    const { SimpleCreateActivityPage } = await import("@/components/simple/SimpleCreateActivityPage");
    return <Suspense><SimpleCreateActivityPage /></Suspense>;
  }
  const { CreateActivityPage } = await import("@/components/portal/CreateActivityPage");
  return <Suspense><CreateActivityPage /></Suspense>;
}
