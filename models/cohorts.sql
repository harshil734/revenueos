with counts as (
    select cohort, date_diff('month', cohort, month) as age, countif(mrr > 0) as retained
    from {{ ref('fct_subscriptions') }}
    group by all
)
select *, retained / first_value(retained) over (partition by cohort order by age) as retention
from counts
