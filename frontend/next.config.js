/** @type {import('next').NextConfig} */
const backendApiUrl = process.env.BACKEND_API_URL
  || `http://127.0.0.1:${process.env.API_PORT || '8000'}`

const nextConfig = {
  reactStrictMode: true,
  distDir: process.env.NODE_ENV === 'development' ? '.next-dev' : '.next',
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: `${backendApiUrl}/api/:path*`,
      },
    ]
  },
}

module.exports = nextConfig
