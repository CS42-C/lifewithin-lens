# Decision log

Each entry records what was decided, why, and what it costs. Entries are never edited after the fact; a later decision supersedes an earlier one by number.

## D-001 Personal project with all rights reserved
**Decision.** LifeWithin Lens is a personal project by Francisco Costa, built on his own time and equipment under his own GitHub account. The licence reserves all rights; any use needs prior written authorisation.
**Why.** The project will be shown to an employer and, later, to that employer's clients. Ownership has to be clear before that happens.
**Trade-off.** No open-source reuse. Before any client sees it, a written licence agreement must name it as pre-existing personal work.

## D-002 A new fictional company: LifeWithin
**Decision.** The company is LifeWithin Group, a European distributor of laboratory and diagnostic supplies. Nothing is shared with Norvane Org Atlas except engineering practices.
**Why.** The two projects serve different audiences (Norvane on LinkedIn, LifeWithin for employer and client demos) and must not read as one project in two skins.
**Trade-off.** A small drinks brand trades as LifeWithin. Different industry, low risk; collateral uses "LifeWithin Group" to keep the distinction.

## D-003 One entity in full depth, eight in summary
**Decision.** LifeWithin Portugal S.A. (PT01) is modelled down to each person and transaction. The other eight entities (ES, FR, DE, IT, NL, BE, PL, SE) exist as summary data: revenue, headcount, services consumed, SLAs and charges.
**Why.** The Maia services centre needs real customers for its services; full depth everywhere would multiply the generator for little insight.
**Trade-off.** Questions about the other entities stop at the summary layer.

## D-004 Two Portuguese sites
**Decision.** Maia Campus holds the group services centre and the Portuguese head office (400 people). Matosinhos Logistics Platform is the Iberian and Atlantic distribution hub (200 people), close to the port of Leixões.
**Why.** One entity with a white-collar and a blue-collar site shows every kind of team the app needs to explain.

## D-005 The services centre lives inside PT01
**Decision.** The services centre is part of LifeWithin Portugal S.A. It bills the other entities at catalogue rates plus a 5% markup (services income, account 7211). Its work for PT01 itself is an internal allocation without markup, booked in SNC class 9 so it nets to zero for the entity.
**Why.** A services centre of roughly 340 people only makes sense serving a group; hosting it in the Portuguese entity is a common pattern in the Porto area and keeps one set of books.
**Trade-off.** Simplified for illustration. It is not a transfer pricing position.

## D-006 Headcount of 600 at the snapshot, with history
**Decision.** 600 active people (400 Maia, 200 Matosinhos) on 31 December 2026, plus everyone who left during FY2025 and FY2026. Each leaver is replaced by a current employee who joined after the leaver left.
**Why.** Movement over the two years is part of the story (vacancies, attrition, new joiners ramping up).
**Trade-off.** Team targets are met at the snapshot by construction; intra-year vacancies come from the gap between leaving and replacement.

## D-007 Time window and seed
**Decision.** Two complete fiscal years, FY2025 and FY2026. Snapshot 2026-12-31. Seed 20261231.
**Why.** FY2025 is the baseline; FY2026 is the year where things change, closed at year end so that the close, the year-end charge correction and next year's budget are visible.

## D-008 Calendar
**Decision.** Fiscal year equals calendar year. Working days exclude weekends and the 13 Portuguese national holidays. Municipal holidays of Maia and Matosinhos are not modelled.
**Why.** National holidays drive the close calendar; municipal ones add little and are easy to get wrong.

## D-009 Two modes: demo and public
**Decision.** `LIFEWITHIN_MODE=demo` builds everything locally for presentations to the employer. `LIFEWITHIN_MODE=public` is the only mode GitHub Actions builds and publishes.
**Why.** GitHub Pages is public; anything person-level and sensitive must never be deployed.

## D-010 What public mode shows about people
**Decision.** Public mode keeps person pages (role, skills, training, workload mix and trends). Evaluation grades and salaries appear only as team distributions. Locked panels show what a full deployment contains.
**Why.** Client demos should show how deep the data reaches without presenting a named performance ranking. The DuckDB file holds everything; the app export decides what leaves it.

## D-011 Organisation model
**Decision.** Each room has one head who sits in the room's home team. Each team has one lead. Large home teams get a second lead who runs the team day to day. Warehouse teams on two or three shifts get a shift leader per late shift. There are two roots: the Country Managing Director, and the Services Centre Director, who reports off stage to the Group CFO.
**Why.** Realistic spans of control (about 26 at most) without inventing extra teams.

