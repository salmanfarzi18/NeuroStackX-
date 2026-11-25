import type { Metadata } from "next";
import "./globals.css";

const description = "Connect inventory, computer vision, forecasting, and operational decisions in one warehouse workspace.";
const site = process.env.NEUROSTACK_SITE_URL;

export const metadata: Metadata = {
  title: { default: 'NeuroStack | Intelligence. Connected.', template: '%s | NeuroStack' },
  description,
  icons: { icon: '/neurostack-mark.svg' },
  ...(site && { metadataBase: new URL(site), alternates: { canonical: '/' } }),
  openGraph: {
    title: 'NeuroStack | Intelligence. Connected.',
    description,
    type: 'website',
    ...(site && { images: ['/warehouse-aisle.webp'] }),
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script
          dangerouslySetInnerHTML={{
            __html: `
              (function() {
                try {
                  var stored = localStorage.getItem('neurostack_theme');
                  var prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
                  var theme = stored ? stored : 'system';
                  if (theme === 'dark' || (theme === 'system' && prefersDark)) {
                    document.documentElement.classList.add('dark');
                    document.documentElement.style.colorScheme = 'dark';
                  } else {
                    document.documentElement.classList.remove('dark');
                    document.documentElement.style.colorScheme = 'light';
                  }
                } catch (e) {}
              })();
            `,
          }}
        />
      </head>
      <body
        suppressHydrationWarning
        className="antialiased min-h-screen text-[var(--text-primary)] bg-[var(--bg-app)] transition-colors duration-200"
      >
        {children}
      </body>
    </html>
  );
}
