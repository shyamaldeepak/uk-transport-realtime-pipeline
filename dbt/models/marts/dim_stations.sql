select
    naptan_id,
    name as station_name,
    lat,
    lon,
    zone
from {{ ref('stations_reference') }}
