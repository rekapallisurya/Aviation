/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  output: 'standalone',
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: 'http://localhost:8000/api/:path*',
      },
      {
        source: '/graphql',
        destination: 'http://localhost:8000/graphql',
      },
    ];
  },
};

module.exports = nextConfig;
