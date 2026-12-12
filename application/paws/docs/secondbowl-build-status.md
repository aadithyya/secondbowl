# SecondBowl rebrand and redesign: report (Phase 2; historical)
Tagline: A fuller bowl. A kinder world. Mission: No one should go hungry. Why not animals as well?
Note: this describes the Phase 2 build. Current state: STATUS.md at the repository root.

## What was built (working against the real backend)
Welcome and 3-screen onboarding (shown once) · login and register · home · explore (search and district filter) · shelter details (with food-type chips from real data) ·
food details (ingredients, storage, delivery options, quantity) · favourites (saved shelters, per account) · cart · payment (test payment, labelled) · order success ·
order tracking (8 steps, delivery and shelter receipt kept separate) · impact · profile with order history and change password · bottom navigation on mobile, top navigation on desktop · cart pill.
Design system: `web/src/styles/sb.css` (orange `#F45124` accent, button orange `#D93E12` so white text passes contrast, cream and white surfaces, charcoal text, Plus Jakarta Sans self-hosted).
The extracted animal characters are used unchanged, only at welcome, onboarding, home banner, shelter covers, empty states and order success.
Backend additions: food `category`, food detail endpoint, saved shelters, change password, order references now start `SB-` (older `PAWS-` orders keep theirs).
Internal names (package names, database names, signing salts, `paws-web`) still say paws on purpose, to avoid migrations and invalidated links.

## Verification (this build)
- Backend: 55 tests pass, migrations clean, bandit clean.
- Frontend: TypeScript clean, 8 unit tests pass, production build succeeds.
- Browser: 25 checks pass in real Chromium (mobile and desktop), with no console, page or network errors: first-run welcome, onboarding once, search and filters, food details, one-shelter/one-kitchen cart rule, login, checkout, test payment, success, tracking, shelter receipt and feeding photo appearing, impact counts, favourites, logout.
- Performance (production build served locally, cold cache): normal mobile LCP 168 ms, CLS 0, worst interaction 128 ms. Slow 4G with 4x CPU slowdown: LCP 572 ms, CLS 0.019, worst interaction 376 ms (above the 200 ms goal). About 145 KB of JavaScript transferred on the home page.
- Screenshots: `web/e2e/screenshots/` and `secondbowl-screens.png`.

## Bugs the browser run found and that are fixed
CSRF origin mismatch through the proxy, trailing-slash redirect loop, hero artwork overlapping text, saved-shelter list refetching mid-delete, heart tap during the login check sending a logged-in user to the login page, wordmark rendering as two words.

## Remaining defects and gaps
- No shelter or food photographs: there is no photo upload yet, so shelter covers are tinted panels with a character accent and food uses a bowl icon tile. They are not fake photos.
- Password reset, email verification and OTP are not built (no email or OTP provider). Notification and privacy settings are not built, so they are not shown.
- The shelter, provider and admin portals have no user interface at all, so they were not redesigned.
- No ESLint setup (only TypeScript and the build).
- Slow-profile interaction time is 376 ms. The measure is the worst Event Timing duration, not real INP. No Lighthouse run, no real Android device, desktop and tablet checked lightly.
- First-time visitors are redirected to the welcome screen after the page loads, so the home page can flash first.
- White-dog artwork keeps its slightly rough extracted edges (hidden on a cream circle). Sheet 7 characters are still not extracted.
- Food-type chips appear on the shelter page only, not on the home page.
- Demo records are labelled `[DEMO]` and only exist when `seed_demo` is run in development.

---
# Phase 2: complete the four experiences (built, NOT run)
**Nothing in this phase has been compiled, type-checked, built, tested or opened in a browser.** The instruction for this phase was to build first. Expect some errors on the first build, and run `makemigrations --check`, the backend tests, `tsc`, `next build` and the browser journeys before trusting any of it. The earlier browser scripts (`web/e2e/*.py`) predate these changes and the portal script's last run did not complete (the server was down); neither has been updated for the new navigation.

