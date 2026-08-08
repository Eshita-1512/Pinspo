'use client';

import React, { useState } from 'react';
import UploadCard from './UploadCard';
import StyleGalleryModal from './StyleGalleryModal';

interface UploadWorkspaceProps {
  roomImage: string | null;
  styleImage: string | null;
  onRoomImageChange: (url: string | null) => void;
  onStyleImageChange: (url: string | null) => void;
}

export default function UploadWorkspace({
  roomImage,
  styleImage,
  onRoomImageChange,
  onStyleImageChange,
}: UploadWorkspaceProps) {
  const [isGalleryOpen, setIsGalleryOpen] = useState(false);

  return (
    <>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-md items-stretch">
        {/* Panel 1: Your Room */}
        <UploadCard
          phaseText="Phase 01"
          title="Your Room"
          description="Drag and drop or click to upload your current space"
          iconName="upload_file"
          badgeBg="bg-primary/10"
          badgeText="text-primary"
          iconBg="bg-primary-fixed"
          iconText="text-primary"
          hoverBg="hover:bg-primary/5"
          previewUrl={roomImage}
          onImageSelected={onRoomImageChange}
        />

        {/* Panel 2: Style Inspiration */}
        <UploadCard
          phaseText="Phase 02"
          title="Style Inspiration"
          description="Share a photo of a style or mood you aspire to"
          iconName="auto_awesome"
          badgeBg="bg-secondary/10"
          badgeText="text-secondary"
          iconBg="bg-secondary-fixed"
          iconText="text-secondary"
          hoverBg="hover:bg-secondary/5"
          previewUrl={styleImage}
          onImageSelected={onStyleImageChange}
          showBrowseGallery={true}
          onOpenGallery={() => setIsGalleryOpen(true)}
        />
      </div>

      {/* Style Gallery Modal */}
      <StyleGalleryModal
        isOpen={isGalleryOpen}
        onClose={() => setIsGalleryOpen(false)}
        onSelectStyle={(imageUrl) => onStyleImageChange(imageUrl)}
      />
    </>
  );
}
