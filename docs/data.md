# Data

All data in LifeWithin Lens is synthetic. CSV seeds in `seeds/` are the source of truth; `python -m generator` derives everything else into `data/` (never committed), builds `data/lifewithin.duckdb` and runs the integrity checks in `sql/checks.sql`. Any failed check stops the build.

| Parameter | Value |
|---|---|
| Seed | 20261231 |
| Window | 2025-01-01 to 2026-12-31 (FY2025 and FY2026) |
| Snapshot | 2026-12-31 |
| Mode | `LIFEWITHIN_MODE=public` (default) or `demo` |

## Seeds

| File | Table | What it holds |
|---|---|---|
| `entities.csv` | dim_entity | The nine group entities. PT01 is modelled in full; the rest in summary |
| `sites.csv` | dim_site | Maia Campus and Matosinhos Logistics Platform, with floor plate sizes |
| `map_points.csv` | dim_map_point | Port, airport, Portuguese customer regions and export destinations |
| `rooms.csv` | dim_room | 24 rooms (departments) with floor, position and size in metres, head role and reporting room |
| `teams.csv` | dim_team | 69 teams with headcount target, metric family, track, shift pattern, delivery model and language desks |
| `roles.csv` | dim_role | Role ladder per track and the title patterns in EN and PT |
| `grades.csv` | dim_grade | Pay bands G1 to G9 (annual gross base, EUR) |
| `metric_dictionary.csv` | dim_metric | 7 common metrics and 3 to 4 metrics for each of 58 families, each with definition, unit, direction, target and red threshold |
| `metric_overrides.csv` | map_metric_override | Team-specific targets, each with a reason |
| `work_types.csv` | dim_work_type | One work type per family with standard minutes and mix by complexity |
| `gbs_service_catalogue.csv` | dim_gbs_service | 48 services sold by the services centre: driver, unit rate, markup and SLA metric |
| `chart_of_accounts.csv` | dim_account | SNC-inspired analytical chart of accounts |
| `fpa_lines.csv` | dim_fpa_line | P&L and balance sheet reporting lines |
| `seasonality.csv` | ref_seasonality | Monthly factors for revenue by segment, volumes, absence and allowance months |
| `storylines.csv` | ref_storyline | The planted storylines (see below) |
| `product_categories.csv` | dim_product_category | 9 categories with accounts, storage, HS heading, illustrative duty rate and suspension, origin mix, margin, line value and segment mix |
| `customer_segments.csv` | dim_customer_segment | Public hospitals, private laboratories, academic and export: revenue share, customer count, terms, payment delay, order size, channels, growth |
| `customer_regions.csv` | ref_customer_region | Portuguese regions (including the islands) and export destinations with weights and transit |
| `fx_rates.csv` | ref_fx_rate | Synthetic EURUSD actual and budget rates per month |
| `training_courses.csv` | dim_course | 23 courses: mandatory, role, leadership, language and the 2026 learning academy |
| `skills.csv` | dim_skill | 11 skills: core, warehouse, language, leadership and domain |
| `carriers.csv` | dim_carrier | Domestic, international road, sea and air carriers with lanes and base rates |
| `logistics_tariff.csv` | dim_logistics_service | Contract logistics services Matosinhos sells to ES01 |
| `opex_suppliers.csv` | dim_supplier | Recurring service suppliers (including the two group charges) with account, cost centre, frequency and amount |
| `fixed_assets.csv` | dim_fixed_asset | Asset register with cost, life, cost centre, whether the capex was budgeted, and linked storyline |
| `budget_drivers.csv` | ref_budget_driver | Budget assumptions per fiscal year: growth by segment, FX, pay increase, inflation, duty suspension, services volume |

## Generated tables

