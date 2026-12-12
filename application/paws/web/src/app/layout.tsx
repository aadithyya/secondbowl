import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import "@fontsource-variable/manrope";
import "@fontsource/montserrat/700.css";
import "@fontsource/montserrat/800.css";
import "@/styles/sb.css";
import { CartBar } from "@/components/CartBar";
import { CartProvider } from "@/components/CartProvider";
import { BottomNav } from "@/components/Nav";
import { SessionProvider } from "@/components/SessionProvider";

export const metadata: Metadata = {
  title: "SecondBowl · A fuller bowl. A kinder world.",
  description: "Pick a verified shelter, choose food approved for dogs, and see it arrive. No one should go hungry. Why not animals as well?",
};
export const viewport: Viewport = { themeColor: "#F94D00" };

export default function Root({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <a className="skip" href="#main">Skip to content</a>
        <SessionProvider>
          <CartProvider>
            {children}
            <CartBar />
            <BottomNav />
          </CartProvider>
        </SessionProvider>
      </body>
    </html>
  );
}
