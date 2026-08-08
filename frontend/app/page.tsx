'use client';

import React, { useState } from 'react';
import Navbar from '../components/Navbar';
import HeroHeader from '../components/HeroHeader';
import UploadWorkspace from '../components/UploadWorkspace';
import ActionSection from '../components/ActionSection';
import ProductResultsModal from '../components/ProductResultsModal';
import Footer from '../components/Footer';

export default function Home() {
  const [roomImage, setRoomImage] = useState<string | null>(
    'https://lh3.googleusercontent.com/aida-public/AB6AXuCVfeB9EWulp7QmHIujrB3m0LnpMUjmw6WUSndgptDN0FFXEL7tuGT3wMKgYv8mW3Uen67NXyy-QmODjR-y5ohI7KYNyyKKV_Tm-jDJN_QSFXEgiogaau6SOrn2XHzEbdboW0lJLmP9t-1M53qQ-IrGayFX43MqevHayHYG6r5YGhR_4SYE4VfVl1c2ggV0Zbb9roHTa1IJ_3FCzl27f8INBD61KdoguTxl0qbvYCaaXxjXWOrP2D2dS8gxYXjHZMWABn6rov1qdmQ'
  );
  const [styleImage, setStyleImage] = useState<string | null>(
    'https://lh3.googleusercontent.com/aida-public/AB6AXuB0RzOm7UUOjVfYyn9LG5tiKNAsB02L8qkRhpOzowmJrD0sxFzKpNLVSBCCuuqqcw_8B0dELUVQ-4vRi89WjVrbR0jBHaTQFHKw-BCy7QWWWMJgL1nCTiYAV0sN56n8l-S6rv5PDz5bCb5SezIO_szWQ8SApPOaOmRsLhDtM0vlSTplMHn_jmXp2Sb4CpDvjvT5QiluR-CzXU5jziQ2tpxaSSpfXpZOZjFdyGSAMh2K-9IhlueTqn71I3swrvDsAToHNV2NcXgwvWk'
  );
  const [isResultsModalOpen, setIsResultsModalOpen] = useState(false);

  return (
    <div className="min-h-screen flex flex-col justify-between">
      {/* Fixed Navigation Bar */}
      <Navbar />

      {/* Main Content Area */}
      <main className="pt-32 pb-xl px-margin-mobile md:px-margin-desktop max-w-7xl mx-auto w-full flex-1">
        <HeroHeader />

        <UploadWorkspace
          roomImage={roomImage}
          styleImage={styleImage}
          onRoomImageChange={setRoomImage}
          onStyleImageChange={setStyleImage}
        />

        <ActionSection
          onSearchProducts={() => setIsResultsModalOpen(true)}
          hasSelection={Boolean(roomImage || styleImage)}
        />
      </main>

      {/* Visual Search Results Modal */}
      <ProductResultsModal
        isOpen={isResultsModalOpen}
        onClose={() => setIsResultsModalOpen(false)}
        roomImage={roomImage}
        styleImage={styleImage}
      />

      {/* Footer */}
      <Footer />
    </div>
  );
}
