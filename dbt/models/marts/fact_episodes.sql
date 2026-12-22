-- Grain : un épisode daté d'une série dramatique
{% if target.type == 'bigquery' %}
{{ config(
    partition_by={'field': 'release_date', 'data_type': 'date', 'granularity': 'year'},
    cluster_by=['secondary_genre', 'series_id']
) }}
{% endif %}


select
    e.episode_id,
    e.series_id,
    cast(concat(cast(t.start_year as string), '-01-01') as date) as release_date,
    s.secondary_genre,
    e.season_number,
    e.episode_number,
    t.runtime_minutes,
    r.average_rating,
    r.num_votes
from {{ ref('stg_episodes') }} e
join {{ ref('dim_series') }} s on s.series_id = e.series_id
join {{ ref('stg_titles') }} t on t.title_id = e.episode_id
left join {{ ref('stg_ratings') }} r on r.title_id = e.episode_id
where t.start_year between 1950 and 2026
