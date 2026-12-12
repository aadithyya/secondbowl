# SecondBowl - Project Status Report

**Report date:** 12 December 2026  
**Evidence reviewed:** `ui-secondbowl.zip` uploaded in this conversation. It contains 10 standalone HTML screens, one design-system Markdown file and two image boards.  
**Scope note:** This is a source-level review of the supplied UI export. It is not a fresh audit of the full backend repository. The archive does not include the backend source, database, API, payment provider implementation, deployment files or automated test suite.

## 1. What SecondBowl is

SecondBowl is an animal-shelter food-support platform, initially focused on Kerala. It is intended to connect people who want to help with verified animal shelters and approved food providers or kitchens. Supporters choose a shelter, review its current food needs, select suitable everyday animal food, pay for the contribution, and follow fulfilment until the shelter confirms receipt. A feeding report may then provide evidence of the real-world impact.

The product is not simply a food-delivery marketplace. Its central promise is traceable support: the person paying, the kitchen fulfilling the order, and the shelter receiving the food must be represented as separate parties with distinct responsibilities and evidence.

### Intended user roles

1. **Supporter:** discovers shelters, reviews needs, selects food, pays, tracks orders and views verified impact.
2. **Shelter:** applies for verification, publishes current needs, receives food, confirms receipt and submits feeding evidence.
3. **Food provider / kitchen:** applies for approval, lists eligible food, manages availability, accepts orders, prepares and dispatches them.
4. **Admin / operations:** verifies shelters and providers, reviews food suitability, manages disputes and refunds, and audits important actions.

### Intended end-to-end workflow

1. Supporter discovers a verified shelter.
2. Supporter reviews the shelter's current needs, dietary notes and receiving details.
3. The catalogue shows food that is available and suitable for that shelter.
4. Supporter reviews the cart and completes payment.
5. The kitchen accepts, prepares and dispatches the order.
6. Delivery to the shelter is recorded as a delivery event.
7. Shelter staff separately confirm actual receipt, ideally with evidence.
8. A feeding report can be submitted and shown to the supporter as an impact record.

**Critical state rule:** `delivered` must never automatically mean `received`. A payment must never automatically mean the shelter has received food. The order model needs separate states for placed, paid, accepted, prepared, delivered, received and feeding-reported.

## 2. What is present in the uploaded ZIP

| Area | Included | Assessment |
|---|---|---|
| Boot / brand entry | 1 screen | Present as a visual prototype |
| Supporter home | 1 screen | Present; contains sample shelters and an illustrative impact story |
| Shelter discovery | 1 screen | Search and four district filter choices are represented |
| Shelter detail | 1 screen | Profile, needs, dietary notes and sample contributions are represented |
| Food discovery | 1 screen | Three sample products, category filters and a demonstration cart are represented |
| Order tracking / impact | 1 screen | Timeline separates kitchen delivery from shelter receipt; data is illustrative |
| Supporter login and sign-up | 2 screens | UI present; authentication is not connected |
| Partner login and sign-up | 2 screens | Shelter/kitchen role selection is present; operational portals are absent |
| Design system | 1 Markdown file | Colours, typography, spacing, shapes and content principles documented |
| Brand image boards | 2 PNG boards | Reference boards included; not production vector/logo exports |

### Demonstrated frontend interactions

- Shelter search and district filtering operate on hard-coded cards in the page.
- Shelter favourites can be toggled in the current page session.
- Food category filters show and hide hard-coded product cards.
- Add-to-bowl increments a page-local item count and total.
- Login method, password visibility and partner role tabs switch UI states.

These behaviours are client-side demonstrations. They do not write to a backend or persist as user data.

## 3. What is not implemented in this UI archive

