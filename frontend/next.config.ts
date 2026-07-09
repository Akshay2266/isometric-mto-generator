import type { NextConfig } from "next";

/**
 * Next.js configuration.
 *
 * Kept intentionally minimal. `reactStrictMode` surfaces subtle bugs during
 * development by double-invoking certain lifecycles.
 */
const nextConfig: NextConfig = {
  reactStrictMode: true,
};

export default nextConfig;
