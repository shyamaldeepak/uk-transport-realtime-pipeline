select distinct on (line_id)
    line_id,
    line_name,
    mode_name
from {{ ref('stg_tfl__line_status') }}
order by line_id, ingested_at desc
