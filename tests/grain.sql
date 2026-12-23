select id, month from {{ ref('fct_subscriptions') }}
group by all having count(*) <> 1 or min(mrr) < 0
   or countif(mrr > 0 and active_days is null) > 0
