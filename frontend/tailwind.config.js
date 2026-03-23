/** @type {import('tailwindcss').Config} */
export default {
  content: [
    './index.html',
    './src/**/*.{js,jsx}'
  ],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Space Grotesk"', 'system-ui', 'sans-serif'],
        mono: ['"IBM Plex Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace']
      },
      colors: {
        midnight: '#05070f',
        abyss: '#0a1222',
        neon: {
          cyan: '#2de2e6',
          magenta: '#ff3cac',
          lime: '#b6ff3a',
          amber: '#ff9f1c',
          red: '#ff4d6d'
        }
      },
      boxShadow: {
        glow: '0 0 25px rgba(45, 226, 230, 0.25)',
        neon: '0 0 18px rgba(255, 60, 172, 0.25)'
      },
      backgroundImage: {
        grid: 'linear-gradient(rgba(255,255,255,0.04) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.04) 1px, transparent 1px)',
        aurora: 'radial-gradient(circle at top, rgba(45,226,230,0.18), transparent 55%), radial-gradient(circle at 30% 20%, rgba(255,60,172,0.12), transparent 40%), radial-gradient(circle at 80% 30%, rgba(182,255,58,0.12), transparent 45%)'
      },
      keyframes: {
        pulseSlow: {
          '0%, 100%': { opacity: 0.6 },
          '50%': { opacity: 1 }
        },
        float: {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-6px)' }
        },
        sweep: {
          '0%': { transform: 'translateX(-100%)', opacity: 0 },
          '50%': { opacity: 0.5 },
          '100%': { transform: 'translateX(100%)', opacity: 0 }
        }
      },
      animation: {
        pulseSlow: 'pulseSlow 3s ease-in-out infinite',
        float: 'float 6s ease-in-out infinite',
        sweep: 'sweep 5s linear infinite'
      }
    }
  },
  plugins: []
};