- No backend API or database is included in this ZIP.
- No real supporter, shelter, kitchen or administrator authentication is connected.
- OTP text is a demonstration message; no SMS is sent.
- Google sign-in is not connected to an identity provider.
- Login and registration do not create or authenticate real accounts.
- Partner registration does not create a reviewable application record.
- No full shelter operations dashboard is included.
- No kitchen/provider operations dashboard is included.
- No admin verification, food review, dispute or audit interface is included.
- There is no proper cart review / checkout / payment screen in this export.
- No payment gateway, refund or reconciliation flow is connected.
- No API-backed product inventory, quantity locking or stock management is present.
- No real-time order status, receipt upload, shelter receipt confirmation or feeding-report submission is connected.
- Notifications shown in the UI do not come from a real notification system.
- No tests, CI workflow, deployment configuration or production monitoring are included.

## 4. Source issues found and packaging fixes

The original ZIP uses folder names such as `01_supporter_home/code.html`, but its page links point to paths such as `../01-supporter-home/SupporterHome.html`. Those targets are not present in the archive. Therefore, opening the original pages directly would leave most navigation links broken.

The runnable copy in `prototype/` keeps the original HTML and styling but normalizes screen filenames and updates internal links to the actual local filenames. The unmodified source export is preserved separately in `original-ui-export/`.

Other limitations that remain intentionally visible rather than being disguised:

- Tailwind CSS, Google Fonts, Material Symbols and several images are loaded from external URLs; internet access is needed for the full appearance.
- The food cart is page-local and resets when the page is reloaded.
- Shelter and food records are hard-coded sample data.
- The design system file specifies a white-dominant 60/30/10 palette (`#FFFFFF`, `#FFF7ED`, `#F94D00`). This differs from the later proposed Warm Ivory / Soft Peach / Tangelo balance. The project should select and freeze one canonical design-token set before implementation.
- The two image boards are visual reference sheets. They are not a set of production-ready vector marks or a complete export of responsive brand assets.
- The design-system note references a `components/` directory and several component HTML files, but those component files are not present in this ZIP.
- The app icon board shows a dog-head-and-heart mark, while the primary brand board shows a dog eating from a bowl. This is a logo-system consistency issue to resolve.
- Shelter discovery only shows four Kerala districts in its filter row; this is not the full statewide district list.
- Food cards show total price and pack/serving counts, but do not consistently show computed price per serving or price per kilogram.

## 5. Wider application status from earlier project reviews

Earlier development reviews in this conversation described a modular-monolith implementation with a Next.js / React / TypeScript frontend and a Python Django / Django REST Framework backend, with PostgreSQL for production and SQLite for development. Backend areas previously described included accounts, shelters, providers, onboarding, food, orders, receipts, notifications, assets and platform administration. A payment-gateway interface/demo flow, SMTP configuration, Docker assets and backup/restore work were also discussed.

That wider backend source is **not present in the newly uploaded `ui-secondbowl.zip`**, so it has not been re-opened or re-tested for this report. Earlier source-only review notes estimated roughly 55/100 production readiness at that point, with real gateway/email credentials, veterinary food-suitability approval, restore validation, security hardening and end-to-end testing still outstanding. Treat that estimate as historical and provisional, not as a verified score for the current repository.

## 6. Completion estimate

A single completion percentage would hide the difference between a designed screen, a connected feature and a production-ready workflow. The following is a planning estimate, not a test-derived metric.

| Workstream | Estimated state | Why |
|---|---:|---|
| Product definition and workflow | 75-80% defined | Main roles and supporter-to-shelter flow are clear; policy and operational edge cases still need sign-off |
| Brand and visual direction | 75-85% | Design language and screen references exist; palette and logo variants need final reconciliation |
| Supporter-facing UI prototype | 60-65% of the intended supporter path | Main browsing and tracking screens exist; checkout and several real states are missing |
| Shelter operational interface | 10-15% | Partner authentication/registration shells only; no working shelter dashboard in this archive |
| Kitchen operational interface | 10-15% | Partner authentication/registration shells only; no order/stock/dispatch dashboard in this archive |
| Admin interface | 0-5% in this archive | No admin screen is included |
| Backend / platform integration | Not measurable from this ZIP | Backend source is not included in the uploaded archive |
| Production validation | Not demonstrated | No test, build, deployment or operational evidence in this archive |

