select
    tconst        as title_id,
    averageRating as average_rating,
    numVotes      as num_votes
from {{ source('imdb', 'title_ratings') }}
