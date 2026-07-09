import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Inter } from "next/font/google";
import "@/styles/globals.css";

const inter = Inter({ subsets: ["latin"] });

/**
 * Application-wide metadata. The title appears in the browser tab and is the
 * single source of truth for the app's name at the document level.
 */
export const metadata: Metadata = {
  title: "Isometric MTO Generator",
  description:
    "Convert piping isometric drawings into a structured Material Take-Off (MTO).",
};

/**
 * Root layout — the HTML shell shared by every route. Individual pages render
 * into `children`.
 */
export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={inter.className}>
      <body className="bg-slate-50 min-h-screen">{children}</body>
    </html>
  );
}
