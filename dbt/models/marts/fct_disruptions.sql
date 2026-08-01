-- Grain: one row per line currently in a non-"Good Service" state.
select
    line_id,
    line_name,
    status_severity,
    status_description,
    reason,
    ingested_at
from {{ ref('int_line_status_latest') }}
where status_description != 'Good Service'
