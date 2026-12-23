with totals as (
    select month, sum(columns(* exclude (month, channel))) from {{ ref('channel_performance') }}
    group by month
)
select *, mrr * 12 as arr, mrr - opening as net,
       lost / nullif(starting, 0) as churn,
       (mrr - added) / nullif(opening, 0) as nrr,
       cost / nullif(wins, 0) as cac
from totals order by month
