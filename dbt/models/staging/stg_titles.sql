select
    tconst        as title_id,
    titleType     as title_type,
    primaryTitle  as title,
    startYear     as start_year,
    endYear       as end_year,
    runtimeMinutes as runtime_minutes,
    genres
from {{ source('imdb', 'title_basics') }}
where coalesce(isAdult, 0) = 0