## D-012 Seats
**Decision.** Every active person has an assigned desk (offices) or station (warehouse). Stations are shared across shifts. Teams sit in contiguous blocks.
**Why.** The floor plans show where each team works. Hot desking would make the plan meaningless.

## D-013 Independent random streams
**Decision.** Each team draws from its own random stream keyed by crc32 of its code. New teams are appended at the end of `seeds/teams.csv`.
**Why.** Adding or changing one team never moves the numbers of another.

## D-014 Metric dictionary by family
**Decision.** Every team belongs to a metric family with three or four metrics and exactly one headline metric. Seven common metrics apply to every team. Team-specific targets are rows in `seeds/metric_overrides.csv`.
**Why.** One source of truth for definitions, targets and red thresholds, with exceptions visible and checked.

## D-015 Work measured by complexity
**Decision.** Each family has a work type with standard minutes and a mix for simple, medium and complex items.
**Why.** Person-level performance is compared against the team median within each complexity level, so people handling harder work are not penalised for lower volume.

## D-016 Service catalogue
**Decision.** Every services centre team sells at least one catalogue service with a usage driver, a unit rate and an SLA tied to a metric in the dictionary.
**Why.** Charges, SLAs and team performance share the same definitions.

## D-017 SNC-inspired chart of accounts
**Decision.** Accounts follow the structure of the Portuguese SNC, simplified, with sub-accounts added for analysis (for example duties and inbound freight inside cost of goods sold).
**Why.** Local realism for a Portuguese entity. It is an analytical chart, not a statutory mapping.

## D-018 Customs declarations
**Decision.** Customs declarations are lodged through an external licensed customs representative. The Matosinhos customs office prepares and checks them; the Maia trade compliance desk classifies goods and runs pre-clearance checks.
**Why.** Mirrors how a distributor of this size typically works and keeps the regulated act outside the company.

## D-019 Storylines as data
**Decision.** Planted storylines live in `seeds/storylines.csv` with teams, months, primary metric and baseline, peak and end values. The generator, the checks and the documentation all read the same file.
**Why.** The analysis has something real to find, and every planted effect is documented.

## D-020 Visual concept
**Decision.** Europe map with service and goods flows, then Portugal, then blueprint-style floor plans (Maia as office floors, Matosinhos laid out as the warehouse works), then rooms with teams at their seats, then team and person dossiers.
**Why.** Depth (every team's work, every person's development, the money behind it) is what sets this apart from Norvane's breadth.

## D-021 Monthly forecasts
**Decision.** From M3, the budget is followed by eleven monthly forecasts (1+11 to 11+1).
**Why.** A full-year outlook that moves month by month shows when each storyline entered the forecast and how accurate FP&A was.

## D-022 Synthetic names and pay
**Decision.** Names are drawn at random from pools per nationality, with no gender attribute. Pay sits inside grade bands; the lowest band starts above the annualised Portuguese minimum wage.
**Why.** Plausible without describing any real person.

## D-023 Everyone in post before the window, except joiners with a reason
**Decision.** People who are in post at the snapshot and are neither replacements nor storyline hires were already employed on 1 January 2025. Anyone who joins during FY2025 or FY2026 replaces a leaver or belongs to a storyline (S00, S05, S14). Refines D-006.
**Why.** Without this, headcount grew by about 40% inside the window with no business reason.

## D-024 Monthly grain for people facts
**Decision.** Attendance and work are stored per person and month, with work split by complexity. Training sessions keep their date.
**Why.** Monthly is enough to show progression, storylines and evaluations, and keeps the data small enough for a static app.
**Trade-off.** No intra-month patterns (weekdays, close days) at person level.

## D-025 Work follows capacity
**Decision.** Items handled = productive minutes × skill × ramp-up × team efficiency ÷ standard minutes. Team efficiency carries the storylines (for example the ERP upgrade in April 2026 or pick-to-light from October 2026). Errors scale with complexity and fall with skill.
**Why.** Volumes then move with headcount, absence and events, and productivity (earned over worked minutes) is meaningful at person, team and site level.

## D-026 Half-year evaluations
**Decision.** Everyone in post at the end of a half year with at least 90 days of service is rated. The score combines productivity, first time right and share of complex work against the team (z-scores), plus tenure and noise. Ratings follow a calibration curve per area (about 4% 1, 15% 2, 52% 3, 22% 4, 7% 5).
**Why.** Ratings explainable by the work data but not identical to it, as in real calibration.

## D-027 Sales backbone and orders
**Decision.** Sales are generated per customer, product category and month (price, volume, discount, cost, duty, inbound freight). Orders split each customer-month into order headers with line counts; there are no individual order lines.
**Why.** Supports price, volume and mix bridges and order-to-cash analysis without millions of line rows.

