# From a thank-you card to a rescue fund

A household that has adopted a pet has both a photo and a reason to thank somebody. The shelter can offer a personal card in a follow-up message to adopters who have opted in. The family chooses the amount, a sample cause and the person to receive the card. They deliver the image themselves. The shelter does not need a mailing list of recipients or a collection of donors' pet photos.

This is a product hypothesis. Nobody has donated through Pawstamp, opted in to a trial or committed sponsorship. [SPCA Selangor](https://www.spca.org.my/donation-form/) already offers an online giving form and [birthday giving](https://www.spca.org.my/news/birthday-giving/). [Tribute cards](https://secure.aspca.org/donate/honor) exist in animal fundraising elsewhere. These are precedents, independent of this demo. [PAWS Malaysia](https://www.paws.org.my/sponsor/) also describes pooling sponsor support for care. Local demand for a card and willingness to pay for it must be measured.

## What happens today

The demo unlocks a high-resolution digital keepsake after a simulated gift from RM 5 to RM 500. The model and preview are free. The first RM 10 per successful gift can be matched, up to the remaining RM 30 in a user-specific sandbox. A gift of RM 5 receives at most RM 5. A decline moves nothing. A refund before simulated release returns the match and leaves the original fee as an operator loss. The CSV separates amounts held, disbursed and reversed. The planner in **Funds → Campaign kit** is independent of the demonstration's ledger.

No one earns money by clicking, uploading photos, scanning a QR code or spreading a link. The web invitation contains a fund and an occasion. Downloaded cards do not embed a payment ID, donation amount or recipient URL. A user can explicitly include a fund link through their own chat application.

## Proposed money flow for a verified pilot

1. Start with one contracted, verified animal welfare organisation. It owns the payment account and publishes approved purposes and any fundraising caps. A clinic or shelter can receive money from that organisation after reconciliation. An individual fosterer would be reimbursed only through the verified partner after expense review. PetFinder.my would require its own approved agreement for a platform fund.
2. The donor reviews the real merchant, purpose, local currency, fee assumptions, refund terms and any confirmed match, then uses a provider-hosted checkout. The Malaysian domestic card example is a planning input. Confirm availability, fees, tax treatment, sponsor terms, receipt wording and fundraising permissions with the operator and its advisers before launch. The demo collects no card data.
3. The server signs off on every price and beneficiary. Only a verified provider event for the correct merchant, currency, amount and unprocessed event ID can credit a gift. A browser redirect cannot authorize a payout. Reconcile against provider settlement records.
4. If there is a sponsor, clear its budget in advance. Atomically reserve a capped amount in a central ledger, limit one match per eligible payer per campaign, and re-quote stale reservations. A sponsor receives aggregate reconciled outcomes. It receives no photos or recipient contacts. Never advertise an unfunded match.
5. Put exceptions, repeat funding instruments, abnormal velocity, unverified payees and over-budget items into review. Separate administrative roles, require finance approval, retain an audit trail, allow reversals before release and establish a post-release dispute reserve. Apply donor consent, deletion, retention, support and incident procedures before collecting personal data.
6. Treat printed or shared cards as greetings only. There is no proof of payment in the picture. User-uploaded media stays local. The system never publishes an open gallery and only accepts a preapproved fund identifier.

The current sandbox lets a tester exercise both donor and reviewer actions. A local browser ledger can be edited or reset. It is inappropriate as a source of funds, payout authorization, or evidence of real engagement.

## Monthly scenario for 1,000 active visitors

The primary calculation excludes sponsorship. Assume 20 visitors complete one RM 20 gift each. [Stripe Malaysia domestic card pricing](https://stripe.com/en-my/pricing) gives a planning fee of 3% plus RM 1 on each completed gift, rounded to the nearest sen. Gross RM 400 less RM 32 leaves **RM 368**. A hypothetical cleared sponsor budget of RM 100 could bring this to RM 468. The planner assumes settled, unrefunded gifts. The scripts also test losses.

| Scenario | Gross gifts | Fund after processing and match | After modeled operating costs |
| --- | ---: | ---: | ---: |
| Zero gifts | RM 0 | RM 0 | −RM 40 |
| 5 × RM 20 | RM 100 | RM 92 | RM 52 |
| 16 × RM 20 | RM 320 | RM 294.40 | RM 254.40 |
| 20 × RM 20 | RM 400 | RM 368 | RM 328 |
| 50 × RM 20 | RM 1,000 | RM 920 | RM 880 |
| 20 × RM 20 with a capped RM 100 sponsor | RM 400 | RM 468 | RM 428 |
| 20 × RM 5 | RM 100 | RM 77 | RM 37 |
| 5 × RM 10, one refund, paid hosting and transfer | RM 50 | RM 34.80 | −RM 36.50 |

For an order-of-magnitude check, [M+R Benchmarks 2026](https://mrbenchmarks.com/website-performance/) reports that 1.6% of visitors to participating nonprofits’ sites gave. The 16-gift row uses that figure. It pools diverse websites and audiences and cannot predict Malaysian adoption campaigns. The product’s 2% setting remains a scenario. Drag the first slider to 16 to reproduce the additional row. Costs per donor rise if people need an incentive to open an invitation.

Ordinary costs above assume RM 0 hosting and hosted inference, two hours of review at an illustrative RM 20/hour, and no paid acquisition. Three completed RM 20 gifts cover the RM 40 fixed assumption without a sponsor. The last row adds RM 25 hosting, RM 5 transfer overhead and RM 1.30 of retained fees on a returned gift. Archive, tax, fraud, dispute, consent and compliance costs depend on the merchant. Spending RM 400 on acquisition in the 20-gift base case would leave **−RM 72**. The project makes no return forecast. See [the calculation](research/pilot.py).

**Demo traffic** · GitHub Pages serves a static, educational simulation with no payment credential collection or commercial checkout. The entire directory is about 12.2 MB. Even 1,000 cold downloads of all files are about 12.2 GB, versus the [100 GB/month soft bandwidth limit](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits). The 6.45 MB ONNX model and 2.89 MB compressed runtime are lazy-loaded. Repeat caching depends on the client. Client energy and data are real costs. Never use Pages as the payment system.

**Alternate deployment** · A small verified pilot could use the operator's own site and a dedicated API. At ten requests per active visitor, the illustrative API volume is 10,000 calls a month. The [Worker](https://developers.cloudflare.com/workers/platform/pricing/) and [Durable Object](https://developers.cloudflare.com/durable-objects/platform/pricing/) free tiers each list 100,000 requests per day. For scale, even charging every call as 0.1 seconds at 128 MiB uses about 125 GB-s in aggregate. Ten thousand single-row updates fit below the daily SQLite allowance before indices and overhead. Real storage, edge CPU including the 10 ms free Worker limit, burst load, other projects and observability must be measured. A USD 5 base plan at an assumed RM 5 per dollar is the RM 25 sensitivity above. Neither a plan nor an actual merchant is connected.

## Pilot decision

Pre-register a no-sponsor comparison with one partner and consenting participants. Assign unique recipients to the partner's ordinary form or the Pawstamp offer before sending. Keep channels, cause, timing, gift choices and fee terms the same. The unit is a recipient, including non-openers, rather than a click. Never place personal data in a campaign URL. Keep any assignment and payment reconciliation in the approved merchant environment, separate from the public demo.

At day 30 compare **net donor-funded ringgit per assigned recipient**, including zeros, payment fees, reversals and incremental operating costs. Report a two-sided 95% interval over independent recipients. Record late disputes separately. Monitor completion, refund rates, complaints, framing choices, device failures and staff minutes. Pause immediately for unintended disclosure or unresolved settlement differences. Scale only if the economics and safety review support it.

For a fixed ticket and no losses, the normal approximation for a two-sided 5% test at 80% power gives approximately 3,826 recipients per arm to detect 2% versus 3% conversion, and 13,809 per arm for 2% versus 2.5%. Variable amounts and cluster effects require fresh variance estimates. A 1,000-visitor feasibility pilot can test usability and cost. It is underpowered to establish a one-point conversion gain.

### What the alternative would have raised

If the usual donation form already receives 20 gifts of RM 20 per 1,000 people, it retains RM 368 after fees. Assume its existing costs are sunk and all RM 40 of review is incremental. At the same ticket size the card must produce **at least 23 gifts** to leave that partner better off. With 22 it would leave RM 364.80. With 23 it would leave RM 383.20. No sponsor is included. This comparison uses equal exposure, so the change required is 0.3 percentage points.

Use [pilot_analysis.py](research/pilot_analysis.py) for a single fixed-size random assignment. The partner should keep the join between random assignment and payments in its approved system. Take one net amount per assigned person, sum all their settled gifts, subtract fees, reversals and variable costs through day 30, and leave the amount at zero if there was no activity. Exclude sponsor funds and enter separately agreed fixed costs once per arm. Group equal amounts and analyze the counts locally. An unusual exact amount could still identify someone in a small group. Keep the table private.

The example below is **entirely synthetic**. The first group records 20 successful gifts. The second records 24 plus one refunded gift with the original 160 sen fee retained.

```json
{
  "ordinary": {"assigned": 1000, "fixed_sen": 0, "histogram": [[0, 980], [1840, 20]]},
  "pawstamp": {"assigned": 1000, "fixed_sen": 4000, "histogram": [[0, 975], [1840, 24], [-160, 1]]}
}
```

Every pair means [net sen, number of assigned people]. Run `python research/pilot_analysis.py --example` or `python research/pilot_analysis.py --input totals.json` offline. Check the calculation with `python tests/test_pilot.py`. No personal identifiers or campaign analytics are required. The example yields RM 32 extra per 1,000 people, with a large-sample 95% interval spanning losses and gains. Small samples and heavy tails can make this approximation unreliable.

The analysis computes the after-cost difference in means and a standard error from the separate recipient variances. It treats fixed operating costs as known. A secondary two-sided randomization test rearranges the pooled frequency table 20,000 times under the sharp null of unchanged variable contributions, keeping group sizes fixed. This test excludes fixed costs. Do not use it to claim a positive margin. Avoid repeated looks, household-level spillovers and any reallocation after assignment. For blocked or cluster assignment use an analysis that preserves that design.
