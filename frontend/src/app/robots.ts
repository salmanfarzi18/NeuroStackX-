import type { MetadataRoute } from 'next';

export default function robots(): MetadataRoute.Robots {
  const site = process.env.NEUROSTACK_SITE_URL;
  return {
    rules: { userAgent: '*', disallow: ['/service/'] },
    ...(site && { sitemap: new URL('/sitemap.xml', site).href }),
  };
}
