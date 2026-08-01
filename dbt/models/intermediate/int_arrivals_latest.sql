-- Keeps only each station's most recent poll (predictions refresh every
-- ~30s but we poll every 2 min, so older snapshots are just noise for
-- anything that wants "what's coming next").
with latest_snapshot as (
    select
        stop_point_id,
        max(ingested_at) as latest_ingested_at
    from {{ ref('stg_tfl__arrivals') }}
    group by stop_point_id
)

select stg.*
from {{ ref('stg_tfl__arrivals') }} as stg
inner join latest_snapshot
    on stg.stop_point_id = latest_snapshot.stop_point_id
    and stg.ingested_at = latest_snapshot.latest_ingested_at
