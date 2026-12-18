# ThinkSheet: launch stack research (18 Dec 2026)

Status labels: VERIFIED = read on an official page or in several matching sources. REPORTED = one or two secondary sources (blogs, vendor pages). UNKNOWN = not found. Prices change often. Confirm each one on the vendor's own page before paying.

## 1. The one decision that changes everything

**Where is the business and its bank account: India or UAE?**
- UPI, Indian cards and UPI AutoPay need an Indian gateway (Razorpay and similar). Those need an Indian PAN and an Indian bank account. (VERIFIED: Razorpay lists proprietor PAN, address proof, bank account and IFSC.)
- A UAE or other non-Indian account cannot take UPI directly. Stripe's own docs say it is invite-only for Indian businesses. Stripe's UPI page lists the US as a business location. UAE availability: UNKNOWN. Check Stripe's country list.
- Parents in India pay by UPI. Parents abroad pay by card. Many families need both.

Two workable set-ups:
| Option | Takes UPI | Takes foreign cards | Tax and chargebacks | Cost |
|---|---|---|---|---|
| A. Razorpay (Indian proprietor or company) | Yes, plus UPI AutoPay | Yes, international cards | You handle GST and refunds | About 2% + 18% GST domestic; about 3% + GST international cards (REPORTED) |
| B. Merchant of record (Paddle or similar) | UNKNOWN: check | Yes | They collect and pay sales tax and take chargebacks | About 5% + 50 cents (REPORTED) |

Recommendation: start with A for India (UPI is the point), and add a card-only option for families abroad later. Do not build both before the first paying customers.

## 2. Payments (research results)

- **Razorpay fees (REPORTED, sources disagree):** domestic 2% + 18% GST on that fee, so about 2.36% in total. Bank UPI has 0% network charge but Razorpay's own pages show a 2% platform fee on top. International cards 3% + GST. No setup or annual fee on the standard plan.
- **Subscriptions add-on (UNKNOWN):** sources say 0.9% or 0.99% extra. Ask Razorpay in writing.
- **No website needed to start:** Razorpay Payment Links and Pages can collect money by WhatsApp, email or SMS (REPORTED by Razorpay). This is the fastest way to take the first 10 payments.
- **Recurring payments in India (VERIFIED, RBI e-mandate framework dated 21 April 2026):**
  - First payment needs the parent's extra approval (OTP or UPI PIN).
  - Later charges up to Rs 15,000 go through without a new OTP.
  - The bank must send a notice at least 24 hours before each debit, showing merchant, amount, date and reason.
  - A Rs 1 lakh limit is reported for insurance, funds and card bills. Education is NOT confirmed. Do not assume it.
- **Overseas recurring:** cards only, settled in INR. UPI does not work for foreign currency (REPORTED).
- **Cashfree and PayU:** not researched, no data found. Get a quote before choosing.
- **Other methods to switch on in the gateway:** cards, netbanking, wallets, UPI QR. Same gateway, no extra build.
- **What I cannot do:** create the gateway account, enter bank or PAN details, or accept its terms. You must do those. I can build the site side and test it with the gateway's test keys.

## 3. Domain, email, hosting

| Need | Pick | Cost | Status |
|---|---|---|---|
| Domain (.com) | Cloudflare Registrar | about $10.5 a year at cost, same at renewal | REPORTED |
| Inbox for parents to write to (support@) | Zoho Mail free: 1 domain, 5 users, 5 GB each | Free | REPORTED |
| Same inbox, paid | Google Workspace | UNKNOWN (no verified 2026 price) | UNKNOWN |
| Forward-only address | Cloudflare Email Routing | Free, receives only, cannot send | REPORTED |
| Automatic emails (receipts, weekly report) | Brevo free: 300 a day. Or Resend free: 3,000 a month, 100 a day | Free to start | REPORTED |
| Amazon SES | Rates changed in July 2026 and sources conflict | UNKNOWN | UNKNOWN |
| Site hosting | Cloudflare Pages (static page) | Free tier | Not re-checked |
| The practice app itself | Stays on the NAS for now | Already paid | Known |

Warning: the NAS link works through Tailscale Funnel with a family code. It is fine for the family. It is not a good base for strangers who pay. Plan a small cloud server for the paid app before selling (cost: UNKNOWN, get a quote).

Domain mail needs three DNS records (SPF, DKIM, DMARC) or receipts land in spam. This is a 30-minute job.

