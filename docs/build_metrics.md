# Build metrics

Filled by `python -m src.pipeline` from PostgreSQL. Do not type counts in by hand.

## Run 2

Counts below were read from PostgreSQL after this run.

- Status: success
- Duration seconds: 37.114
- Distinct rule ids: 20
- Raw rows: `{"building": 1636, "weather": 331166, "electricity": 17544, "meter_columns": 1578}`
- Staging rows: `{"building": 1636, "weather": 35052, "meter_reading_long": 0}`
- Quarantine rows: 0
- Fact rows: 0
- Pre run score: 0.9953548703569878617033062418
- Post run score: 1

Rule pass rates:

- post A1 reading_value: failed 0 / tested 0 = pass None
- post A2 reading_value: failed 0 / tested 0 = pass None
- post C1 timestamp_local: failed 0 / tested 0 = pass None
- post C2 reading_value: failed 0 / tested 0 = pass None
- post C3 sqm: failed 0 / tested 0 = pass None
- post C4 timestamp_local: failed 0 / tested 0 = pass None
- post C5 timestamp_local: failed 1 / tested 1 = pass 0
- post K1 building_id: failed 0 / tested 0 = pass None
- post K2 site_id: failed 0 / tested 0 = pass None
- post K3 electricity_flag: failed 0 / tested 1636 = pass 1
- post K4 sqft: failed 0 / tested 0 = pass None
- post U1 building_id: failed 0 / tested 1636 = pass 1
- post U2 timestamp_text: failed 0 / tested 17544 = pass 1
- post U3 site_id,timestamp_text: failed 0 / tested 331166 = pass 1
- post V1 timestamp_text: failed 0 / tested 348710 = pass 1
- post V2 reading_value: failed 0 / tested 0 = pass None
- post V3 timestamp_local: failed 0 / tested 0 = pass None
- post V4 timestamp_local: failed 0 / tested 0 = pass None
- post V5 sqm: failed 0 / tested 0 = pass None
- post V6 air_temperature: failed 0 / tested 35048 = pass 1
- post V6 cloud_coverage: failed 0 / tested 13663 = pass 1
- post V6 precip_depth_1hr: failed 0 / tested 16420 = pass 1
- post V6 precip_depth_6hr: failed 0 / tested 1584 = pass 1
- post V6 wind_direction: failed 0 / tested 34520 = pass 1
- post V6 wind_speed: failed 0 / tested 35014 = pass 1
- pre A1 reading_value: failed 0 / tested 0 = pass None
- pre A2 reading_value: failed 0 / tested 0 = pass None
- pre C1 timestamp_local: failed 0 / tested 0 = pass None
- pre C2 reading_value: failed 0 / tested 0 = pass None
- pre C3 sqm: failed 0 / tested 0 = pass None
- pre C4 timestamp_local: failed 0 / tested 0 = pass None
- pre C5 timestamp_local: failed 1 / tested 1 = pass 0
- pre K1 building_id: failed 0 / tested 0 = pass None
- pre K2 site_id: failed 0 / tested 0 = pass None
- pre K3 electricity_flag: failed 0 / tested 1636 = pass 1
- pre K4 sqft: failed 0 / tested 0 = pass None
- pre U1 building_id: failed 0 / tested 1636 = pass 1
- pre U2 timestamp_text: failed 0 / tested 17544 = pass 1
- pre U3 site_id,timestamp_text: failed 0 / tested 331166 = pass 1
- pre V1 timestamp_text: failed 0 / tested 348710 = pass 1
- pre V2 reading_value: failed 0 / tested 0 = pass None
- pre V3 timestamp_local: failed 0 / tested 0 = pass None
- pre V4 timestamp_local: failed 0 / tested 0 = pass None
- pre V5 sqm: failed 0 / tested 0 = pass None
- pre V6 air_temperature: failed 0 / tested 35048 = pass 1
- pre V6 cloud_coverage: failed 232 / tested 13895 = pass 0.9833033465275278877293990644
- pre V6 precip_depth_1hr: failed 1020 / tested 17440 = pass 0.9415137614678899082568807339
- pre V6 precip_depth_6hr: failed 480 / tested 2064 = pass 0.7674418604651162790697674419
- pre V6 wind_direction: failed 0 / tested 34520 = pass 1
- pre V6 wind_speed: failed 0 / tested 35014 = pass 1

- Fact rows flagged anomaly_iqr: 0
- Fact rows flagged anomaly_z: 0

## Run 3

Counts below were read from PostgreSQL after this run.