## Added
**Supporter:** cancel an unpaid order, retry a failed payment, report a problem on an order (opens a dispute), in-app notifications with a bell and unread count, email field on the profile, password reset pages (work only once email is configured), privacy page (draft), footer, links to register a shelter or kitchen.
**Shelter portal:** apply for verification with documents (`/shelter/apply`), incoming orders, receipt confirmation with shortfalls, optional feeding update with photos, requirements and cover photo, history of support received.
**Kitchen portal:** apply with FSSAI number (`/provider/apply`), orders with accept / decline / prepare / dispatch / deliver, listings with photos, stock and price, ingredient edits that send food back to review, kitchen profile (name and fulfilment methods).
**Admin area (`/admin`, operations and admin roles):** overview with queues, totals and a 14-day chart; orders with filters and detail (history, payments, manual-order steps, start refund, mark refunded); disputes (resolve as refund or completed); shelter and kitchen verification with document links; food-suitability review (approval needs a guidance reference); payments (stuck, failed, webhook alerts); users (operations role, links to shelters and kitchens, deactivate; admin role is superuser-only); integrations (read-only list, nothing external is connected); platform settings (fees, tax, unpaid-order window, stored in the database and used by new orders); audit log.
**Backend:** `Dispute`, `Notification` (de-duplicated per event) and `PlatformSetting` models; `integrations/` interface with manual and mock adapters; endpoints for all of the above; every staff action is audited.

## Added after the first Phase 2 pass (also not run)
Admin can remove a shelter or food photo; rejected shelter and kitchen applications can be resubmitted; email on/off preference; download my data (JSON); request account deletion, with an admin queue that anonymises the account (blocked for staff accounts and people with orders in progress).

## Added in the third pass (also not run)
Food-safety information on every listing (preparation, salt and seasoning, shelf life, cross-contamination notes) shown to reviewers and supporters; a reviewer hint that flags risky ingredients from a word list (a hint only: approving a flagged listing needs a written reason, and a person still decides); kitchens can pause and resume a listing without losing approval or stock; evidence photos on the admin order page; "Load more" paging on admin orders and the audit log.

## Added in the fourth pass (also not run)
Staff can open a dispute from the admin order page (for receipt problems or supporter complaints), and the admin orders list can show only orders where the shelter reported a receipt problem.

## Unfinished work (recorded, not fixed)
- Verification of everything above (see the warning at the top). Existing tests may need updates: order JSON now has a `dispute` field, order events now create notifications, and fees and tax are read through the settings table.
- Email: off. Password reset and email notifications work only after an email provider is configured. Email verification and OTP are not built.
- Payments: only the test gateway; refunds are recorded in the app but the money is paid back outside it.
- Integrations: read-only. Only manual fulfilment is connected to orders; Plenti, Swiggy and Zomato are not integrated.
- Account deletion is a request that an admin processes by anonymising the account (orders stay for financial records); there is no self-service delete and no legal review of the policy. The privacy page is a draft awaiting legal review.
- Disputes can be opened by the supporter or by staff (for example after a shelter reports a receipt problem). Shelters and kitchens cannot open one themselves, and there is no message thread.
- A rejected application can be sent again with changes, but a pending or verified one cannot be edited by the applicant.
- Photos go live without review; admins can remove one afterwards. Shelter and food photos are served by Django's static helper, which is not for production (use a CDN or nginx).
- Notifications have one preference (email on or off, which does nothing until email is switched on), no push, and the unread count refreshes only when the page loads.
- Only admin orders and the audit log page; other lists show at most 50 to 100 rows. Admin screens use cards, not tables.
- The new food-safety fields are optional in the API (the kitchen form requires them), and the risky-ingredient word list is a starting point that a vet or food-safety adviser must review.
- Demo data: `seed_demo` creates `demo_supporter`, `demo_shelter`, `demo_provider` and `demo_admin` (an admin, not a superuser).
- Sheet 7 characters are still not extracted; the white dog's edges are still rough.
- Still no ESLint, no Lighthouse run, no real-device testing.
