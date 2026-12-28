select location_id , city , country , country_code , region_group , trim(timezone) as timezone, latitude::double precision , longitude::double precision 
from {{ ref('locations')}}