## D-028 VAT simplified
**Decision.** Domestic sales carry 23% VAT, exports none. Import VAT is recorded on each import declaration.
**Why.** Laboratory and diagnostic goods can fall under different rates; one rate keeps the receivables logic clear. Not a tax position.

## D-029 Contract logistics for Spain
**Decision.** Matosinhos stores, picks, packs and ships stock owned by ES01 under a logistics tariff (SVC-LOG-01 to 05). The goods stay ES01's; PT01 earns logistics income.
**Why.** Explains why a 200-person platform serves a Portuguese business of about €255m and adds a second intercompany income stream.

## D-030 Catalogue rates priced at cost plus 5%
**Decision.** Catalogue unit rates are calibrated so that charges to the other entities come to about cost plus 5% (about €12.3m in FY2025). The year-end correction to actual cost arrives with the ledger in M3 (storyline S08). PT01 services income in `entities.csv` updated to 12.3.
**Why.** The first rates would have charged about 2.5 times the centre's cost.

## D-031 Where PT01 volumes come from
**Decision.** For services with a matching PT01 fact (orders, customer invoices, receipts, supplier invoices, payments, payslips), PT01's quantity is the fact count. The rest of the team's volume is shared among the other entities in scope by size.
**Why.** The Portuguese books and the services centre tell the same story.

## D-032 Every KPI value has a source
**Decision.** Values are `computed` from the facts where possible (people metrics, warehouse rates, inventory, customs, freight, margin), `storyline` where a storyline drives a metric the facts do not cover, and `synthetic` otherwise. Metrics that need the ledger or the budget (ALL-CVB, revenue and EBITDA metrics, cost to serve, capex) are added in M3.
**Why.** The app can say how each number was produced.

## D-033 Storyline values follow the data
**Decision.** Where a storyline's metric is computed from facts, the baseline, peak and end values in `storylines.csv` were set to what the generator produces. Check C45 fails the build if the main storylines stop showing.
**Why.** The documentation must describe the data, not an intention.

## D-034 Illustrative customs data
**Decision.** HS codes are plausible headings for each category, but duty rates and the tariff suspensions in S03 are illustrative.
**Why.** The storyline needs a duty change; it is not a classification or tariff opinion.

## D-035 Compressed, reproducible outputs
**Decision.** Large facts are written as `.csv.gz` with a fixed gzip timestamp, so two runs produce byte-identical files.

## D-036 The ledger is derived from the subledgers
**Decision.** Every journal in `fact_gl_journal` comes from a subledger or a stated rule (see the header of `generator/ledger.py`). Journals are balanced when posted and kept at period, journal type, account and cost centre. Checks reconcile the ledger to receivables, payables, inventory, sales and services charges every month end.
**Why.** The reconciliations are what make the finance layer credible to a controller.

## D-037 Revenue on shipment month, invoicing through unbilled revenue
**Decision.** Product revenue is recognised in the order month from the sales facts, against unbilled revenue (2721). Invoices move the amount to receivables. Cost of sales follows the same month.
**Why.** Revenue and cost of sales match by month, and orders not yet invoiced at a month end show as a balance, as they would in practice.

## D-038 Goods received not invoiced, duty and import VAT
**Decision.** Inventory receipts are booked at landed cost against goods received not invoiced (2251) and duty payable (2481). Supplier invoices clear 2251. Import VAT is booked from the import declarations. Duty and import VAT are paid the month after; VAT returns settle two months after.
**Trade-off.** Simplified tax timing; not a description of Portuguese filing deadlines.

## D-039 Payroll rules
**Decision.** Base pay in `dim_employee` is the FY2026 level; FY2025 pay is 3.5% lower. Pay accrues in fourteen instalments: twelve monthly salaries and two allowances accrued monthly and paid with the June and November salaries. Employer social security 23.75%, workplace insurance 1%, employee social security 11% and income tax withholding 14% (flat simplification). Agency workers are paid through the agency supplier, not payroll. Training costs EUR 38 an hour.

## D-040 Opening balances, cash pool and dividends
**Decision.** The window opens with open customer and supplier invoices from late 2024, the inventory opening, the asset register net of depreciation, payroll liabilities for December 2024, FY2024 tax payable, EUR 4m cash and share capital; retained earnings balance the opening. Bank cash is swept to a group cash pool every month end, keeping EUR 3m at the bank, with 2% interest. The parent receives 80% of the prior year's net income every May.
**Why.** Working capital and cash look like an operating company's from the first month.

