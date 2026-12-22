select *
from {{ ref('fact_episodes') }}
where average_rating < 1 or average_rating > 10
