# Course buying agent

The Save8 internship brief motivates the experiment. No affiliation, live inventory or merchant coverage is implied.

Ask Auto for the cheapest Python course under ₹900 or check Lowest eligible price first in Resource Explorer. Eligible offers are compared using mandatory fees plus the listed price after one qualifying fixed INR discount. A discount cannot exceed the listed price. The highest valid discount wins. Minimum spend uses the pre-fee listing price. Expiry is inclusive on the server date. Only include unconditional offers with no payment, membership or account restrictions. Verify at checkout. No coupon is submitted to a merchant.

Use python evaluation/fixture.py to inspect the input format. Replace every synthetic listing with an approved, sourced offer before publishing. Keep fees and discounts in whole rupees. Use HTTPS sources. Missing fees default to zero, so confirm mandatory charges before import. Replace the snapshot and recreate the API container on refresh. Eligibility excludes listings older than 30 days, conflicting records and non-INR prices.

Run python evaluation/checkout.py to compare two policies on nine fixed synthetic decisions. The previous fit ranking using listed prices got 5/9 provider and total pairs correct. Fee and coupon calculation with price-first sorting got 9/9. This measures a combined change on hand-labelled cases. It does not measure live savings or generalization. Before release compare both policies on consented, held-out requests with checkout evidence, record incorrect eligibility and total-price errors, and review failures by merchant and offer type. These cases do not use the public merchant listings or private user data.

## Provider price refresh

The bundled service reads backend/offers.json. Its approved sources are HCL GUVI and Simplilearn SkillUp. The refresh loop runs at startup and hourly while awake. Each URL is attempted at most once per day while the Redis lock survives. A cache restart may cause a fresh attempt. The app checks robots rules, limits response size, rejects redirects and expects the reviewed name in Course JSON-LD with a single unambiguous INR price. Only prices are refreshed. Manually recheck hours, certificates, language and prerequisites when the course changes.

A missing update retains the last dated price. Rows older than 30 days are excluded from ranking. Prices are advertised prices. Promotions requiring login, card rewards, unknown taxes and checkout-only codes are outside this feed. No synthetic coupons are applied to these offers. The nine-case experiment above uses separate test fixtures.

The hosted /api/health endpoint returns 503 after five minutes without successful worker progress. Render uses it for service health checks. The workspace sends email on failures. Use /api/status for the deeper Redis, database and queue checks. Verify actual notification delivery during an authorized staging outage, avoiding deliberate impact on public users.
