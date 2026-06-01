import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SME AI Operations Agent",
  description: "WhatsApp-native AI agent + lightweight CRM for UAE SMEs.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
