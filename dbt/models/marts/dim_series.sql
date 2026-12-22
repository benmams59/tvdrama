-- Séries et mini-séries dont les genres contiennent "Drama"
{% set genres = ['Crime', 'Romance', 'Comedy', 'Action', 'Mystery', 'Thriller', 'Family', 'History', 'Fantasy'] %}

select
    t.title_id as series_id,
    t.title    as series_title,
    t.title_type,
    t.start_year,
    t.end_year,
    case
    {% for g in genres %}
        when t.genres like '%{{ g }}%' then '{{ g }}'
    {% endfor %}
        when t.genres = 'Drama' then 'Drama seul'
        else 'Autre'
    end as secondary_genre,
    r.average_rating as series_rating,
    r.num_votes      as series_votes
from {{ ref('stg_titles') }} t
left join {{ ref('stg_ratings') }} r on r.title_id = t.title_id
where t.title_type in ('tvSeries', 'tvMiniSeries')
  and t.genres like '%Drama%'
