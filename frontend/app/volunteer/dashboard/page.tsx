import { SIMPLE_MODE } from "@/lib/product-scope";
import { Suspense } from "react";

export default async function Page() {
  if (SIMPLE_MODE) {
    const { SimpleVolunteerDashboard } = await import("@/components/simple/SimpleVolunteerDashboard");
    return <Suspense><SimpleVolunteerDashboard /></Suspense>;
  }
  const { VolunteerDashboardPage } = await import("@/components/portal/VolunteerDashboardPage");
  return <Suspense><VolunteerDashboardPage /></Suspense>;
}
