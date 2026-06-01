/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Proxy /api calls to the FastAPI backend during local dev so the browser
  // talks to one origin.
  async rewrites() {
    const apiBase = process.env.API_BASE_URL || "http://localhost:8000";
    return [{ source: "/api/:path*", destination: `${apiBase}/api/:path*` }];
  },
};

export default nextConfig;
