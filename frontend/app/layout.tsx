import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "IsoMTO — Isometric to Material Take-Off",
  description: "Upload a piping isometric drawing and get an automated Material Take-Off.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className="h-full">
      <body className="min-h-full bg-slate-100 text-slate-900 antialiased">{children}</body>
    </html>
  );
}