| Table | Rows | Notes |
|---|---|---|
| dim_date | 730 | Working days, working day of month and the 13 national holidays a year |
| dim_employee | about 745 | 600 active at the snapshot plus leavers from FY2025 and FY2026 |
| dim_seat | about 630 | Desks and stations with x and y in metres on the floor plate |
| dim_cost_centre | 96 | Entity, sites, rooms and teams |
| dim_customer | 676 | Fictional customers by segment and region, with channel, terms and account manager |
| dim_supplier | 64 | Goods suppliers by origin, carriers and recurring service suppliers |
| fact_attendance_month | about 14,000 | Contracted, vacation, absence, overtime, training, worked and productive hours per person and month |
| fact_work_month | about 42,000 | Items, earned minutes, worked minutes and rework per person, month and complexity |
| fact_training | about 6,000 | Course sessions with date, hours and status |
| fact_skill_semester | about 14,500 | Skill level 1 to 4 per person and half year |
| fact_evaluation | about 2,300 | Half-year evaluations with scores, rating, potential and the work statistics behind them |
| fact_sales_month | about 125,000 | Customer by category by month: lines, gross, discount, net, purchase cost, duty, inbound freight, standard cost |
| fact_order | about 136,000 | Order headers with channel, lines, value, ship, promised and delivered dates and shipment |
| fact_ar_invoice | about 136,000 | Customer invoices with VAT, due and paid dates, disputes and the S01 settlement |
| fact_inventory_month | 216 | Inventory roll-forward per category with DIO and the landed cost split of purchases |
| fact_shipment | about 19,000 | Inbound (imports with customs, EU arrivals) and outbound (domestic runs, island sailings, exports, trucks to Spain) |
| fact_ap_invoice | about 39,000 | Supplier invoices: goods, inbound and outbound freight, services; touchless, PO match, posting, payment, discounts |
| fact_service_month | about 9,200 | Services centre quantity, rate, markup, charge and SLA per service, entity and month |
| fact_logistics_charge | 120 | Logistics tariff charges to ES01 |
| fact_metric_month | about 16,900 | Every applicable KPI for every team and month with target, status and source |
| fact_gl_journal | about 13,200 | General ledger by period, journal type, account and cost centre (debit positive) |
| dim_scenario | 15 | Actual, three budgets and eleven FY2026 forecasts |
| fact_plan | about 38,000 | Budgets and forecasts by period, FP&A line and cost centre (management sign) |
| fact_service_trueup | 16 | Year-end correction of services centre charges per entity and year |

Large facts are written as `.csv.gz`.

### How people are generated
- Each team draws from its own random stream (D-013). The role mix depends on the track: office, warehouse or leadership.
- The first person in a team is its lead. In each room's home team, the first person is the room head. Large home teams get a second lead (D-011).
- Nationality follows the language desks of the team: northern desks are staffed mostly by native speakers, southern desks partly.
- Tenure, pay inside the grade band, contract type and part-time status are drawn per person. Native speakers on language desks earn a premium.
- Attrition runs at about 11% a year in offices, 16% in the warehouse and 5% in leadership. Each leaver is replaced by a current employee who joined between 20 and 110 days later.
- Storylines S00, S05 and S14 shape the hiring history (see below).

### How the business is generated (M2)
- **Sales.** Each customer gets a size within its segment and a category mix. Monthly sales follow segment seasonality, FY2026 growth and the storylines (S05, S09, S10, S03 price increase). Purchase cost is set at the budget EURUSD rate and moves with the actual rate (S04); duty applies to non-EU supply unless suspended (S03); inbound freight follows S11.
- **Orders and deliveries.** Each customer-month is split into orders. Mainland orders travel on daily domestic runs per region and carrier; island orders wait for the weekly sailing from Leixões; export orders sail on Fridays and need proof of exit.
- **Receivables.** One invoice per shipped order. Payment delay depends on segment and customer; public hospitals drift with S01 and most of their overdue balance is settled on 20 October 2026.
- **Inventory and purchases.** Closing inventory follows target days per category (reduced by S07), so purchases are what is needed to reach it. Purchases become inbound shipments (sea, air or road by origin and storage) with customs data for imports, and supplier invoices.
- **Payables.** Touchless rate, PO matching and posting time follow S02; unmatched invoices are blocked before payment, so late payments rise and early payment discounts are lost.
- **Services centre.** Volumes come from fact_work_month; PT01 quantities come from PT01's own facts where they exist (D-031).
- **KPIs.** See D-032 for computed, storyline and synthetic values.

### How the finance layer is built (M3)
- **Ledger.** Journals from every subledger plus opening balances, payroll, VAT, customs, depreciation, the cash pool, income tax and dividends (D-036 to D-040). The trial balance is zero every month and the ledger reconciles to receivables, payables, inventory, sales and services charges.
- **Profitability.** FY2025 revenue EUR 269m (product sales EUR 254m), gross margin about 19.5%, EBITDA 8.5%; FY2026 EBITDA 8.2% (D-041, D-049).
- **Year-end correction.** FY2025 a 0.4% refund on catalogue charges, booked and settled in January 2026. FY2026 +4.9%, of which the DE01, FR01 and NL01 parts (EUR 0.32m) are disputed and not booked (S08, D-042, D-049).
- **Budgets and forecasts.** FY2026 EBITDA: budget EUR 20.5m, forecasts rising to EUR 22.0m by 11+1, actual EUR 22.6m. Revenue misses the budget by about EUR 7m while the weaker dollar lowers cost of sales by more (D-043).

