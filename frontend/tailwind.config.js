/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        cws: {
          navy: {
            DEFAULT: '#102B46',
            50: '#F0F4F8',
            100: '#D9E3ED',
            200: '#B3C7DC',
            300: '#8DABCB',
            400: '#5A83AE',
            500: '#346091',
            600: '#234771',
            700: '#183659',
            800: '#102B46',
            900: '#0A1C2E',
            950: '#050E17',
          },
          green: {
            DEFAULT: '#285943',
            50: '#F2F7F4',
            100: '#DFECE5',
            200: '#BED9CB',
            300: '#94C0AB',
            400: '#5B9F7F',
            500: '#3D7D5E',
            600: '#285943',
            700: '#1E4534',
            800: '#163327',
            900: '#0E211A',
          },
          yellow: {
            DEFAULT: '#F2C94C',
            light: '#FEF6DC',
            dark: '#D4A41B',
          },
          bg: '#F7F9F8',
          surface: '#FFFFFF',
          text: {
            primary: '#172B3A',
            secondary: '#667784',
            muted: '#8D9CA7',
          },
          border: '#E2E8E5',
          borderSubtle: '#EDF1EF',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      boxShadow: {
        subtle: '0 1px 3px 0 rgba(16, 43, 70, 0.05), 0 1px 2px 0 rgba(16, 43, 70, 0.03)',
        card: '0 2px 8px -2px rgba(16, 43, 70, 0.08), 0 1px 4px -1px rgba(16, 43, 70, 0.04)',
        elevated: '0 10px 25px -5px rgba(16, 43, 70, 0.1), 0 8px 10px -6px rgba(16, 43, 70, 0.05)',
      }
    },
  },
  plugins: [],
}
