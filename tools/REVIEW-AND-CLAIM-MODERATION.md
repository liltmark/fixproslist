# FixProsList — Review & Claim Moderation (Stage 3, 2026-12-11)

Submissions from `/leave-a-review/` and `/claim-your-listing/` arrive by email at
**info@fixproslist.com** (FormSubmit, same route as Post-a-Job / Add-Your-Business).
Nothing is auto-published. No review, rating, badge or AggregateRating schema may
appear on the site until the checks below pass.

## Review submissions — subject "New REVIEW submission - FixProsList"
1. Match the review to a real job/quote record (Post-a-Job entry, quote request,
   call log, or the job reference the reviewer gave). No match = do not publish;
   email the reviewer once asking for the job date/how they found the pro.
2. Check the business exists on FixProsList and the service/city fit the job.
3. Reject: reviews from the business itself, competitors, paid/incentivised
   reviews, abuse, personal data (phone numbers, addresses) in the text.
4. Publish approved reviews on the listing page with first name, city, date,
   star rating and the reviewer's own words (typos may be fixed; meaning never
   changed). Only then may `Review`/`AggregateRating` schema be added to that
   page, computed from the published reviews only.
5. Keep the submission email as the consent record.

## Claim requests — subject "New CLAIM request - FixProsList"
1. Verify authority by at least one of: email from the business domain, a call
   to a phone number already publicly associated with the business, or a public
   licence/registration record matching the contact. A form submission alone
   never verifies anyone.
2. Only after verification: add a "Claimed" badge to the listing, apply the
   owner's confirmed updates (real phone, services, area, hours, website),
   and record who verified it and how.
3. If verification fails or goes unanswered, nothing on the profile changes.
4. Disputes: freeze the badge until ownership is re-verified.

## Metrics to track
Claim requests received/verified, reviews received/published/rejected,
GA4 events `review_submit` and `claim_submit`, listing-page call clicks.