## Storylines

| ID | Year | Storyline | Polarity | Primary metric | Baseline, peak, end |
|---|---|---|---|---|---|
| S00 | 2025 | Nordic transition into Maia | mixed | GBSL-SLA | 100, 95.5, 99 |
| S01 | 2026 | Public hospital DSO drift | bad | COL-DSO | 95, 130, 110 |
| S02 | 2026 | Supplier master data backlog | bad, then good | AP-TOUCHLESS | 62, 34, 65 |
| S03 | 2026 | Tariff suspensions expire | bad | COM-GM | 22, 19.4, 21.2 |
| S04 | 2026 | USD weaker than budget | good | EURUSD | 1.08, 1.17, 1.14 |
| S05 | 2026 | Commercial vacancies | mixed | ALL-HC | 100, 78, 100 |
| S06 | 2026 | Close slippage | bad, then good | GL-CLOSE | 4, 6, 3 |
| S07 | 2026 | Inventory working capital programme | good | INV-DIO | 63, 50, 50 |
| S08 | 2026 | Year-end services charge dispute | bad | ICO-DISP | 2, 7, 7 |
| S09 | 2026 | Tender review backlog | bad | TND-BACKLOG | 8, 31, 9 |
| S10 | 2026 | ERP upgrade order backlog | bad | ORD-LT | 3.5, 11, 3.6 |
| S11 | 2026 | Summer freight rate spike | bad | TRP-COST | 45.5, 58.7, 47.5 |
| S12 | 2026 | Cold room compressor failure | bad | CLD-WO | 4, 68, 4 |
| S13 | 2026 | Pick-to-light go-live | good | PIC-LPH | 88, 112, 112 |
| S14 | 2026 | Night-shift retention | bad | ALL-ATT | 15, 25, 17 |
| S15 | 2026 | Learning academy | good | ALL-TRN | 16, 28, 25 |

Values for storylines whose metric is computed from the facts were set to what the generator produces (D-033). S03 values are the gross margin of the two affected categories, S14 values are for picking.

Where each storyline shows up:
- People history (M1): S00 growth hires, S05 commercial leavers replaced only in the third quarter of 2026, S14 late and night shift leavers.
- Team efficiency and errors (fact_work_month): S00, S02, S06, S09, S10, S12, S13.
- Business facts: S01 (receivables), S02 (payables), S03 and S04 (cost of sales), S05, S09 and S10 (sales), S07 and S12 (inventory), S11 (freight).
- Training: S15 (learning academy sessions and faster ramp-up for joiners from February 2026).
- KPIs: storyline values for S01, S06, S08 and S09 metrics, and S02 for the group-wide AP teams.
- Ledger: S08 (fact_service_trueup and the December correction), S04 (FX differences on USD payments), S12 and S13 capex in the asset register.

## Integrity checks

60 rules in `sql/checks.sql`.
- **C01 to C26 (organisation and dictionaries):** headcount against targets, one head per room and one lead per team, reporting lines and roots, pay inside bands, seats inside rooms and not shared within a shift, room overlaps, employment dates, metric dictionary consistency, catalogue coverage, the FP&A line hierarchy, the calendar, storylines and the cost centre tree.
- **C27 to C45 (facts):** sales arithmetic, orders against sales, one invoice per shipped order, receivable dates, inventory roll-forward and cost of sales, payable sequence and goods value, customs fields by trade flow, orders on shipments, work and attendance arithmetic, activity only while employed, evaluation calibration, skills never falling, service charge arithmetic and scope, KPI status and coverage, and the main storylines being visible in the data.
- **C46 to C55 (finance):** trial balance, ledger against receivables, payables, inventory, sales and services charges, internal allocations and cost per FTE, forecast actual months against the ledger, plan completeness and forecast landing, the year-end correction and the S08 dispute, the cash sweep and accumulated depreciation.
- **C56 to C60 (analytical views):** the balance sheet balances, every EBITDA bridge and price-volume-mix split adds up, team costs in the views match the ledger, and every view returns rows.

