with summary as (
    select *
    from {{ ref('fct_city_hourly') }}
)

select 
    observed_date_local,
    location_id,
    city,
    country,
    region_group,
    count(*) as hours_observed,
    
    --avg
    AVG(temperature_2m) as avg_temperature_2m,
    AVG(relative_humidity_2m) as avg_relative_humidity_2m,
    AVG(wind_speed_10m) as avg_wind_speed_10m,
    AVG(pm2_5) as avg_pm2_5,
    AVG(pm10) as avg_pm10,
    AVG(us_aqi) as avg_us_aqi,
    AVG(european_aqi) as avg_european_aqi,

    --max
    MAX(temperature_2m) as max_temperature_2m,
    MAX(relative_humidity_2m) as max_relative_humidity_2m,
    MAX(wind_speed_10m) as max_wind_speed_10m,
    MAX(pm2_5) as max_pm2_5,
    MAX(pm10) as max_pm10,
    MAX(us_aqi) as max_us_aqi,
    MAX(european_aqi) as max_european_aqi,

    --min
    MIN(temperature_2m) as min_temperature_2m,
    MIN(relative_humidity_2m) as min_relative_humidity_2m,
    MIN(wind_speed_10m) as min_wind_speed_10m,
    MIN(pm2_5) as min_pm2_5,
    MIN(pm10) as min_pm10,
    MIN(us_aqi) as min_us_aqi,
    MIN(european_aqi) as min_european_aqi,

    --sum
    SUM(precipitation) as total_precipitation,
    SUM(rain) as total_rain,
    SUM(snowfall) as total_snowfall,
    SUM(showers) as total_showers


from summary
group by 1,2,3,4,5