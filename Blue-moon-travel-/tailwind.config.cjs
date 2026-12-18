/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./src/index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        navy: '#0F172A',
        gold: '#C9A24B',
        surface: '#F8FAFC',
        glass: 'rgba(15, 23, 42, 0.78)'
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        editorial: ['Cormorant Garamond', 'Georgia', 'serif']
      },
      boxShadow: {
        gold: '0 0 24px rgba(201, 162, 75, 0.2)'
      }
    }
  },
  plugins: []
};