## Analytical views (M4)

Defined in `sql/views.sql` and built with the database. Management sign throughout the P&L views.

| View | What it answers |
|---|---|
| vw_pl_actual, vw_pl_scenarios, vw_pl_summary | Actual and planned P&L by period, line and cost centre; revenue, gross margin, EBITDA, EBIT and net income by scenario |
| vw_outlook_evolution | Full-year FY2026 outlook by forecast version and its error against the actual |
| vw_ebitda_bridge | EBITDA bridges: FY2025 and FY2026 against budget, FY2026 against FY2025 |
| vw_price_volume_mix | Product revenue change FY2026 against FY2025 split into price, volume and mix by category |
| vw_balance_sheet | Month-end balance sheet with the result of the period carried into equity |
| vw_working_capital, vw_ar_ageing, vw_ap_month | DSO (all and public hospitals), DIO, DPO, cash conversion cycle, receivables ageing, payables process rates |
| vw_team_month, vw_person_month, vw_person_profile | Headcount, absence, volumes, productivity, first time right and cost per team and month; the same per person, with comparison to the team median; a profile per person |
| vw_service_entity_month, vw_cost_to_serve | Services centre charges and SLAs per entity; cost to serve including the year-end correction |
| vw_shipment_month | Shipments, pallets, freight, duty and customs performance by flow and mode |
| vw_kpi_scorecard, vw_storyline_trace | Green, amber and red counts and the headline KPI per team and month; the primary metric of each storyline over time |

## Notebooks (M4)

In `analysis/`, run with `python -m analysis.run_notebooks`.

| Notebook | Question |
|---|---|
| 00_standard_team_pack | Parameterised pack for one team: card, KPI scorecard, work and productivity, headcount and cost, people, storylines |
| 01_results_and_outlook | Why FY2026 beat the EBITDA budget while missing revenue, and how early the forecasts saw it |
| 02_working_capital | What drove the cash conversion cycle, and which part was the customer and which the process |
| 03_procure_to_pay | How the supplier master data backlog reached cash and the P&L |
| 04_services_centre | What each entity pays and gets, and why the FY2026 correction is disputed |
| 05_logistics_platform | Pick-to-light, freight, the cold room failure and customs |
| 06_people | Productivity by complexity, evaluations, attrition and learning |

Deep dives 01 to 06 are committed with their outputs, always executed in public mode. Team packs go to `reports/teams/<mode>/` (ignored by git) as notebooks and HTML without code.

## The app (M5)

The app in `app/` reads `data/lifewithin.duckdb` through four Python loaders in `app/src/data/`, each run once per parameter at build time:

| Loader | Output | Content |
|---|---|---|
| `global.json.py` | one file | Entities, sites, rooms, teams with their headline KPI, team months, services centre charges and SLAs by entity, logistics billed to Spain, trucks to Spain, PT01 monthly results against budget, working capital, revenue by region, outbound and inbound flows, storylines |
| `geo.json.js` | one file | European countries from world-atlas (1:50m), with the nine LifeWithin countries flagged |
| `site/[site].json.py` | MAI, MAT | Rooms, teams, seats, people in post and each person's productivity against the team median by month |
| `team/[team].json.py` | 69 files | Team, KPI definitions with overrides, metric months, work by complexity, people and their monthly output, attendance, skills, training, rating distribution, services charged by entity, contract logistics, storylines and domain blocks by team family. Demo mode adds grade, pay, contract, absence and individual evaluations (D-050) |

| `finance.json.py` | one file | P&L by scenario, month and FP&A line (actual, three budgets, eleven forecasts), year totals by room, outlook evolution, EBITDA bridges, price-volume-mix, working capital, receivables ageing, payables processing, balance sheet, cost to serve by entity and process |
| `review.json.py` | one file | Storyline traces, KPI health across all teams by month, team movers FY2026 against FY2025, joiners and leavers by reason, training hours by category |

Team files also carry the cost centre statement (D-053).

Pages: `index` (Europe), `portugal`, `finance/` (results), `finance/outlook`, `finance/working-capital`, `finance/cost-to-serve`, `review`, `site/[site]`, `room/[room]`, `team/[team]` and `person/[team]/[person]`. Every page has a month scrubber that moves through the 24 months.