- Status: success
- Duration seconds: 59.456
- Distinct rule ids: 20
- Raw rows: `{"building": 1636, "weather": 331166, "electricity": 17544, "meter_columns": 1578}`
- Staging rows: `{"building": 1636, "weather": 35052, "meter_reading_long": 0}`
- Quarantine rows: 0
- Fact rows: 0
- Pre run score: 0.9953548703569878617033062418
- Post run score: 1

Rule pass rates:

- post A1 reading_value: failed 0 / tested 0 = pass None
- post A2 reading_value: failed 0 / tested 0 = pass None
- post C1 timestamp_local: failed 0 / tested 0 = pass None
- post C2 reading_value: failed 0 / tested 0 = pass None
- post C3 sqm: failed 0 / tested 0 = pass None
- post C4 timestamp_local: failed 0 / tested 0 = pass None
- post C5 timestamp_local: failed 1 / tested 1 = pass 0
- post K1 building_id: failed 0 / tested 0 = pass None
- post K2 site_id: failed 0 / tested 0 = pass None
- post K3 electricity_flag: failed 0 / tested 1636 = pass 1
- post K4 sqft: failed 0 / tested 0 = pass None
- post U1 building_id: failed 0 / tested 1636 = pass 1
- post U2 timestamp_text: failed 0 / tested 17544 = pass 1
- post U3 site_id,timestamp_text: failed 0 / tested 331166 = pass 1
- post V1 timestamp_text: failed 0 / tested 348710 = pass 1
- post V2 reading_value: failed 0 / tested 0 = pass None
- post V3 timestamp_local: failed 0 / tested 0 = pass None
- post V4 timestamp_local: failed 0 / tested 0 = pass None
- post V5 sqm: failed 0 / tested 0 = pass None
- post V6 air_temperature: failed 0 / tested 35048 = pass 1
- post V6 cloud_coverage: failed 0 / tested 13663 = pass 1
- post V6 precip_depth_1hr: failed 0 / tested 16420 = pass 1
- post V6 precip_depth_6hr: failed 0 / tested 1584 = pass 1
- post V6 wind_direction: failed 0 / tested 34520 = pass 1
- post V6 wind_speed: failed 0 / tested 35014 = pass 1
- pre A1 reading_value: failed 0 / tested 0 = pass None
- pre A2 reading_value: failed 0 / tested 0 = pass None
- pre C1 timestamp_local: failed 0 / tested 0 = pass None
- pre C2 reading_value: failed 0 / tested 0 = pass None
- pre C3 sqm: failed 0 / tested 0 = pass None
- pre C4 timestamp_local: failed 0 / tested 0 = pass None
- pre C5 timestamp_local: failed 1 / tested 1 = pass 0
- pre K1 building_id: failed 0 / tested 0 = pass None
- pre K2 site_id: failed 0 / tested 0 = pass None
- pre K3 electricity_flag: failed 0 / tested 1636 = pass 1
- pre K4 sqft: failed 0 / tested 0 = pass None
- pre U1 building_id: failed 0 / tested 1636 = pass 1
- pre U2 timestamp_text: failed 0 / tested 17544 = pass 1
- pre U3 site_id,timestamp_text: failed 0 / tested 331166 = pass 1
- pre V1 timestamp_text: failed 0 / tested 348710 = pass 1
- pre V2 reading_value: failed 0 / tested 0 = pass None
- pre V3 timestamp_local: failed 0 / tested 0 = pass None
- pre V4 timestamp_local: failed 0 / tested 0 = pass None
- pre V5 sqm: failed 0 / tested 0 = pass None
- pre V6 air_temperature: failed 0 / tested 35048 = pass 1
- pre V6 cloud_coverage: failed 232 / tested 13895 = pass 0.9833033465275278877293990644
- pre V6 precip_depth_1hr: failed 1020 / tested 17440 = pass 0.9415137614678899082568807339
- pre V6 precip_depth_6hr: failed 480 / tested 2064 = pass 0.7674418604651162790697674419
- pre V6 wind_direction: failed 0 / tested 34520 = pass 1
- pre V6 wind_speed: failed 0 / tested 35014 = pass 1

- Fact rows flagged anomaly_iqr: 0
- Fact rows flagged anomaly_z: 0

## Run 4

Counts below were read from PostgreSQL after this run.

- Status: success
- Duration seconds: 129.248
- Distinct rule ids: 20
- Raw rows: `{"building": 1636, "weather": 331166, "electricity": 17544, "meter_columns": 1578}`
- Staging rows: `{"building": 1636, "weather": 35052, "meter_reading_long": 1982472}`
- Quarantine rows: 0
- Fact rows: 1982472
- Pre run score: 0.9925951569541338123536980155
- Post run score: 0.9950011106935716040620836748

