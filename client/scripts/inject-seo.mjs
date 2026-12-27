#!/usr/bin/env node
import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const polities = JSON.parse(readFileSync(resolve(root, 'src/lib/seo/polities.json'), 'utf8'))

function escapeHtml(value) {
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
}

function polityItems(locale) {
  const key = locale === 'en' ? 'nameEn' : 'nameRu'
  return [...polities]
    .sort((a, b) => a[key].localeCompare(b[key], locale === 'en' ? 'en' : 'ru'))
    .map((polity) => `        <li>${escapeHtml(polity[key])}</li>`)
    .join('\n')
}

function schema(locale) {
  const english = locale === 'en'
  const url = english ? 'https://galaxy.baxic.ru/en' : 'https://galaxy.baxic.ru/'
  const name = english ? 'Galaxy Map TheUniverseOfStories' : 'Карта галактики TheUniverseOfStories'
  const description = english
    ? 'Interactive galaxy map of TheUniverseOfStories: star systems, worlds, polities and hypercorridors.'
    : 'Интерактивная карта галактики TheUniverseOfStories: звёздные системы, миры, государства и гиперкоридоры.'
  const key = english ? 'nameEn' : 'nameRu'
  return {
    '@context': 'https://schema.org',
    '@graph': [
      {
        '@type': 'WebSite',
        '@id': `${url}#website`,
        url,
        name,
        alternateName: english
          ? 'Карта галактики TheUniverseOfStories'
          : 'Galaxy Map TheUniverseOfStories',
        description,
        inLanguage: locale,
        isPartOf: {
          '@type': 'CreativeWork',
          name: 'TheUniverseOfStories',
        },
        sameAs: ['https://www.youtube.com/channel/UCVjyGi0umkVzu0wOcdKu-tg'],
      },
      {
        '@type': 'WebApplication',
        '@id': `${url}#app`,
        name,
        url,
        description,
        applicationCategory: 'MultimediaApplication',
        operatingSystem: 'Any',
        browserRequirements: 'Requires JavaScript and WebGL',
        inLanguage: locale,
        isPartOf: { '@id': `${url}#website` },
        offers: {
          '@type': 'Offer',
          price: 0,
          priceCurrency: 'USD',
        },
        featureList: english
          ? 'Interactive galaxy map, star systems, worlds, polities, hypercorridors'
          : 'Интерактивная карта галактики, звёздные системы, миры, державы, гиперкоридоры',
      },
      {
        '@type': 'ItemList',
        '@id': `${url}#polities`,
        name: english ? 'Polities of TheUniverseOfStories' : 'Державы TheUniverseOfStories',
        numberOfItems: polities.length,
        itemListElement: [...polities]
          .sort((a, b) => a[key].localeCompare(b[key], english ? 'en' : 'ru'))
          .map((polity, index) => ({
            '@type': 'ListItem',
            position: index + 1,
            name: polity[key],
          })),
      },
    ],
  }
}

function seoSection(locale) {
  const english = locale === 'en'
  const title = english ? 'Galaxy Map TheUniverseOfStories' : 'Карта галактики TheUniverseOfStories'
  const description = english
    ? 'Interactive galaxy map of TheUniverseOfStories: star systems, worlds, polities and hypercorridors. The map is part of the TheUniverseOfStories universe.'
    : 'Интерактивная карта галактики TheUniverseOfStories: звёздные системы, миры, государства и гиперкоридоры. Карта входит во вселенную TheUniverseOfStories.'
  const heading = english ? 'Polities of the galaxy' : 'Державы галактики'
  const alt = english
    ? '<p><a href="https://galaxy.baxic.ru/">Карта галактики TheUniverseOfStories</a></p>'
    : '<p><a href="https://galaxy.baxic.ru/en">Galaxy Map TheUniverseOfStories</a></p>'
  return `    <section class="seo-index">
      <h1>${title}</h1>
      <p>${description}</p>
      <h2>${heading}</h2>
      <ul>
${polityItems(locale)}
      </ul>
      ${alt}
    </section>`
}

function replaceBlock(html, start, end, replacement) {
  const from = html.indexOf(start)
  const to = html.indexOf(end)
  if (from === -1 || to === -1 || to < from) {
    throw new Error(`Missing SEO markers: ${start}`)
  }
  return `${html.slice(0, from)}${replacement}${html.slice(to + end.length)}`
}

function inject(file, locale) {
  const path = resolve(root, file)
  let html = readFileSync(path, 'utf8')
  const json = JSON.stringify(schema(locale), null, 2)
    .split('\n')
    .map((line) => `      ${line}`)
    .join('\n')
  html = replaceBlock(
    html,
    '    <script type="application/ld+json">',
    '    </script>',
    `    <script type="application/ld+json">\n${json}\n    </script>`,
  )
  html = replaceBlock(
    html,
    '    <section class="seo-index">',
    '    </section>',
    seoSection(locale),
  )
  writeFileSync(path, html)
}

inject('index.html', 'ru')
inject('en/index.html', 'en')
console.log(`Injected SEO for ${polities.length} polities`)
