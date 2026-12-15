/**
 * Data access for works. Pages only call these functions, so moving works to
 * a CMS later means changing this file and nothing else.
 */
import { featured, works } from '../data/works';
import type { PlateLayout, Work } from '../types/work';

/** Slugs become URLs: lowercase letters, digits and hyphens only. */
const SLUG_PATTERN = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;

/** Fails the build on a bad or repeated slug instead of publishing a broken link. */
function validate(list: Work[]): Work[] {
  const seen = new Set<string>();
  for (const { slug } of list) {
    if (!SLUG_PATTERN.test(slug)) throw new Error(`[works] Slug "${slug}" must be lowercase letters, digits and hyphens.`);
    if (seen.has(slug)) throw new Error(`[works] Duplicate slug "${slug}" in src/data/works.ts.`);
    seen.add(slug);
  }
  return list;
}

export async function getWorks(): Promise<Work[]> {
  return validate(works);
}

export type FeaturedWork = { work: Work; note?: string; layout: PlateLayout };

/** The opening plates. Fails the build if a featured slug has no work. */
export async function getFeaturedWorks(): Promise<FeaturedWork[]> {
  const all = await getWorks();
  return featured.map(({ slug, note }) => {
    const work = all.find((w) => w.slug === slug);
    if (!work) throw new Error(`[works] Featured slug "${slug}" is not in src/data/works.ts.`);
    return { work, note, layout: plateLayout(work) };
  });
}

/** Each kind of object gets its own paper treatment; anything else is mounted like a print. */
const LAYOUT_BY_CATEGORY: Record<string, PlateLayout> = {
  poster: 'poster',
  identity: 'identity',
  type: 'identity',
  zine: 'zine',
  sticker: 'sticker',
  photograph: 'photo',
};

export function plateLayout(work: Work): PlateLayout {
  return LAYOUT_BY_CATEGORY[(work.category ?? '').toLowerCase()] ?? 'print';
}

/** Categories in first-seen order, with how many works each has. */
export function categoriesOf(list: Work[]): { name: string; id: string; count: number }[] {
  const counts = new Map<string, number>();
  for (const work of list) {
    if (work.category) counts.set(work.category, (counts.get(work.category) ?? 0) + 1);
  }
  return [...counts].map(([name, count]) => ({ name, id: categoryId(name), count }));
}

export function categoryId(name: string): string {
  return name.toLowerCase().replace(/[^a-z0-9]+/g, '-');
}

export type Related = { by: 'category' | 'year' | 'both'; works: Work[] };

/**
 * Up to three other works to show beside a work: the same category first,
 * topped up with works from the same year.
 */
export function relatedWorks(work: Work, all: Work[], limit = 3): Related {
  const others = all.filter((w) => w.slug !== work.slug);
  const sameKind = work.category ? others.filter((w) => w.category === work.category).slice(0, limit) : [];
  const sameYear = others.filter((w) => w.year === work.year && !sameKind.includes(w)).slice(0, limit - sameKind.length);
  const by = sameKind.length === 0 ? 'year' : sameYear.length === 0 ? 'category' : 'both';
  return { by, works: [...sameKind, ...sameYear] };
}

/** Works without an external URL get a detail page. */
export function hasDetailPage(work: Work): boolean {
  return !work.url;
}

export function workHref(work: Work): string {
  return work.url ?? `/works/${work.slug}/`;
}

/** "2026 — Poster" */
export function workMeta(work: Work): string {
  return work.category ? `${work.year} — ${work.category}` : String(work.year);
}

/** Natural shape of a work's image, for layout decisions. */
export function isPortrait(work: Work): boolean {
  return work.image.height > work.image.width;
}
