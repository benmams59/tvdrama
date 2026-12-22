select
    tconst        as episode_id,
    parentTconst  as series_id,
    seasonNumber  as season_number,
    episodeNumber as episode_number
from {{ source('imdb', 'title_episode') }}
