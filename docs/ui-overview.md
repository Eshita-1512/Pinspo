# Pinspo UI Overview

## Design Direction
- **Aesthetic:** Clean, sleek, bright, airy — "cool summer" feeling.
- **Palette:** "Sunrise Glow" swatch (`#FF9A8B` coral, `#FFC3A0` peach, `#FECF6A` butter yellow, `#A1E3FF` sky blue). Gradients blend across vignettes, gallery, buttons, and hotspots.
- **Typography:** Clean modern sans-serif, confident headlines.
- **UI Elements:** Rounded corners, soft shadows, generous white space, light backgrounds. Consistency across product cards, buttons, and hotspots.

## Pages (4 Total)

### 1. Home
- **Hero:** Full-bleed pinned image with Ken Burns zoom, scroll-driven effects (zoom/darken/fade). Includes a live, functional hotspot demo directly in the hero (clickable dots + product cards).
- **Below Hero:** 
  - "How it works" 3-step cards.
  - Horizontal-scrolling transformation gallery with scroll-snap focus effect.

### 2. Visualize (Upload + Generate)
- **Upload Panels:** Two large, premium side-by-side visual upload panels ("Your room" & "Your style inspiration"). Shows full-size image previews, NOT basic dropzone thumbnails.
- **CTA:** A "Look for similar products" button activates only after both images are uploaded.

### 3. Result
- **Loading State:** An engaging loading experience shown while the async backend job runs. Features progress steps (e.g., "Analyzing Room...", "Applying Style...", "Finding Products...") to retain user attention during the 20-60 second wait.
- **Loaded State:** The generated image with pulsing hotspot dots.
- **Interaction:** Clicking a hotspot reveals a horizontal scrollable row of matching products below the image. 
  - *Rule:* Only one active product row at a time. Clicking a new hotspot replaces the row; they do not stack.

### 4. Catalogue
- Browsable grid of all products in the database.
- **Filters:** Pill-style category buttons (e.g., Lamps, Chairs, Rugs, Wall Art, Storage).
