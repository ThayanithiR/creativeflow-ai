
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Synthesis | AI Creative Workspace",
  description:
    "Your AI-powered creative workspace for generating images, videos, and campaigns.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
