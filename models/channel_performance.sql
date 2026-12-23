with pipeline as (
    select cohort as month, channel, count(*) as leads, sum(qualified) as qualified, sum(won) as wins
    from {{ ref('dim_leads') }}
    group by all
), revenue as (
    select month, channel, sum(mrr) as mrr, sum(opening) as opening,
           countif(mrr > 0) as customers, countif(opening > 0) as starting,
           countif(mrr = 0) as lost,
           sum(if(movement = 'new', delta, 0)) as added,
           sum(if(movement = 'expansion', delta, 0)) as expansion,
           sum(if(movement = 'contraction', -delta, 0)) as contraction,
           sum(if(movement = 'churn', -delta, 0)) as cancelled,
           countif(prior_days < 5) as quiet,
           countif(prior_days < 5 and mrr = 0) as quiet_lost
    from {{ ref('fct_subscriptions') }}
    group by all
)
select *, round(added * 12 * .8 - cost, 2) as annualized_contribution
from pipeline
join read_csv_auto('raw/spend.csv') using (month, channel)
join revenue using (month, channel)
