import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // WhatsApp-ish palette for the customer chat surface (PRD FR-CHAT-1).
        whatsapp: {
          header: "#075E54",
          accent: "#25D366",
          bubbleOut: "#DCF8C6",
          bg: "#ECE5DD",
        },
      },
    },
  },
  plugins: [],
};

export default config;
