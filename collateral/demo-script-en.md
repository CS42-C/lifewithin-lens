# LifeWithin Lens: demo script (12 minutes)

For a live walkthrough in **demo mode**, on my own laptop. Start it with `$env:LIFEWITHIN_MODE = "demo"; npm run clear-data; npm run dev` in `app/` and open http://127.0.0.1:3000. Have the browser at full width and the month set to December 2026 unless the step says otherwise.

## Before you start (30 seconds)

> "This is a personal project, built in my own time on my own equipment and kept under my own GitHub account, with all rights reserved. Every company, person and number in it is synthetic. I built it to show what an operation's data can say when operations, people and finance sit in one model, and I'd like your view on whether it is useful for the kind of work we do with clients."

Keep that framing. Any use of the project beyond this conversation needs a written agreement first.

## 1. Europe (1.5 minutes)

- **Show:** the map and the KPI row. Drag the month back to January 2025 and press **Play**.
- **Say:** "LifeWithin Group has nine entities. Maia runs their finance, HR, IT and legal services; Matosinhos ships the goods. Line width is what each entity paid the centre that month."
- **Point at:** Sweden joining in April 2025, then the SLA heatmap below the map: the April 2026 dip is the ERP upgrade; June is the close slippage together with the supplier data backlog.
- **Then:** the storyline cards under the map change with the month. "Sixteen storylines are planted in the data, good and bad. Everything you see later is consistent with them."

## 2. Portugal (1 minute)

- **Click:** the dark Maia marker, which opens Portugal.
- **Show:** customer regions sized by revenue, pallets flowing from Matosinhos, the inbound gateways table (Leixões, Porto Airport, road from Spain) and the export table (Angola, Mozambique, Cabo Verde).
- **Say:** "Days sales outstanding for public hospitals goes from about 72 days to 94 by August 2026. Keep that in mind; we will find it again inside a team."

## 3. Maia floor plan (1.5 minutes)

- **Click:** Maia Campus, then **First floor**, then **Team KPI status**.
- **Say:** "Each square is a desk. Colour is the headline KPI of the team sitting there, this month."
- **Point at:** the red block in Order to Cash. That is Collections South.
- **Then:** switch to **Productivity against team** and hover two seats. "Now colour is each person against their team median."

## 4. Collections South (1.5 minutes)

- **Click:** the Order to Cash room, then Collections South.
- **Say:** "The team's headline KPI, DSO, is red at 109 days. But scroll to the services it sells to the entities: its SLA is measured on collection effectiveness, and it met almost every month. The dossier separates what the team controls from what it does not. The cause is the customer, which is storyline S01."
- **Point at:** the public hospital ageing chart and the cost centre statement at the bottom.

## 5. Picking and one person (2 minutes)

- **Go to:** Matosinhos, the Picking and Packing room, then Picking.
- **Say:** "Pick-to-light went live in October 2026. Lines picked per hour dipped in the go-live month and then rose from about 86 to 112."
- **Expect the question** about 128% productivity: "Productivity is earned minutes against worked minutes, and the standard minutes have not been re-timed after the go-live. A real operation would re-base the standards, productivity would return to about 100%, and the gain would show as a lower cost per line."
- **Click:** any name in the people table. Show work by complexity against the team median, right first time and skills. In demo mode, scroll to the semester evaluations and pay. "In the public version these sections are locked: the published data files do not contain them at all."

## 6. Finance (2.5 minutes)

- **Click:** Finance in the top bar.
- **Results:** move the month scrubber. "Income statement year to date, against budget and prior year, reconciled to every subledger." Then the **bridge**: "EBITDA beat budget by EUR 2.1m. The budget was cautious on purchase prices and the dollar (+4.5m); volume, customs duty after the tariff suspensions ended, and personnel took some of it back."
- **Outlook:** "The first forecast was 9.9% below the outcome; the forecast with eleven months of actuals was 2.7% below. The jump comes with the May forecast."
- **Cost to serve:** "The centre charged EUR 15.6m in FY2026. The year-end correction adds EUR 0.66m, of which Germany, France and the Netherlands dispute EUR 0.32m. That is S08, and it is a pricing conversation, not a quality one."

## 7. Year in review (1 minute)

- **Click:** FY2026 in review.
- **Show:** the timeline of the sixteen storylines, then the small charts tracing each one in its team's KPI. "Every storyline was planted in the generator, and every one is visible where a manager would look for it."

## 8. Close (1 minute)

> "The same model works on real data: an ERP extract, an HR system and a ticketing or warehouse system are enough to start. What I would like to know is whether you see a use for this approach with our clients, and if so, how you would like to take it forward, starting with an agreement on how the work can be used."

## Questions to expect

| Question | Answer |
|---|---|
| Is any of this real? | No. Companies, people and figures are generated by a seeded program. The structure follows how a services centre and a distribution warehouse actually work, and 60 integrity checks keep the numbers reconciled. |
| How long did it take? | Built in my own time over several weeks. Most of the time went into making the numbers agree across operations, people and finance, not into the screens. |
| Could it run on client data? | Yes. The model is the asset: the generator would be replaced by extracts from the client's systems. A first version on one process (for example order to cash) is the sensible start. |
| Why not Power BI? | It could be rebuilt in Power BI on the same model. A static web app was chosen so the project can be shared as a link, with no licence and no server. |
| Why is Collections North weaker than South? | Its collection effectiveness runs at its contract threshold in both years, so it meets the SLA only about 60% of the time. It is left in on purpose as a finding to investigate. |
| Who can see person-level data? | Only the demo build on my machine. The public build publishes grades, pay and absence only as team distributions, and a check in the build fails if a restricted field appears. |