## D-041 Profitability calibration
**Decision.** Category gross margins were lowered by 12 points (to about 19.5% overall) and two group charges were added: a 3.5% trademark and distribution licence royalty on product sales, and a group management fee of about EUR 0.5m a month. EBITDA lands at about 9% of total revenue.
**Why.** With the M2 margins the entity earned an EBITDA of about 25%, which no distributor of this kind would report. Supersedes the margins in D-027.

## D-042 Year-end services charge correction (S08)
**Decision.** Each December, the services centre's cost (its own cost centres plus 85% of Maia rent and of the Maia share of energy, security and cleaning) is compared with what the other entities paid at catalogue rates. The external share of cost plus 5% minus the catalogue charges is the correction, split by each entity's share of charges. In FY2026 DE01, FR01 and NL01 dispute their part; disputed amounts are not booked. Catalogue rates were raised a further 50% so that FY2025 needs only a 2% correction; FY2026 needs 8.7% because cost grew with the pay increase while volumes stayed flat.

## D-043 Budgets and forecasts at FP&A line and cost centre
**Decision.** Budgets for FY2025, FY2026 and a FY2027 draft start from the base year's actuals per line and cost centre and apply the drivers in `seeds/budget_drivers.csv`. FY2026 has eleven monthly forecasts (1+11 to 11+1): actual months from the ledger, then the budget moved towards the year-to-date run rate, with cost of sales following revenue at the latest three-month ratio. Plans are stored in management sign.
**Why.** The outlook for FY2026 moves month by month (EBITDA from EUR 22.3m in the budget to EUR 24.1m in the 11+1 against EUR 24.7m actual), so forecast accuracy can be measured.
**Trade-off.** FY2025 has no forecasts, and the FY2025 budget is anchored on FY2025 itself because no FY2024 actuals exist.

## D-044 Ledger-based KPIs
**Decision.** Cost variance to budget (every team), revenue against budget (commercial teams and the entity), EBITDA margin, cash conversion cycle, services centre cost against budget and capex against budget are computed from the ledger, the budgets and the asset register. The cash conversion cycle target moves to 95 days (red 115), in line with a public hospital heavy portfolio.

## D-045 Contractual SLA thresholds and a computed centre SLA
**Decision.** A catalogue service meets its SLA when the month's value is on the good side of a contractual threshold halfway between the internal target and the red threshold. The month's value moves with the selling team's efficiency, so storylines that slow a team (S00, S02, S06, S09, S10) show up as missed SLAs. GBSL-SLA is computed from the share of catalogue SLAs met.
**Why.** Internal targets are stretch goals; contracts with the entities are set below them. With the internal target as the SLA, two thirds of services missed every month.

## D-046 Transitions that recover
**Decision.** The Nordic transition (S00) affects team efficiency with a curve that returns to zero at its end month, independently of the storyline's end value, which records what the computed SLA shows (96, 91, 92; recalibrated in D-055).
**Why.** Storyline end values double as effect sizes elsewhere (S02 ends better than it started, S13 keeps its gain). For a transition, the documented end value must not leave a permanent efficiency loss.

## D-047 Analytical views and the bridge method
**Decision.** Analysis reads views (`sql/views.sql`), not raw facts. EBITDA bridges split cost of sales into the margin effect of the revenue change at the base cost ratios and the change in each cost ratio applied to actual revenue, so purchase price and FX, duty, and inbound freight appear as separate steps and the bridge adds up exactly. Price, volume and mix use order lines as the volume unit.
**Trade-off.** Lines are a proxy for volume in a catalogue of thousands of items.

## D-048 Notebook outputs in the repository
**Decision.** Deep dives 01 to 06 are committed with outputs, always executed in public mode, and show people only in distributions. The standard team pack is committed without outputs; generated packs go to `reports/`, which git ignores, because demo-mode packs carry ratings and pay. Written findings are checked against the outputs when the notebooks are re-run.

## D-049 Outbound freight belongs to distribution; recalibration
**Decision.** Outbound freight invoices are charged to the dispatch cost centre in Matosinhos instead of transport planning in Maia. Removing about EUR 6m of freight from the services centre's cost meant lowering catalogue rates by 29% and the group royalty from 3.5% to 2% of product sales. Supersedes the figures in D-041 and D-042: FY2025 catalogue charges now almost exactly cover cost plus 5% (a 0.4% refund); FY2026 needs a 4.9% correction, of which EUR 0.32m is disputed. EBITDA is 8.5% of revenue in FY2025 and 8.2% in FY2026, and the FY2026 outlook in D-043 now reads EUR 20.5m in the budget, EUR 22.0m at 11+1 and EUR 22.6m actual.
**Why.** The notebooks showed outbound freight inside the services centre's cost, which inflated the year-end correction with costs that are PT01's own.

