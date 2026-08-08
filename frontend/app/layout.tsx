import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Visualize | Pinspo Interior Design',
  description:
    'Upload a photo of your current room and a style you love. Our AI will bridge the gap and find the perfect pieces for you.',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="light">
      <head>
        <link
          rel="stylesheet"
          href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700&family=Inter:wght@400;500;600&display=swap"
        />
        <link
          rel="stylesheet"
          href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap"
        />
      </head>
      <body className="text-on-background font-body-md min-h-screen overflow-x-hidden">
        {children}
      </body>
    </html>
  );
}
