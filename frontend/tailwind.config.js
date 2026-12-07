/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#060B16',
          900: '#0B1325',
          800: '#111D38',
          700: '#18294F',
          600: '#22386B',
        },
        hyundai: {
          red: '#E63946',
          redHover: '#C92A37',
          blue: '#002C5F',
          accent: '#3B82F6',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
