'use client';

import React, { useEffect, useState } from 'react';

export default function HeroHeader() {
  const [scrollY, setScrollY] = useState(0);

  useEffect(() => {
    const handleScroll = () => {
      setScrollY(window.scrollY);
    };
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const opacity = Math.max(0, 1 - scrollY / 500);
  const translateY = scrollY * 0.1;

  return (
    <header
      className="mb-lg text-center md:text-left bg-white/20 backdrop-blur-sm p-lg rounded-3xl inline-block border border-white/30 transition-transform ease-out"
      style={{
        transform: `translateY(${translateY}px)`,
        opacity,
      }}
    >
      <h1 className="font-headline-lg text-headline-lg md:text-display-lg md:font-display-lg text-on-surface tracking-tight">
        Visualize Your Future Space
      </h1>
      <p className="text-on-surface-variant mt-xs font-body-lg text-body-lg max-w-2xl">
        Upload a photo of your current room and a style you love. Our AI will
        bridge the gap and find the perfect pieces for you.
      </p>
    </header>
  );
}
