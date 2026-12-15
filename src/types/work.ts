import type { ImageSource } from './image';

export type Work = {
  /** URL segment for /works/[slug]. Lowercase, hyphenated, unique. */
  slug: string;
  title: string;
  year: number;
  category?: string;
  image: ImageSource;
  /** Describes the image for screen readers. Defaults to the title. */
  alt?: string;
  /**
   * Optional second frame. When set, the thumbnail flips between the two
   * frames like a two-frame GIF (paused for reduced motion).
   */
  altImage?: ImageSource;
  /** If set, the thumbnail links straight to this external page. */
  url?: string;
  /** Short text shown on /works/[slug]. */
  description?: string;
};

/** A work picked for the opening plates of the home page (src/data/works.ts). */
export type FeaturedEntry = {
  slug: string;
  /** Short handwritten aside. Only facts already in the work's data. */
  note?: string;
};

/** How a work is laid out as a plate: one paper treatment per kind of object. */
export type PlateLayout = 'poster' | 'identity' | 'zine' | 'print' | 'sticker' | 'photo';
