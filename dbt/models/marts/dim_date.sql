-- IMDb ne fournit que l'année : la dimension temps est au grain annuel
select distinct
    release_date,
    cast(extract(year from release_date) as int64) as year,
    cast(floor(extract(year from release_date) / 10) * 10 as int64) as decade
from {{ ref('fact_episodes') }}
