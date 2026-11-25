import type { MetadataRoute } from 'next';
import { publicPages } from '../lib/public-content';

export default function sitemap(): MetadataRoute.Sitemap {
  const site = process.env.NEUROSTACK_SITE_URL;
  if (!site) return [];
  return ['', ...Object.keys(publicPages).filter(path => path !== 'privacy' && path !== 'terms')]
    .map(path => ({ url: new URL('/' + path, site).href }));
}
