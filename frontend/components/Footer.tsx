'use client';

import React from 'react';

export default function Footer() {
  return (
    <footer className="bg-white/10 backdrop-blur-xl border-t border-white/20 py-xl px-margin-mobile md:px-margin-desktop mt-xl">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-lg max-w-7xl mx-auto">
        <div className="space-y-md">
          <div className="font-headline-md text-headline-md text-primary font-bold">
            Pinspo
          </div>
          <p className="text-on-surface-variant font-body-md text-body-md">
            Turning your interior dreams into visual realities through advanced
            AI and curated catalogues.
          </p>
        </div>

        <div className="flex flex-col gap-sm">
          <h4 className="font-label-md text-label-md text-on-surface font-bold">
            Company
          </h4>
          <a
            className="text-on-surface-variant hover:text-primary transition-colors font-body-md text-body-md"
            href="#"
          >
            About
          </a>
          <a
            className="text-on-surface-variant hover:text-primary transition-colors font-body-md text-body-md"
            href="#"
          >
            Process
          </a>
          <a
            className="text-on-surface-variant hover:text-primary transition-colors font-body-md text-body-md"
            href="#"
          >
            Sustainability
          </a>
        </div>

        <div className="flex flex-col gap-sm">
          <h4 className="font-label-md text-label-md text-on-surface font-bold">
            Legal
          </h4>
          <a
            className="text-on-surface-variant hover:text-primary transition-colors font-body-md text-body-md"
            href="#"
          >
            Privacy
          </a>
          <a
            className="text-on-surface-variant hover:text-primary transition-colors font-body-md text-body-md"
            href="#"
          >
            Terms
          </a>
        </div>

        <div className="flex flex-col gap-sm">
          <h4 className="font-label-md text-label-md text-on-surface font-bold">
            Social
          </h4>
          <div className="flex gap-md">
            <a
              className="w-10 h-10 rounded-full bg-white/40 backdrop-blur-sm flex items-center justify-center text-primary hover:bg-primary hover:text-on-primary transition-all border border-white/40"
              href="#"
            >
              <span className="material-symbols-outlined">share</span>
            </a>
            <a
              className="w-10 h-10 rounded-full bg-white/40 backdrop-blur-sm flex items-center justify-center text-primary hover:bg-primary hover:text-on-primary transition-all border border-white/40"
              href="#"
            >
              <span className="material-symbols-outlined">favorite</span>
            </a>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto mt-xl pt-lg border-t border-white/20 text-on-surface-variant font-body-md text-body-md flex flex-col md:flex-row justify-between items-center gap-md">
        <span>© 2024 Pinspo Interior Design. All rights reserved.</span>
        <div className="flex gap-lg">
          <span className="flex items-center gap-xs">
            <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>{' '}
            Service Operational
          </span>
        </div>
      </div>
    </footer>
  );
}
