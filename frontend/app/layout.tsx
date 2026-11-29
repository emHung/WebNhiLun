import type { Metadata } from "next";
import "./globals.css";
import { LegacyStyles } from "@/components/portal/LegacyStyles";
import { SessionGuard } from "@/components/portal/SessionGuard";
import { SIMPLE_MODE } from "@/lib/product-scope";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "VolunteerHub | NhiLun",
  description: "Cổng kết nối và quản lý hoạt động tình nguyện",
};

export default async function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  const fullMode = SIMPLE_MODE ? null : {
    LiveDataSync: (await import("@/components/portal/LiveDataSync")).LiveDataSync,
    ThemeSync: (await import("@/components/portal/ThemeSync")).ThemeSync,
  };
  return (
    <html lang="vi">
      <head>
        <link
          rel="stylesheet"
          href="https://cdn.jsdelivr.net/npm/remixicon@4.3.0/fonts/remixicon.css"
        />
        <link rel="stylesheet" href="/legacy/css/base.css" />
        <link rel="stylesheet" href="/legacy/css/components.css" />
        <LegacyStyles />
      </head>
      <body data-app-mode={SIMPLE_MODE ? "simple" : "full"}>
        {fullMode && <fullMode.LiveDataSync />}
        <SessionGuard />
        {fullMode && <fullMode.ThemeSync />}
        {children}
      </body>
    </html>
  );
}