## 4. Skills needed (who or what does each job)
1. **Payments set-up:** account, KYC, test mode, webhooks, refunds, receipts. Me for the code. You for the account.
2. **Tax and invoices:** GST registration decision, invoice format (a person such as a chartered accountant). UNKNOWN thresholds here: ask the accountant.
3. **Legal:** privacy policy, terms, refund policy, parental consent text. A lawyer must review my drafts.
4. **Child-data compliance:** see section 5.
5. **Email and DNS:** domain, SPF/DKIM/DMARC, deliverability.
6. **Backend for paying families:** accounts, parent and child profiles, subscription state, password reset, backups.
7. **Security:** the app already has family code, PINs and lockout. Paying families need hashed parent passwords, rate limits, and no child data in logs.
8. **Conversion copy and pricing test:** the $9 vs $7 test already planned.
9. **Support:** one inbox, a refund rule, a reply-time promise you can keep.
10. **Analytics:** count visits, sign-ups, paid. Use a tool that does not track children.

## 5. Rules that decide what you may do (read before building the pay flow)

- **India DPDP Rules 2025 (notified 13 Nov 2025):** verifiable parental consent before processing any child's data. A child is anyone under 18. Tracking, behavioural monitoring and ads aimed at children are barred. Most child obligations start about 18 months after notification, around May 2027 (this date is my arithmetic, REPORTED by several firms, not confirmed). Build the consent step now anyway. It is the same step as the parent sign-up.
- **Dark patterns, India CCPA guidelines (30 Nov 2023, VERIFIED):** 13 banned practices. Three matter most: false urgency or scarcity, confirm-shaming ("No, I don't want my child to succeed"), and subscription traps (hard cancel, card required for a free tier). RBI adds its own dark-pattern rules for regulated finance from 1 Jan 2027 (REPORTED).
- **Other countries:** UAE, EU and US child-data rules were not researched. If you sell outside India, get advice first.
- **Our own claim rules still apply:** no "boosts IQ", no "proven". Say what we do: practice, explanations, progress report.

## 6. The parent "psychology play" (honest version)

You asked how to push parents to pay. These tactics are allowed under the rules above and are backed by the best evidence I found. The evidence is thin: no peer-reviewed study on parent-specific conversion was found, and most numbers come from vendor blogs (REPORTED).

1. **Sell the parent's pain, not the child's score.** Parents buy when they can see progress and know what to do next. The weekly parent report is the product. Show a real sample report on the sales page (already built).
2. **Let the child create the want.** A child who enjoys it asks. Give a real free tier: 10 sheets plus one parent report. The sibling leaderboard already feeds this.
3. **Free tier first, then a paid plan with a money-back guarantee.** One case study found a guarantee beat a free trial on revenue per customer (REPORTED, one company). Test it. Do not copy it blindly.
4. **Show the price clearly, with the annual plan as the default choice.** Anchoring is fine if both prices are true and visible. Test $9 vs $7 as planned.
5. **Real social proof only.** Use only real parent quotes with permission. No made-up counts.
6. **Real urgency only.** A genuine launch price that really ends is fine. A countdown that resets is banned.
7. **Cancel in two clicks.** Parents who can leave easily trust you and recommend you.
8. **Pre-debit reminder email 3 days before renewal.** RBI needs 24 hours. This is better and cuts refund anger.
9. **Not allowed:** guilt lines, fake scarcity, pre-ticked boxes, hiding the price until the last step, asking for card details for a free tier.

## 7. Build order (smallest steps first)
1. You choose: Indian entity or not. You open a Razorpay account and a Cloudflare domain. (Your actions.)
2. I connect the site's sign-up form to a real form address and set up the support inbox. Take the first 10 families by Razorpay Payment Link, with no new code.
3. I build the parent account, consent step and paid plan state, tested on Razorpay test keys only.
4. Move the paid app off the NAS to a small cloud server. Keep the NAS for family use.
5. Lawyer reviews the legal pages. Accountant sets up GST and invoices.
6. Run the $9 vs $7 test. Only then build circles, referral and classroom features.

## 8. Not found or not checked
Cashfree and PayU prices; Razorpay's subscription fee in writing; Stripe in the UAE; Paddle's UPI support; Google Workspace price; cloud server cost; GST threshold for digital services; UAE, EU and US child-data rules; whether education qualifies for the Rs 1 lakh UPI limit.
