import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

export const metadata: Metadata = {
  title: "OpsPilot — AI Customer Operations Agent",
  description:
    "An AI customer operations agent for SMEs that safely executes high-stakes business actions — typed tool-calls, policy-as-code guardrails, human-in-the-loop approval, traced and CI-evaluated.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={inter.variable}>
      <body className="font-sans antialiased">{children}</body>
    </html>
  );
}
