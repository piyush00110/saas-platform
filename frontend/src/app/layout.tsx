import type { Metadata, Viewport } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';
import { Providers } from './providers';

const inter = Inter({ 
  subsets: ['latin'],
  display: 'swap',
  variable: '--font-inter',
});

export const metadata: Metadata = {
  title: {
    default: 'ShopFlow - Launch Your Store in Minutes',
    template: '%s | ShopFlow',
  },
  description: 'Build your online store with ShopFlow. Beautiful themes, powerful features, and seamless payments.',
  keywords: ['ecommerce', 'store builder', 'online shop', 'shopify alternative'],
  authors: [{ name: 'ShopFlow' }],
  creator: 'ShopFlow',
  publisher: 'ShopFlow',
  robots: 'index, follow',
  openGraph: {
    type: 'website',
    locale: 'en_US',
    url: 'https://shopflow.io',
    siteName: 'ShopFlow',
    title: 'ShopFlow - Launch Your Store in Minutes',
    description: 'Build your online store with ShopFlow. Beautiful themes, powerful features, and seamless payments.',
    images: [
      {
        url: '/og-image.png',
        width: 1200,
        height: 630,
        alt: 'ShopFlow',
      },
    ],
  },
  twitter: {
    card: 'summary_large_image',
    title: 'ShopFlow - Launch Your Store in Minutes',
    description: 'Build your online store with ShopFlow.',
    images: ['/og-image.png'],
  },
  icons: {
    icon: '/favicon.ico',
    shortcut: '/favicon-16x16.png',
    apple: '/apple-touch-icon.png',
  },
  manifest: '/site.webmanifest',
};

export const viewport: Viewport = {
  themeColor: [
    { media: '(prefers-color-scheme: light)', color: 'white' },
    { media: '(prefers-color-scheme: dark)', color: '#0f172a' },
  ],
  width: 'device-width',
  initialScale: 1,
  maximumScale: 5,
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning className={`${inter.variable} antialiased`}>
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
      </head>
      <body className="min-h-screen bg-background font-sans">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}