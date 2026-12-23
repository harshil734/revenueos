select 1 where (select count(*) from {{ ref('monthly') }}) <> 24
or (select count(*) from {{ ref('channel_performance') }}) <> 96
or (select sum(mrr) from {{ ref('monthly') }}) <> (select sum(mrr) from read_csv_auto('raw/billing.csv'))
or (select sum(wins) from {{ ref('monthly') }}) <> (select sum(won) from {{ ref('dim_leads') }})
