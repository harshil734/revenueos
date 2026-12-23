with balances as (
    select *, lag(mrr, 1, 0) over (order by month) as previous
    from {{ ref('monthly') }}
)
select * from balances
where previous <> opening or opening + added + expansion - contraction - cancelled <> mrr
   or starting + wins - lost <> customers or wins > qualified or qualified > leads
