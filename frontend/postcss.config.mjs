/**
 * PostCSS configuration.
 *
 * Tailwind CSS v4 ships its PostCSS integration as a dedicated plugin
 * (`@tailwindcss/postcss`). No separate autoprefixer entry is needed — v4
 * handles vendor prefixing internally.
 */
const config = {
  plugins: {
    "@tailwindcss/postcss": {},
  },
};

export default config;
