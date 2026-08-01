-- One row per line-status entry. `raw.tfl_line_status.payload` is a single
-- TfL Line entity; `lineStatuses` is usually one element but can be several
-- (e.g. a line that's both "Severe Delays" and "Part Suspended" at once).
with source as (
    select
        id as raw_id,
        line_id,
        payload,
        ingested_at
    from {{ source('raw', 'tfl_line_status') }}
),

flattened as (
    select
        source.raw_id,
        source.line_id,
        source.ingested_at,
        source.payload ->> 'name' as line_name,
        source.payload ->> 'modeName' as mode_name,
        nullif(status.value ->> 'statusSeverity', '')::int as status_severity,
        status.value ->> 'statusSeverityDescription' as status_description,
        status.value ->> 'reason' as reason
    from source
    cross join lateral jsonb_array_elements(source.payload -> 'lineStatuses') as status(value)
)

select * from flattened
