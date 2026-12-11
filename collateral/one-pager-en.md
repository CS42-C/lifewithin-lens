# LifeWithin Lens

**Every team, every person, every euro.**

LifeWithin Lens follows one company from a map of Europe down to a single person at a single desk, and shows the work, the performance and the money at every level on the way. It is a working example of what an operation's own data can show when operations, people and finance are read as one model.

![The group on a map of Europe: services flowing from Maia, goods flowing from Matosinhos](../docs/img/europe.png)

## The question it answers

What does each team actually do, how well does it do it, what does it cost, and what does that do to the company's results?

Most organisations can answer each part separately: operations have their KPIs, HR has its headcount, finance has its P&L. The answers rarely meet. Here they share one model, so a late-paying customer segment, a backlog in supplier master data or a new picking system can be followed from the team that feels it to the line of the income statement that shows it.

## What you can see

- **Two years, month by month.** FY2025 and FY2026 for a fictional laboratory and diagnostics distributor: a group services centre of 400 people in Maia serving nine European entities, and a logistics platform of 200 people in Matosinhos. A month scrubber moves every page through the 24 months.
- **From the map to the desk.** Europe, Portugal, two sites drawn as floor plans, 24 rooms, 69 teams and a page for every person.
- **Every team in its own terms.** Lines picked per hour in the warehouse, clearance hours at customs, days sales outstanding in collections, close days in accounting, with targets, thresholds and 24 months of history. 188 metrics in all.
- **The money behind the work.** An income statement and balance sheet reconciled to every subledger, a budget, eleven monthly forecasts and a draft budget for the next year. Every team has its own cost centre statement, and every services centre charge to the nine entities is visible, along with the service levels behind it.
- **Sixteen storylines, good and bad.** A customer segment that pays later, a backlog of supplier data, tariff suspensions ending, a compressor failure in the cold rooms, a pick-to-light go-live. Each one is traced through the data where a manager would see it.

![Maia services centre floor: each square a desk, coloured by its team's headline KPI](../docs/img/maia-floor-plan.png)

## A few things the data shows

- FY2026 EBITDA of EUR 22.6m against a budget of EUR 20.5m. The first forecast of the year was 9.9% below the outcome; the forecast with eleven months of actuals was 2.7% below.
- Public hospitals stretched payments from February 2026: days sales outstanding rose from 72 in January 2025 to 94 in August 2026. The collections team met almost all of its service levels throughout, because the cause was the customer and not the process.
- The pick-to-light go-live in October 2026 cost a few points in the go-live month, then lifted lines picked per hour from about 86 to 112 by December.
- The services centre met 98% of its service levels in FY2025 and 95% in FY2026, with dips in April and June 2026 that each have a cause.

![Team dossier: the Picking team's scorecard in December 2026](../docs/img/team-dossier.png)

## How it is built

A seeded generator writes two full years of transactions: 136,000 customer orders, 39,000 supplier invoices, 19,000 shipments, monthly work and attendance for 745 people. A DuckDB model turns them into a general ledger, plans and 17,000 monthly KPI values, and 60 integrity checks fail the build if any number stops reconciling. Six analytical notebooks study the results, and a static web app built with Observable Framework presents them. A public mode publishes only team-level views of grades, pay and absence; a separate demo mode, never published, shows the person-level detail.

## What it means for your organisation

The same approach works on real data: an ERP extract, an HR system and a ticketing or warehouse system are enough to start. The value is not in any single chart. It is in a model where operations, people and finance agree, so a question asked at one level can be answered at every other level.

---

All companies, people and figures in LifeWithin Lens are synthetic. Built by Francisco Costa on his own time and equipment. All rights reserved: no use without written authorisation.

**Francisco Costa** · [linkedin.com/in/francscosta](https://www.linkedin.com/in/francscosta/) · [github.com/CS42-C](https://github.com/CS42-C)
