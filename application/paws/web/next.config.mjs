const API = process.env.API_URL ?? "http://127.0.0.1:8000";
/** @type {import('next').NextConfig} */
export default {
  reactStrictMode: true,
  poweredByHeader: false,
  skipTrailingSlashRedirect: true,   // Django's URLs end in a slash; do not let Next strip it
  async rewrites() { return [{ source: "/media/:path*", destination: `${API}/media/:path*` }, { source: "/api/:path*/", destination: `${API}/api/:path*/` }, { source: "/api/:path*", destination: `${API}/api/:path*/` }]; },
};
