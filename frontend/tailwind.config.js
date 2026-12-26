/** @type {import('tailwindcss').Config} */
const ramp = (v) => Object.fromEntries([50,100,200,300,400,500,600,700,800,900,950].map((k, i) => [k, v.split(' ')[i]]))
const graphite = ramp('#f7f7f5 #eeefec #dfe1dd #c6c9c5 #9a9f9c #6e7471 #525855 #3b403e #26292a #1c1f20 #151718')
const ink = ramp('#eef7f6 #d6ecea #aedbd5 #7cc4bc #3fa69d #1a827b #0f6b66 #0d5753 #0c4643 #0b3a38 #062422')

module.exports = {
  content: ['./app/**/*.{js,ts,jsx,tsx,mdx}', './components/**/*.{js,ts,jsx,tsx,mdx}'],
  theme: {
    extend: {
      // blue, cyan and purple all resolve to the single ink accent
      colors: { slate: graphite, gray: graphite, blue: ink, cyan: ink, purple: ink, primary: ink },
      fontFamily: { sans: ['var(--font-sans)', 'system-ui', 'sans-serif'] },
    },
  },
  plugins: [],
}
