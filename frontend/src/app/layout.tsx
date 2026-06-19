import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import { AppThemeProvider } from "@/providers/theme-provider";
import { QueryClientProvider } from "@tanstack/react-query";
import { queryClient } from "@/libs/query-client";

import { Toaster } from "sonner";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "EnlesWiki",
  description: "Code intelligence platform",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;700&family=Roboto:wght@400;500;700&family=Recursive:slnt,wght,CASL,MONO@-15..0,300..1000,0..1,0..1&display=swap"
          rel="stylesheet"
        />
        <script
          dangerouslySetInnerHTML={{
            __html: `(function(){try{var s=JSON.parse(localStorage.getItem('enleswiki-settings'));if(!s||!s.state||!s.state.appearance)return;var a=s.state.appearance;var r=document.documentElement;var fm={'geist':'var(--font-geist-sans),sans-serif','inter':"'Inter',sans-serif",'roboto':"'Roboto',sans-serif",'jetbrains-mono':"'JetBrains Mono',monospace",'system':'system-ui,-apple-system,sans-serif'};var fs={'small':'14px','medium':'16px','large':'18px'};if(fm[a.fontFamily])r.style.setProperty('font-family',fm[a.fontFamily]);if(fs[a.fontSize])r.style.setProperty('font-size',fs[a.fontSize]);if(a.themeName)r.setAttribute('data-theme',a.themeName);if(a.accentColor)r.setAttribute('data-accent',a.accentColor);if(a.density)r.setAttribute('data-density',a.density);if(a.language)r.setAttribute('lang',a.language);if(a.compactMode)r.classList.add('compact-mode');if(a.dotGrid===false)r.classList.add('dot-grid-hidden');}catch(e){}})()`,
          }}
        />
      </head>
      <body
        className={`${geistSans.variable} ${geistMono.variable} antialiased`}
      >
        <svg width="0" height="0" style={{ position: "absolute" }} aria-hidden="true">
          <defs>
            <filter id="glass-distortion" x="0%" y="0%" width="100%" height="100%">
              <feTurbulence type="fractalNoise" baseFrequency="0.025 0.025" numOctaves="2" seed="92" result="noise" />
              <feGaussianBlur in="noise" stdDeviation="2" result="blurred" />
              <feDisplacementMap in="SourceGraphic" in2="blurred" scale="65" xChannelSelector="R" yChannelSelector="G" />
            </filter>
            <filter id="glass-distortion-subtle" x="0%" y="0%" width="100%" height="100%">
              <feTurbulence type="fractalNoise" baseFrequency="0.015 0.015" numOctaves="2" seed="42" result="noise" />
              <feGaussianBlur in="noise" stdDeviation="3" result="blurred" />
              <feDisplacementMap in="SourceGraphic" in2="blurred" scale="25" xChannelSelector="R" yChannelSelector="G" />
            </filter>
          </defs>
        </svg>
        <QueryClientProvider client={queryClient}>
          <AppThemeProvider>
            {children}
          </AppThemeProvider>
          <Toaster position="top-right" style={{ zIndex: 9999 }} />
        </QueryClientProvider>
      </body>
    </html>
  );
}
