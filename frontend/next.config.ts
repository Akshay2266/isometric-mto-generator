import type { NextConfig } from "next";

/**
 * Next.js configuration.
 *
 * Kept intentionally minimal. `reactStrictMode` surfaces subtle bugs during
 * development by double-invoking certain lifecycles.
 */
const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Emit a fully static site into `out/` so the app can be hosted on Render's
  // free Static Site plan. The app has no server-only features (one client
  // page, no API routes, no next/image), so static export loses nothing.
  output: "export",
};

export default nextConfig;
