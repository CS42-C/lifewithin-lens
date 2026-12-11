# LifeWithin Lens

**Every team, every person, every euro.**
*Cada equipa, cada pessoa, cada euro.*

LifeWithin Lens follows one company from a map of Europe down to a single person at a single desk, and shows the work, the performance and the money at every level on the way.

> Status: M7 done. The app, the analysis and the collateral are complete. See [docs/milestones.md](docs/milestones.md).

## The business question

What does each team in a shared services and logistics operation actually do, how well does it do it, what does it cost, and what does that do to the company's results?

## The company

LifeWithin Group is a fictional European distributor of laboratory consumables, diagnostic reagents and instruments, with nine entities. The lens focuses on **LifeWithin Portugal S.A.**, one legal entity with two sites:

- **Maia Campus** (400 people). The group services centre covers order to cash, procure to pay, record to report, treasury, hire to retire, IT, legal and regulatory services, master data and supply chain services for all nine entities. The Portuguese head office sits in the same campus.
- **Matosinhos Logistics Platform** (200 people). The Iberian and Atlantic distribution hub next to the port of Leixões, serving Portugal, Spain, the Azores and Madeira, and export markets in Angola, Mozambique and Cabo Verde.

All companies, people and figures are synthetic.

![Europe: services flowing from Maia, goods flowing from Matosinhos](docs/img/europe.png)

## How you navigate it (from M5)

1. **Europe**: the nine entities, the services flowing from Maia and the goods flowing from Matosinhos, month by month.
2. **Portugal**: the two sites, the port, the airport and customers by region.
3. **Site**: blueprint floor plans. Maia as office floors, Matosinhos laid out as the warehouse actually works.
4. **Room**: each department with its teams at their seats.
5. **Team dossier**: KPIs, work mix by complexity, people, cost against budget and the team's own operational data.
6. **Person dossier**: role, skills, training, workload by complexity against the team median, quality, objectives and evaluation history.

| | |
|---|---|
| ![Maia services centre floor coloured by each team's headline KPI](docs/img/maia-floor-plan.png) | ![Matosinhos warehouse floor with docks and racking](docs/img/matosinhos-floor-plan.png) |
| ![Team dossier: Picking](docs/img/team-dossier.png) | ![Person dossier](docs/img/person-dossier.png) |
| ![FY2026 outlook by forecast version](docs/img/finance-outlook.png) | ![FY2026 storylines on one timeline](docs/img/year-in-review.png) |

To present it, see [collateral](collateral/README.md): a one-page overview and a twelve-minute demo script, each in English and Portuguese.

Two build modes: **demo** (everything, local only) and **public** (published; individual grades and pay only as team distributions).

## What is inside

| Layer | Contents |
|---|---|
| Seeds (source of truth) | Entities, sites, rooms, 69 teams, roles and grades, a metric dictionary of 188 metrics, a 48-service catalogue, an SNC-inspired chart of accounts, seasonality and 16 planted storylines |
| Generator | Seeded Python, one random stream per team, two complete fiscal years (FY2025 and FY2026): 745 people, 136,000 orders and invoices, 39,000 supplier invoices, 19,000 shipments, 17,000 monthly KPI values |
| Model | DuckDB star schema: a general ledger reconciled to every subledger, budgets FY2025 to FY2027 and eleven monthly FY2026 forecasts, with 60 integrity checks that fail the build |
| Analysis | 18 analytical views; Jupyter: a parameterised pack for every team and six deep dives (results and outlook, working capital, procure to pay, services centre, logistics, people) |
| App | Observable Framework, Plot and D3, static: Europe and Portugal maps, blueprint floor plans for both sites, 24 rooms, 69 team dossiers and a page for every person, with a month scrubber across FY2025 and FY2026; finance pages for results, outlook, working capital and cost to serve; and a FY2026 year in review. Deployed to GitHub Pages in public mode |

## Run it

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m generator
```

For the notebooks:

```powershell
pip install -r requirements-analysis.txt
python -m analysis.run_notebooks deep-dives
python -m analysis.run_notebooks team-packs                       # every team, into reports/teams/public
$env:LIFEWITHIN_MODE = "demo"; python -m analysis.run_notebooks team-packs --team MAT-PCK-PIC
```

For the app (Node 20 or later), after running the generator:

```powershell
cd app
npm ci
npm run dev                                   # preview on http://127.0.0.1:3000, public mode
$env:LIFEWITHIN_MODE = "demo"; npm run clear-data; npm run dev   # demo mode, never deployed
npm run build                                 # static site in app/dist
```

Run `npm run clear-data` whenever the generator has run again or the mode changes, so Framework does not reuse cached loader output.

The generator writes to `data/` (not committed), builds `data/lifewithin.duckdb` and runs every check in `sql/checks.sql`. It exits with an error if any check fails. Set `$env:LIFEWITHIN_MODE = "demo"` for a demo build.

## Documentation

- [docs/data.md](docs/data.md): seeds, generated tables, storylines and checks
- [docs/decisions.md](docs/decisions.md): decision log
- [docs/milestones.md](docs/milestones.md): plan and status

## Licence

All rights reserved. No use without prior written authorisation. See [LICENSE](LICENSE).

Built by Francisco Costa · [github.com/CS42-C](https://github.com/CS42-C)