Rule pass rates:

- post A1 reading_value: failed 72431 / tested 1940484 = pass 0.9626737453130249978871250678
- post A2 reading_value: failed 90061 / tested 1940484 = pass 0.9535883831044213711630706566
- post C1 timestamp_local: failed 0 / tested 1982472 = pass 1
- post C2 reading_value: failed 41988 / tested 1982472 = pass 0.9788203818263259203660883987
- post C3 sqm: failed 0 / tested 113 = pass 1
- post C4 timestamp_local: failed 36 / tested 35088 = pass 0.9989740082079343365253077975
- post C5 timestamp_local: failed 0 / tested 1 = pass 1
- post K1 building_id: failed 0 / tested 113 = pass 1
- post K2 site_id: failed 0 / tested 2 = pass 1
- post K3 electricity_flag: failed 0 / tested 1636 = pass 1
- post K4 sqft: failed 0 / tested 113 = pass 1
- post U1 building_id: failed 0 / tested 1636 = pass 1
- post U2 timestamp_text: failed 0 / tested 17544 = pass 1
- post U3 site_id,timestamp_text: failed 0 / tested 331166 = pass 1
- post V1 timestamp_text: failed 0 / tested 348710 = pass 1
- post V2 reading_value: failed 0 / tested 1940484 = pass 1
- post V3 timestamp_local: failed 0 / tested 1982472 = pass 1
- post V4 timestamp_local: failed 0 / tested 1982472 = pass 1
- post V5 sqm: failed 0 / tested 113 = pass 1
- post V6 air_temperature: failed 0 / tested 35048 = pass 1
- post V6 cloud_coverage: failed 0 / tested 13663 = pass 1
- post V6 precip_depth_1hr: failed 0 / tested 16420 = pass 1
- post V6 precip_depth_6hr: failed 0 / tested 1584 = pass 1
- post V6 wind_direction: failed 0 / tested 34520 = pass 1
- post V6 wind_speed: failed 0 / tested 35014 = pass 1
- pre A1 reading_value: failed 72431 / tested 1940484 = pass 0.9626737453130249978871250678
- pre A2 reading_value: failed 90061 / tested 1940484 = pass 0.9535883831044213711630706566
- pre C1 timestamp_local: failed 0 / tested 1982472 = pass 1
- pre C2 reading_value: failed 41988 / tested 1982472 = pass 0.9788203818263259203660883987
- pre C3 sqm: failed 0 / tested 113 = pass 1
- pre C4 timestamp_local: failed 36 / tested 35088 = pass 0.9989740082079343365253077975
- pre C5 timestamp_local: failed 0 / tested 1 = pass 1
- pre K1 building_id: failed 0 / tested 113 = pass 1
- pre K2 site_id: failed 0 / tested 2 = pass 1
- pre K3 electricity_flag: failed 0 / tested 1636 = pass 1
- pre K4 sqft: failed 0 / tested 113 = pass 1
- pre U1 building_id: failed 0 / tested 1636 = pass 1
- pre U2 timestamp_text: failed 0 / tested 17544 = pass 1
- pre U3 site_id,timestamp_text: failed 0 / tested 331166 = pass 1
- pre V1 timestamp_text: failed 0 / tested 348710 = pass 1
- pre V2 reading_value: failed 0 / tested 1940484 = pass 1
- pre V3 timestamp_local: failed 0 / tested 1982472 = pass 1
- pre V4 timestamp_local: failed 0 / tested 1982472 = pass 1
- pre V5 sqm: failed 0 / tested 113 = pass 1
- pre V6 air_temperature: failed 0 / tested 35048 = pass 1
- pre V6 cloud_coverage: failed 232 / tested 13895 = pass 0.9833033465275278877293990644
- pre V6 precip_depth_1hr: failed 1020 / tested 17440 = pass 0.9415137614678899082568807339
- pre V6 precip_depth_6hr: failed 480 / tested 2064 = pass 0.7674418604651162790697674419
- pre V6 wind_direction: failed 0 / tested 34520 = pass 1
- pre V6 wind_speed: failed 0 / tested 35014 = pass 1

- Fact rows flagged anomaly_iqr: 72431
- Fact rows flagged anomaly_z: 90061

## Run 5

Counts below were read from PostgreSQL after this run.

