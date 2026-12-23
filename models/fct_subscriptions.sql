-- Account-month grain. A final zero row marks cancellation.
with snapshots as (
    select id, effective_date, date_trunc('month', effective_date)::date as month, mrr
    from read_csv_auto('raw/billing.csv')
), enriched as (
    select s.*, l.channel, l.cohort, u.active_days,
           lag(mrr, 1, 0) over w as opening,
           lag(active_days) over w as prior_days
    from snapshots s
    join {{ ref('dim_leads') }} l using (id)
    left join read_csv_auto('raw/usage.csv') u using (id, month)
    window w as (partition by id order by s.month)
)
select *, mrr - opening as delta,
       case when opening = 0 then 'new'
            when mrr = 0 then 'churn'
            when mrr > opening then 'expansion'
            when mrr < opening then 'contraction'
            else 'flat' end as movement
from enriched
