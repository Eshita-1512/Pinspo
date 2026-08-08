'use client';

import React, { useState } from 'react';

export default function Navbar() {
  const [activeTab, setActiveTab] = useState('Visualize');

  const navItems = ['Home', 'Visualize', 'Catalogue'];

  return (
    <nav className="fixed top-0 w-full z-50 bg-white/30 backdrop-blur-xl border-b border-white/20">
      <div className="flex justify-between items-center px-margin-desktop py-md max-w-7xl mx-auto">
        <div className="font-display-lg text-display-lg font-bold tracking-tight text-primary cursor-pointer">
          Pinspo
        </div>

        <div className="hidden md:flex gap-lg items-center">
          {navItems.map((item) => (
            <button
              key={item}
              onClick={() => setActiveTab(item)}
              className={`${
                activeTab === item
                  ? 'text-primary border-b-2 border-primary font-bold pb-1'
                  : 'text-on-surface-variant hover:text-primary transition-colors'
              } font-body-md text-body-md`}
            >
              {item}
            </button>
          ))}
        </div>

        <button className="sunrise-gradient text-on-primary px-lg py-sm rounded-full font-label-md text-label-md active-scale sunrise-glow-shadow transition-opacity hover:opacity-90">
          Get Started
        </button>
      </div>
    </nav>
  );
}