## D-050 Mode filtering happens in the data loaders
**Decision.** The app's Python loaders read `LIFEWITHIN_MODE` and decide which fields leave the database. Public mode emits no grade, salary, contract type, leave reason, absence or holiday hours and no individual evaluation; ratings leave only as a team distribution per semester. The person page shows a locked panel where the demo build shows those sections. The workflow builds public mode only and fails if any restricted field name appears in the built data files.
**Why.** Hiding fields in the browser would still publish them in the JSON. Filtering at the source means the public site cannot leak what it never received.

## D-051 App architecture
**Decision.** Observable Framework 1.13 with Plot, D3 and htl resolved from `node_modules` (no CDN), parameterised pages for sites, rooms, teams and people, and one JSON file per site and per team shared by all the pages beneath it. Floor plans are drawn to scale from the room and seat seeds in SVG. IBM Plex Sans ships as data URLs in `app/src/fonts.css`, generated by `app/scripts/build_fonts_css.py`, because Framework's CSS bundler has no loader for font files. Links built in JavaScript are relative to the page depth so the site works under a GitHub Pages project path.
**Trade-off.** About 840 static pages and 33 MB in `dist`, rebuilt in about two minutes. A server would be smaller but would need hosting the project does not otherwise require.

## D-052 Ratio KPIs are not capped at 100%
**Decision.** Productivity against standard, headcount fill, and revenue against budget may exceed 100% when computed from the data. Other percentages, and every synthetic or storyline value, stay between 0 and 100.
**Why.** The app showed the Picking team at 128% productivity after pick-to-light (S13) while its scorecard read 100%. The cap hid the very improvement the storyline describes.

## D-053 Finance pages and the year in review
**Decision.** Four finance pages (results, outlook, working capital and balance sheet, services centre cost to serve) and a year-in-review page read two loaders, `finance.json.py` and `review.json.py`. Both carry entity-level figures and aggregates only, so they are identical in public and demo modes. Every team page also gains a cost centre statement (actual against budget by FP&A line), a rework rate by activity and, for services teams, SLA met by entity and month.
**Why.** M6 closes the gap between the people view and the FP&A view: the same ledger is read top-down on the finance pages and bottom-up on each cost centre.

## D-054 The collections SLA measures collection effectiveness
**Decision.** The two collections services (SVC-O2C-05 and SVC-O2C-06) measure their SLA on collection effectiveness (COL-CEI) instead of days sales outstanding. The S01 narrative now says so.
**Why.** The team pages showed Collections South missing its SLA every month of 2026 because public hospitals paid late. That contradicted S01, whose point is that the customer and not the process causes the drift. An SLA should measure what the centre controls.
**Follow-up.** The thresholds themselves were recalibrated in D-055.

## D-055 SLA thresholds respect what each service delivered in normal running
**Decision.** A service's contractual threshold is the D-045 midpoint between target and red, unless the service fell short of that midpoint in FY2025 months of normal running. In that case the threshold is the weakest level it delivered in those months. Normal running means months in which the team's efficiency was within one point of its January and February 2025 level, before any storyline started. A team with fewer than three such months uses the whole of FY2025. The S00 storyline values and narrative were recalibrated to the result (100, 95.5, 99).
**Why.** Several synthetic SLA metrics sat on the midpoint, so services such as accounts payable cycle time met their SLA only 20 to 50% of the time in a year with no storyline. Nobody signs a contract the team cannot meet on an ordinary month. Anchoring on normal running keeps the storyline dips visible: the northern desks fall from 100% to about 60% of SLAs met in June and July 2025, and the centre dips to about 87% in April and June 2026.
**Result.** SLAs met across the centre: 98.3% in FY2025 and 95.1% in FY2026. Collections North remains the one weak service (about 60% in both years). Its collection effectiveness runs at the contractual threshold, which is a finding rather than a calibration error.

## D-056 Collateral is personal, bilingual and kept with the code
**Decision.** The one-pager and the demo script live in `collateral/` as Markdown in English and European Portuguese, with screenshots from the public build in `docs/img`. They name only Francisco Costa, link to his LinkedIn and GitHub, and repeat the all-rights-reserved terms. The demo script opens by framing the project as personal work and states that any further use needs a written agreement.
**Why.** Markdown renders on GitHub, travels with the code and can be exported to PDF when needed. Screenshots from the public build cannot leak person-level data. The framing protects both sides until an agreement exists.