- Status: success
- Duration seconds: 188.969
- Distinct rule ids: 20
- Raw rows: `{"building": 1636, "weather": 331166, "electricity": 17544, "meter_columns": 1578}`
- Staging rows: `{"building": 1636, "weather": 35052, "meter_reading_long": 1982472}`
- Quarantine rows: 0
- Fact rows: 1982472
- Pre run score: 0.9925951569541338123536980155
- Post run score: 0.9950011106935716040620836748

Rule pass rates:

- post A1 reading_value: failed 72431 / tested 1940484 = pass 0.9626737453130249978871250678
- post A2 reading_value: failed 90061 / tested 1940484 = pass 0.9535883831044213711630706566
- post C1 timestamp_local: failed 0 / tested 1982472 = pass 1
- post C2 reading_value: failed 41988 / tested 1982472 = pass 0.9788203818263259203660883987
- post C3 sqm: failed 0 / tested 113 = pass 1
- post C4 timestamp_local: failed 36 / tested 35088 = pass 0.9989740082079343365253077975
- post C5 timestamp_local: failed 0 / tested 1 = pass 1
- post K1 building_id: failed 0 / tested 113 = pass 1
- post K2 site_id: failed 0 / tested 2 = pass 1
- post K3 electricity_flag: failed 0 / tested 1636 = pass 1
- post K4 sqft: failed 0 / tested 113 = pass 1
- post U1 building_id: failed 0 / tested 1636 = pass 1
- post U2 timestamp_text: failed 0 / tested 17544 = pass 1
- post U3 site_id,timestamp_text: failed 0 / tested 331166 = pass 1
- post V1 timestamp_text: failed 0 / tested 348710 = pass 1
- post V2 reading_value: failed 0 / tested 1940484 = pass 1
- post V3 timestamp_local: failed 0 / tested 1982472 = pass 1
- post V4 timestamp_local: failed 0 / tested 1982472 = pass 1
- post V5 sqm: failed 0 / tested 113 = pass 1
- post V6 air_temperature: failed 0 / tested 35048 = pass 1
- post V6 cloud_coverage: failed 0 / tested 13663 = pass 1
- post V6 precip_depth_1hr: failed 0 / tested 16420 = pass 1
- post V6 precip_depth_6hr: failed 0 / tested 1584 = pass 1
- post V6 wind_direction: failed 0 / tested 34520 = pass 1
- post V6 wind_speed: failed 0 / tested 35014 = pass 1
- pre A1 reading_value: failed 72431 / tested 1940484 = pass 0.9626737453130249978871250678
- pre A2 reading_value: failed 90061 / tested 1940484 = pass 0.9535883831044213711630706566
- pre C1 timestamp_local: failed 0 / tested 1982472 = pass 1
- pre C2 reading_value: failed 41988 / tested 1982472 = pass 0.9788203818263259203660883987
- pre C3 sqm: failed 0 / tested 113 = pass 1
- pre C4 timestamp_local: failed 36 / tested 35088 = pass 0.9989740082079343365253077975
- pre C5 timestamp_local: failed 0 / tested 1 = pass 1
- pre K1 building_id: failed 0 / tested 113 = pass 1
- pre K2 site_id: failed 0 / tested 2 = pass 1
- pre K3 electricity_flag: failed 0 / tested 1636 = pass 1
- pre K4 sqft: failed 0 / tested 113 = pass 1
- pre U1 building_id: failed 0 / tested 1636 = pass 1
- pre U2 timestamp_text: failed 0 / tested 17544 = pass 1
- pre U3 site_id,timestamp_text: failed 0 / tested 331166 = pass 1
- pre V1 timestamp_text: failed 0 / tested 348710 = pass 1
- pre V2 reading_value: failed 0 / tested 1940484 = pass 1
- pre V3 timestamp_local: failed 0 / tested 1982472 = pass 1
- pre V4 timestamp_local: failed 0 / tested 1982472 = pass 1
- pre V5 sqm: failed 0 / tested 113 = pass 1
- pre V6 air_temperature: failed 0 / tested 35048 = pass 1
- pre V6 cloud_coverage: failed 232 / tested 13895 = pass 0.9833033465275278877293990644
- pre V6 precip_depth_1hr: failed 1020 / tested 17440 = pass 0.9415137614678899082568807339
- pre V6 precip_depth_6hr: failed 480 / tested 2064 = pass 0.7674418604651162790697674419
- pre V6 wind_direction: failed 0 / tested 34520 = pass 1
- pre V6 wind_speed: failed 0 / tested 35014 = pass 1

- Fact rows flagged anomaly_iqr: 72431
- Fact rows flagged anomaly_z: 90061

## Run 6

Counts below were read from PostgreSQL after this run.

