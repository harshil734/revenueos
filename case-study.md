# Would better onboarding reduce churn?

**Decision owner** · Head of Customer Success

**Decision** · Whether to fund a targeted retention program before raising acquisition spend

## What changed

In December 2026 the fictional business lost 117 of its 4,757 opening accounts. Of those, 59 had used the product on fewer than five days in November. Those accounts represented just 890 of the opening accounts.

| Prior activity | Opening accounts | Cancellations | Monthly churn |
| --- | ---: | ---: | ---: |
| Under five days | 890 | 59 | 6.63% |
| At least five days | 3,867 | 58 | 1.50% |

The [account model](models/fct_subscriptions.sql) uses lagged activity. Looking at activity during the cancellation month would mix the potential warning signal with the consequences of leaving.

## How ambitious is the target?

A one-percentage-point improvement across 4,757 accounts means preventing about 48 cancellations. If outreach reaches only the low-activity segment, it would need to prevent roughly 81% of its 59 cancellations. Even matching the more active group's churn rate would prevent only about 46.

That makes the planner preset a useful stretch case. I would budget from a measured effect after a pilot.

## Pilot design

1. Enroll paying accounts with fewer than five active days in the previous full month. Exclude accounts already scheduled to cancel. Randomize by account within plan and tenure groups, keeping returning accounts in their original groups.
2. Offer the treatment group a guided setup session and a checklist for the feature they have yet to adopt. Leave the control group on standard onboarding.
3. Measure 30-day paid retention from enrollment for every assigned account. Track retained MRR, support hours, opt-outs and discounts as secondary outcomes.
4. Choose a minimum economically meaningful lift and compute the sample size before launch. Wait for the full follow-up window and report the effect with a confidence interval.
5. Convert the observed lift into a company-wide monthly change using the eligible share of opening accounts. Re-run the [planner](https://harshil734.github.io/revenueos/#planner) and subtract actual outreach costs. Expand only if the expected contribution justifies the program and the support team can handle the volume.

This is a proposed experiment using simulated evidence. No customers were contacted.
