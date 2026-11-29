import { SIMPLE_MODE } from "@/lib/product-scope";

export default async function Page() {
  if (SIMPLE_MODE) {
    const { SimpleHomePage } = await import("@/components/simple/SimpleHomePage");
    return <SimpleHomePage />;
  }
  const { HomePage } = await import("@/components/portal/HomePage");
  return <HomePage />;
}
