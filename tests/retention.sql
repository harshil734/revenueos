select * from {{ ref('cohorts') }}
qualify retention not between 0 and 1 or (age = 0 and retention <> 1)
   or retention > lag(retention) over (partition by cohort order by age)
