# Test brief (fictional): Sanad

> Made-up project for testing Magpie. Not a real client or product.

## One-liner
Sanad is a mobile app for rotating savings circles (the "daret" / "tontine" / "jam'iya" model). Friends, family or
coworkers pool a fixed amount every month and each member takes the full pot in turn.

## Problem
Today these circles run on WhatsApp groups and notebooks. Organizers chase late payers, nobody can see whose turn it is,
and trust breaks down when money goes missing.

## Users
- Organizer (25-45): creates the circle, sets amount, order and schedule, follows up on payments.
- Member (18-55): joins by invite link, pays on time, wants proof the pot is safe and the order is fair.
Primary market: Algeria, Morocco, Tunisia, Egypt. Arabic first (RTL), French second, English third.

## Platform
iOS first (Android later). Mobile only.

## Core screens
1. Home: my circles, next payment due, next payout date
2. Create circle: amount, members, order (random or chosen), start date
3. Circle detail: timeline of rounds, who paid, who receives next
4. Pay contribution: payment method selection and confirmation
5. Payout received: celebratory success state with receipt
6. Late payment reminder and dispute states
7. Invite and join flow, including identity verification (KYC)

## Main journeys
- Onboarding with phone number + identity verification
- Create a circle and invite members
- Monthly contribution and payout

## Tone
Trustworthy, warm, calm. Money feels safe, community feels human. Not corporate-cold, not playful-childish.

## Constraints
- Must work well in Arabic RTL with Arabic-Indic or Latin digits as a user setting
- Low-end Android is a later concern, so avoid heavy blur and animation
- Regulated money flows: clear fee and limit disclosure everywhere

## Asked of the moodboard
16 references, iOS. Clusters wanted: onboarding and trust, circle and group views, payments, success and error states,
visual direction. Flag anything where coverage is thin.

## Run it
/magpie-moodboard:moodboard examples/test-brief.md --platform ios --count 16
