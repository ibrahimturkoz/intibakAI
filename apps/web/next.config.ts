import path from "node:path";
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // The local demo serves with `next start` and skips the standalone bundle.
  output: process.env.INTIBAK_DEMO_BUILD ? undefined : "standalone",
  outputFileTracingRoot: path.join(__dirname, "../.."),
  poweredByHeader: false,
};

export default nextConfig;
