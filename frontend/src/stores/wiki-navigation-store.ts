type SectionNavFn = (sectionNumber: number) => void;
type SlugNavFn = (slug: string) => void;

let _navigateToSection: SectionNavFn | null = null;
let _navigateToSlug: SlugNavFn | null = null;

export function registerSectionNav(fn: SectionNavFn): void {
  _navigateToSection = fn;
}

export function unregisterSectionNav(): void {
  _navigateToSection = null;
}

export function navigateToSection(sectionNumber: number): void {
  _navigateToSection?.(sectionNumber);
}

export function registerSlugNav(fn: SlugNavFn): void {
  _navigateToSlug = fn;
}

export function unregisterSlugNav(): void {
  _navigateToSlug = null;
}

export function navigateBySlug(slug: string): void {
  _navigateToSlug?.(slug);
}
