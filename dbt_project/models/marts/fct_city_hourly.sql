select
    coalesce(wh.location_id, ah.location_id) as location_id,
    coalesce(wh.observed_at_utc, ah.observed_at_utc) as observed_at_utc,
    coalesce(wh.observed_at_utc, ah.observed_at_utc) at time zone li.timezone as observed_at_local,
    (coalesce(wh.observed_at_utc, ah.observed_at_utc) at time zone li.timezone)::date as observed_date_local,

    li.city,
    li.country,
    li.region_group,

    
    wh.temperature_2m,
    wh.relative_humidity_2m,
    wh.precipitation,
    wh.rain,
    wh.snowfall,
    wh.showers,
    wh.wind_speed_10m,
    wh.weather_code,
    wh.dew_point_2m,
    wh.pressure_msl,
    wh.cloud_cover,

    ah.pm2_5,
    ah.pm10,
    ah.us_aqi,
    ah.european_aqi,
    ah.carbon_monoxide,
    ah.nitrogen_dioxide,
    ah.sulphur_dioxide,
    ah.ozone

from {{ ref('stg_weather_hourly') }} as wh
full outer join {{ ref('stg_air_quality_hourly') }} as ah
    on wh.location_id = ah.location_id
    and wh.observed_at_utc = ah.observed_at_utc
inner join {{ ref('dim_location') }} as li
    on coalesce(wh.location_id, ah.location_id) = li.location_id
