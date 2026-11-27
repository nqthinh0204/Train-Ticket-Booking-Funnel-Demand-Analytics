# Train Ticket Booking Funnel & Demand Analytics

End-to-end analysis of an online train-ticket booking journey: from raw event tracking data to a cleaned dataset, a 3-page Power BI dashboard, and actionable product/marketing recommendations.

**Stack:** Python (pandas) · Power BI (Power Query, DAX) · Data cleaning & validation · Funnel analysis

> The dataset is anonymized, proprietary event-level data and is **not included** in this repository. All figures below come from the analysis of that data (Mar 1 – Apr 24, 2026).

## Business questions
1. What does the data say about how users search for and book train tickets?
2. Where do users drop off, and which segments convert best?
3. What problems and opportunities should Product and Marketing prioritize?
4. Which actions and KPIs would improve conversion?
5. What are the data limitations and follow-up questions?

## Data at a glance
- ~397K tracking events, ~114K devices, ~4.9K orders (2.6K paid), web platform only
- Each row is one event (view, trip select, seat select, payment...), not one order, so analysis is done at device and order level

## Approach
**1. Data quality audit** (`01_audit.py`): found 1,030 duplicate rows (0.26%), 4.1% events without `device_id`, inconsistent free-text place names (1,000+ variants, different naming between search and payment screens), placeholder station codes, search dates earlier than event dates (3.4%), and incomplete checkout tracking (1,748 of 2,561 paid orders have a checkout event).

**2. Cleaning & standardization** (`02_clean.py`): de-duplication, Unicode/whitespace/tone-mark normalization, mapping free-text place names to province level (data-driven mapping from trip records plus a manual dictionary, with a review list for unmapped names), parsing nested JSON fields (prices, seat availability, sort/filter, search results), and feature engineering (lead time, hour, weekday).

**3. Analytical marts** (`03_marts.py`): device-level funnel flags, order table, route, lead-time and coupon summaries exported as small CSVs for Power BI.

**4. Dashboard** (Power BI): 3 pages: Overview & Funnel, Routes & Timing, Product & Coupon.
page 1: 
<img width="1019" height="578" alt="image" src="https://github.com/user-attachments/assets/efc82300-9c69-4a69-a8f2-41b0336d9ccc" />
page 2:
<img width="1019" height="579" alt="image" src="https://github.com/user-attachments/assets/86c76bf9-97a1-47a4-b87e-89c8b5cea634" />
page 3: 
<img width="1017" height="570" alt="image" src="https://github.com/user-attachments/assets/3501daab-b8db-42cd-8055-23ba4efe84d6" />

## Key findings
- **Funnel:** only 1.84% of devices that view route results complete payment; the largest drop (69%) is between viewing routes and selecting a trip.
- **No-result searches:** 24.3% of route views return zero trips.
- **Round-trip vs one-way:** round-trip converts less (1.13% vs 1.76%), mainly dropping at the passenger-information step (19.6% continue vs 45.0%).
- **Lead time:** searches made 0–7 days before departure convert 2.3–2.4x better than 8–30 days.
- **Routes:** Da Nang → Hue converts at 2.35% of views, while long routes from Hanoi convert at 0.40–0.43%.
- **Product usage:** nearly all users keep the default sort (85K events vs 346 for lowest price).
- **Coupons:** 70.9% vs 67.8% payment rate (776 vs 1,918 devices): small difference, needs an A/B test.

## Recommendations
Reduce no-result searches (suggest nearest dates/routes), test price-first sorting and price highlighting, remarket to near-departure demand, simplify the round-trip flow, A/B test coupons, and fix checkout tracking. Each is tied to a KPI (no-result %, trip-selection rate, orders per 1,000 views by lead time, round-trip conversion, tracking coverage).

## Limitations
No session ID (funnel is device-based), 241 devices paid without a payment-method event, no failed-payment status, no revenue data, ~8 weeks only, and descriptive analysis only (no causal claims).
