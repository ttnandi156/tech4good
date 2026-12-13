import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Tech4Good | Undergraduate Research & Fellowships",
  description:
    "Aggregated undergraduate research programs, funding grants, and fellowships.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>
        <header className="site-header">
          <div className="site-header-inner">
            <Link href="/" className="brand">
              Tech4Good Opportunities
            </Link>
            <nav className="nav-links">
              <Link href="/">Browse Programs</Link>
              <Link href="/submit">Submit Opportunity</Link>
            </nav>
          </div>
        </header>
        <main className="container">{children}</main>
      </body>
    </html>
  );
}
