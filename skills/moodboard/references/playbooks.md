# Project-type playbooks

Each playbook is a starting query plan. Adapt it to the brief: swap the generic app kind for the user's real domain.
Format: Mobbin queries (screens/flows/sections), Refero queries, Awwwards searches (web only), then what to extract.
Awwwards lines are `search_sites` tag searches; add one or two to any web playbook that has no Awwwards line.

## Fintech / banking / wallet (mobile)
- Screens (ios): "banking app home screen with balance", "money transfer confirmation screen", "transaction history list", "card management screen", "payment success screen"
- Flows (ios): "banking app onboarding", "identity verification KYC", "send money"
- Refero: styles "trust-forward fintech, restrained color"; screens "KYC document upload"; flows "money transfer"
- Extract: trust signals, number typography, how fees and limits are disclosed, empty and error states.

## SaaS dashboard / admin (web)
- Screens (web): "analytics dashboard with KPI cards and chart", "data table with filters and bulk actions", "settings page", "empty state for a dashboard", "notification center"
- Flows (web): "workspace onboarding", "invite teammates"
- Sections (web): "pricing section for SaaS product" (if a marketing site is in scope)
- Refero: styles "dense productivity dashboard, neutral palette"; screens "table with filters"
- Extract: density, table patterns, navigation model, chart color roles, command palette presence.

## Construction / document management / enterprise B2B
- Screens (web): "document management file browser", "approval workflow status screen", "annotation or comment thread on a document", "project overview dashboard", "permissions and roles settings"
- Flows (web): "request approval", "tiered onboarding for team accounts"
- Refero: styles "serious enterprise software, calm and legible"; screens "file explorer"
- Extract: hierarchy handling (folders, versions, statuses), status color semantics, long-list ergonomics.

## Ride-hailing / delivery / super-app (mobile)
- Screens (ios): "ride booking map screen with destination search", "order tracking screen", "restaurant menu screen", "payment method selection", "driver or courier rating screen"
- Flows (ios): "food delivery checkout", "ride booking"
- Refero: styles "vibrant consumer super-app"; apps "ride hailing"
- Extract: map and bottom-sheet patterns, status timelines, promo surfaces, RTL mirroring considerations.

## E-commerce / marketplace
- Screens: "product detail page with variants", "cart screen", "checkout with promo code", "order confirmation", "search results with filters"
- Flows: "checkout with payment selection", "returns"
- Sections (web): "product grid section", "reviews section"
- Extract: trust badges, price and discount treatment, filter ergonomics.

## Nonprofit / community / campaign landing page (web)
- Sections: "nonprofit hero section with donate button", "impact statistics section", "team section", "newsletter signup footer", "events section"
- Screens (web): "donation form", "volunteer signup page"
- Refero: styles "warm editorial nonprofit"; screens "donation page"
- Awwwards: tags `social-responsibility`, then `institutions` + `storytelling`
- Extract: story-first hierarchy, donation form friction, proof and transparency blocks.

## Healthcare service / clinic landing page (web)
- Sections (web): "healthcare hero section with appointment booking", "medical services grid section", "doctor or care team section", "patient testimonials section", "insurance and pricing section", "FAQ section"
- Screens (web): "appointment booking page", "find a doctor page"
- Refero: styles "calm clinical, high trust healthcare"; screens "appointment booking"
- Awwwards: tags `health` (about 30 sites, 3 pages of 12), then `medical`; detail the Site of the Day and Honorable Mention winners
- Extract: trust signals (credentials, partners, outcome numbers), booking CTA placement, real care-team photography versus
  illustration, calm palette roles, how services and pricing are explained.

## Health / wellness / fitness (mobile)
- Screens (ios): "habit tracker home screen", "workout in progress screen", "progress charts screen", "paywall for subscription app"
- Flows (ios): "fitness app onboarding", "goal setting"
- Extract: gentle data viz, streak mechanics, permission and consent patterns.

## Education / e-learning
- Screens: "course overview screen", "lesson player screen", "quiz question screen", "progress and certificates screen"
- Flows: "learning app onboarding with level selection"
- Extract: progress framing, reading ergonomics, reward moments.

## Marketing site / product landing (web)
- Sections: "hero section for [product kind]", "pricing section", "feature grid section", "testimonials section", "footer", "FAQ section"
- Refero: styles by brand feel, then `refero_get_style` for the top 2-3
- Awwwards: tags for the product's industry word plus `startups` or `business-corporate`; add `award: "sotd"` when there are too many hits
- Extract: headline treatment, section rhythm, CTA hierarchy, imagery guidance.

## Graphic design: identity, poster, packaging, editorial, social (print)
Mobbin and Lazyweb hold product screens, so they add little here: skip them unless the brief also has an app or a site.
- Pinterest: the user's saved pins lead the board (see **Pinterest and saved images** in SKILL.md). Offer 4-6 searches
  for the user to run on Pinterest, each naming the piece, the subject and one visual trait: "coffee packaging
  risograph", "jazz festival poster swiss grid", "ceramics studio logo monoline", "architecture magazine spread white space"
- Refero: styles by brand feel ("warm editorial, serif led"), then `refero_get_style` for the top 2-3
- Awwwards: tags for the industry word plus `culture-education` or `storytelling`; detail the 2-4 closest for palette
- Sections: cluster by visual idea ("Type as image", "Two-colour print", "Grid and white space"), not by screen
- Extract: composition and grid, type classification and contrast of scale, colour count and proportion, image
  treatment (photo, illustration, texture), finish and format, and how the idea carries across pieces.

## Arabic / RTL / MENA note (applies on top of any playbook)
Coverage of Arabic-first apps in Mobbin and Refero is thin. Search the English equivalent for pattern references, search
regional apps by name when known (`search_app`, or name the app in the Mobbin query), then add an "RTL adaptation" block to
DESIGN.md: mirrored layout and icons, numeral policy (Arabic-Indic vs Latin digits), Arabic font pairing and line-height,
bidirectional text handling, and what must NOT mirror (media controls, charts, phone numbers). Mark evidence as sparse.

## Generic fallback
Ask for the three most important screens and the main journey in the brief, then run one Mobbin screen query per screen, one
flow query for the journey, and two Refero style queries for visual direction.