**Overall project estimate:** approximately **50% of the planned product build**, using earlier backend development context plus the current UI export. This is a rough planning estimate only.  
**Production status:** **not production-ready**. The 50% estimate does not mean half the system is safe to launch; the payment, food-safety, role-workflow and operational controls are launch-critical.

## 7. What remains - recommended build order

### P0 - Must be completed before a real pilot

1. **Freeze the product rules.** Confirm supported species and food types, affordability policy, required product measurements, shelter dietary information and who may approve food suitability.
2. **Professional food-safety sign-off.** Have a qualified veterinarian / relevant food-safety adviser approve the criteria and reviewer checklist. Ingredient keyword checks may flag risk but cannot make the final suitability decision.
3. **Shelter and kitchen verification.** Define evidence, approval, suspension, renewal and audit processes.
4. **Complete the order state machine.** Enforce separate payment, acceptance, preparation, dispatch, delivery, shelter receipt and feeding-report states. Prevent invalid transitions and duplicate confirmations.
5. **Build real checkout and payment handling.** Add server-side price calculation, payment verification, idempotency, failure handling, refunds and reconciliation. Never trust the browser's displayed amount.
6. **Build shelter receipt confirmation.** Give shelter users authenticated receipt actions, evidence upload, correction/dispute handling and timestamped audit records.
7. **Complete role-based security.** Test that supporters, shelters, kitchens and admins can access only their own permitted records and actions.
8. **Validate deployment and recovery.** Configure production secrets, HTTPS, logs, monitoring and backups; perform an actual restore test.

### P1 - Complete the operational product

1. Shelter dashboard: profile, verification state, requirements, incoming orders, receipt confirmation, feeding reports and contact/receiving hours.
2. Kitchen dashboard: application state, product listing, food review status, stock, order acceptance, preparation and dispatch evidence.
3. Admin dashboard: shelter/provider review, food approval, criteria versioning, disputes, refunds, platform settings and audit history.
4. Proper cart, checkout, order confirmation and order detail views.
5. Notifications for each meaningful order transition, with delivery/retry logs.
6. Full Kerala district coverage or a clearly-labelled pilot region; do not imply statewide coverage if the pilot is limited.
7. Catalogue unit economics: servings per pack, price per serving, weight where measurable and price per kg; admin-configurable affordability thresholds.
8. Add accessible empty, loading, error, unavailable, rejected and cancellation states.

### P2 - Improve after the core pilot works

- Feeding-report storytelling and verified impact history.
- Supporter contribution history and downloadable receipts.
- Better shelter discovery, location information and saved shelters.
- Accessibility review, responsive QA and Malayalam/English content if included in launch scope.
- Analytics for fulfilment time, receipt completion, repeat support and food waste/stock expiry where data is reliable.

## 8. Launch acceptance criteria

A pilot should not be called ready until all of the following are demonstrated in the actual integrated application:

- A shelter can apply, be reviewed, approved, suspended and reinstated with an audit record.
- A kitchen can apply, be reviewed and publish only products that pass the configured approval workflow.
- A supporter can place and pay for an order using a verified amount.
- Payment success/failure and duplicate callbacks are handled safely.
- The kitchen can accept, prepare and dispatch the order.
- Delivery does not silently mark the order as received.
- Only an authorized shelter user can confirm receipt, with a recorded timestamp and evidence where required.
- Feeding reports are distinct from receipt confirmations.
- Each role is blocked from unauthorized data and state transitions.
- Automated tests cover the critical journey and failure paths.
- A production-like deployment and a successful database/media restore have been demonstrated.
- Food suitability rules have the required professional sign-off.

## 9. Bottom line

SecondBowl has a clear purpose, a coherent supporter-facing design direction and the beginning of the main discovery-to-impact journey. The current upload is a **UI prototype package**, not the complete application. The highest-priority gap is no longer adding more decorative screens. It is connecting the supporter flow to real shelter, kitchen and admin operations, payment verification, food-suitability governance and independently confirmed shelter receipt.

The supplied ZIP has been repackaged so its 10 screens can be navigated locally. The original export is preserved. The package does not pretend to include backend files that were not part of the upload.
