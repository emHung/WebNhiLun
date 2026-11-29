import { SIMPLE_MODE } from "@/lib/product-scope";

export default async function Page() {
  if (SIMPLE_MODE) {
    const { SimpleAboutPage } = await import("@/components/simple/SimpleHomePage");
    return <SimpleAboutPage />;
  }
  const { LegacyMarketingPage } = await import("@/components/portal/LegacyMarketingPage");
  return <LegacyMarketingPage page="about" />;
}
