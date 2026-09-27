import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";

import { AppStateProvider } from "@/components/AppState";
import { Sidebar } from "@/components/Sidebar";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "rubber-duck",
  description: "Study with a Professor and a Study Buddy",
};

// The shell: sidebar on the left, the current page on the right. The layout stays mounted
// while you move between chats, so the sidebar keeps its state.
export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}>
      {/* Browser extensions (e.g. ColorZilla's cz-shortcut-listen) add attributes to <body>
          before React loads. This ignores those; it only covers body's own attributes. */}
      <body className="flex h-full" suppressHydrationWarning>
        <AppStateProvider>
          <Sidebar />
          <main className="flex min-w-0 flex-1 flex-col">{children}</main>
        </AppStateProvider>
      </body>
    </html>
  );
}
