import type { Metadata } from "next";
import { Instrument_Sans, Outfit, Space_Mono } from "next/font/google";
import type { ReactNode } from "react";
import AppHeader from "@/components/AppHeader";
import "./globals.css";

const instrument = Instrument_Sans({ subsets: ["latin"], variable: "--font-instrument" });
const outfit = Outfit({ subsets: ["latin"], variable: "--font-outfit" });
const spaceMono = Space_Mono({
  subsets: ["latin"],
  weight: ["400", "700"],
  variable: "--font-space-mono",
});

export const metadata: Metadata = {
  title: "SRS Generator",
  description: "Turn a client meeting into an SRS, a design, a prototype and GitHub issues",
};

// Runs before the page is drawn, so a light mode user does not see a dark flash
const themeScript = `try{if(localStorage.getItem("theme")==="light")document.documentElement.classList.remove("dark")}catch{}`;

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html
      lang="en"
      suppressHydrationWarning
      className={`dark ${instrument.variable} ${outfit.variable} ${spaceMono.variable} antialiased`}
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body className="flex min-h-screen flex-col">
        <AppHeader />
        {children}
      </body>
    </html>
  );
}
