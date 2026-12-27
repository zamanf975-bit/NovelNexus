import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Header } from "@/components/header";
import { AuthProvider } from "@/lib/auth";
import { ThemeProvider } from "@/lib/theme";
import "./globals.css";

export const metadata: Metadata = {
  title: "NovelNexus | Discover Your Next Story",
  description:
    "AI-powered personalized novel discovery: describe the story you crave and get catalog recommendations with evidence.",
  icons: { icon: "/icon.svg" },
};

const themeBootstrap = `(function(){try{var stored=window.localStorage.getItem("novelnexus-theme");var theme=stored==="light"||stored==="dark"?stored:(window.matchMedia&&window.matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light");document.documentElement.dataset.theme=theme;document.documentElement.style.colorScheme=theme;}catch(e){document.documentElement.dataset.theme="dark";document.documentElement.style.colorScheme="dark";}})();`;

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen bg-app text-ink antialiased">
        <script dangerouslySetInnerHTML={{ __html: themeBootstrap }} />
        <ThemeProvider>
          <a
            href="#main-content"
            className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-surface focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-ink focus:shadow-[var(--shadow)]"
          >
            Skip to content
          </a>
          <AuthProvider>
            <Header />
            <main id="main-content" className="mx-auto w-full max-w-6xl px-4 py-6 sm:py-10">
              {children}
            </main>
            <footer className="mt-12 border-t border-soft bg-surface">
              <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-6 text-xs text-faint sm:flex-row sm:items-center sm:justify-between">
                <p>NOVELNEXUS · Discover stories beyond your imagination.</p>
                <p>Editorially designed for light and dark reading.</p>
              </div>
            </footer>
          </AuthProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}