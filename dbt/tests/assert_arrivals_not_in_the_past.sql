-- Singular test: passes if this returns zero rows.
-- An arrival prediction shouldn't claim to be more than a few seconds "late" -
-- a materially negative countdown means something upstream is stale or wrong.
select *
from {{ ref('stg_tfl__arrivals') }}
where seconds_to_arrival < -30