- Status: success
- Duration seconds: 125.972
- Distinct rule ids: 20
- Raw rows: `{"building": 1636, "weather": 331166, "electricity": 17544, "meter_columns": 1578}`
- Staging rows: `{"building": 1636, "weather": 35052, "meter_reading_long": 1982472}`
- Quarantine rows: 0
- Fact rows: 1982472
- Pre run score: 0.9925951569541338123536980155
- Post run score: 0.9950011106935716040620836748

Rule pass rates:

- post A1 reading_value: failed 72431 / tested 1940484 = pass 0.9626737453130249978871250678
- post A2 reading_value: failed 90061 / tested 1940484 = pass 0.9535883831044213711630706566
- post C1 timestamp_local: failed 0 / tested 1982472 = pass 1
- post C2 reading_value: failed 41988 / tested 1982472 = pass 0.9788203818263259203660883987
- post C3 sqm: failed 0 / tested 113 = pass 1
- post C4 timestamp_local: failed 36 / tested 35088 = pass 0.9989740082079343365253077975
- post C5 timestamp_local: failed 0 / tested 1 = pass 1
- post K1 building_id: failed 0 / tested 113 = pass 1
- post K2 site_id: failed 0 / tested 2 = pass 1
- post K3 electricity_flag: failed 0 / tested 1636 = pass 1
- post K4 sqft: failed 0 / tested 113 = pass 1
- post U1 building_id: failed 0 / tested 1636 = pass 1
- post U2 timestamp_text: failed 0 / tested 17544 = pass 1
- post U3 site_id,timestamp_text: failed 0 / tested 331166 = pass 1
- post V1 timestamp_text: failed 0 / tested 348710 = pass 1
- post V2 reading_value: failed 0 / tested 1940484 = pass 1
- post V3 timestamp_local: failed 0 / tested 1982472 = pass 1
- post V4 timestamp_local: failed 0 / tested 1982472 = pass 1
- post V5 sqm: failed 0 / tested 113 = pass 1
- post V6 air_temperature: failed 0 / tested 35048 = pass 1
- post V6 cloud_coverage: failed 0 / tested 13663 = pass 1
- post V6 precip_depth_1hr: failed 0 / tested 16420 = pass 1
- post V6 precip_depth_6hr: failed 0 / tested 1584 = pass 1
- post V6 wind_direction: failed 0 / tested 34520 = pass 1
- post V6 wind_speed: failed 0 / tested 35014 = pass 1
- pre A1 reading_value: failed 72431 / tested 1940484 = pass 0.9626737453130249978871250678
- pre A2 reading_value: failed 90061 / tested 1940484 = pass 0.9535883831044213711630706566
- pre C1 timestamp_local: failed 0 / tested 1982472 = pass 1
- pre C2 reading_value: failed 41988 / tested 1982472 = pass 0.9788203818263259203660883987
- pre C3 sqm: failed 0 / tested 113 = pass 1
- pre C4 timestamp_local: failed 36 / tested 35088 = pass 0.9989740082079343365253077975
- pre C5 timestamp_local: failed 0 / tested 1 = pass 1
- pre K1 building_id: failed 0 / tested 113 = pass 1
- pre K2 site_id: failed 0 / tested 2 = pass 1
- pre K3 electricity_flag: failed 0 / tested 1636 = pass 1
- pre K4 sqft: failed 0 / tested 113 = pass 1
- pre U1 building_id: failed 0 / tested 1636 = pass 1
- pre U2 timestamp_text: failed 0 / tested 17544 = pass 1
- pre U3 site_id,timestamp_text: failed 0 / tested 331166 = pass 1
- pre V1 timestamp_text: failed 0 / tested 348710 = pass 1
- pre V2 reading_value: failed 0 / tested 1940484 = pass 1
- pre V3 timestamp_local: failed 0 / tested 1982472 = pass 1
- pre V4 timestamp_local: failed 0 / tested 1982472 = pass 1
- pre V5 sqm: failed 0 / tested 113 = pass 1
- pre V6 air_temperature: failed 0 / tested 35048 = pass 1
- pre V6 cloud_coverage: failed 232 / tested 13895 = pass 0.9833033465275278877293990644
- pre V6 precip_depth_1hr: failed 1020 / tested 17440 = pass 0.9415137614678899082568807339
- pre V6 precip_depth_6hr: failed 480 / tested 2064 = pass 0.7674418604651162790697674419
- pre V6 wind_direction: failed 0 / tested 34520 = pass 1
- pre V6 wind_speed: failed 0 / tested 35014 = pass 1

- Fact rows flagged anomaly_iqr: 72431
- Fact rows flagged anomaly_z: 90061

