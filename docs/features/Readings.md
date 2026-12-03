# Feature Spec: Readings

## Overview
[Single liner for this Feature]

## Data and Models

### Entities
**Reading:** one measurement from one device.

| Field | Type | In a request | Allowed values | Meaning |
|---|---|---|---|---|
| `device` | string | required | 1 to 32 characters: lowercase letters, digits, hyphens | Name of the sending device, for example `living-room` |
| `co2_ppm` | integer | required | 0 to 40000 | CO2 concentration in ppm |
| `temperature_c` | number | required | -45 to 130 | Temperature in °C |
| `humidity_percent` | number | required | 0 to 100 | Relative humidity in % |
| `rssi_dbm` | integer | optional | -127 to 0 | Wi-Fi signal strength in dBm |
| `uptime_s` | integer | optional | 0 or more | Seconds since the device booted. A drop means it rebooted. |
| `measured_at` | integer | optional | More than 0, and at most 300 seconds ahead of the server's time | Unix seconds. If the device does not send it, the server uses the time it received the reading. |

Validation rejects only what the sensor cannot report. The bounds of `co2_ppm`, `temperature_c`, and `humidity_percent` are the output range of the SCD41 (datasheet 1.5), not the range in which its accuracy is specified (400 to 5000 ppm, -10 to 60 °C). A value outside the accuracy range, such as 380 ppm or 65 °C, is stored as it is. Judging such a value inaccurate is the application's job where it uses the reading, not validation's.

### Storage
```sql
CREATE TABLE readings (
  measured_at       INTEGER NOT NULL,  -- unix seconds; server time unless the device sent one
  device            TEXT    NOT NULL,
  co2_ppm           INTEGER NOT NULL,
  temperature_c     REAL    NOT NULL,
  humidity_percent  REAL    NOT NULL,
  rssi_dbm          INTEGER,
  uptime_s          INTEGER
);
CREATE INDEX idx_readings_device_measured_at ON readings(device, measured_at);
```

### Ventilation Verdict
Whether a room needs ventilation is judged from `co2_ppm` alone, with hysteresis:
- 1000 or more: ventilation is needed.
- 800 or less: ventilation is not needed.
- 801 to 999: the previous verdict stays.

Each device has its own verdict, which follows from that device's readings in order of `measured_at`. A device with no verdict yet starts at "not needed".

## API Interface (Endpoints)

### 1. Receive a Reading
- Summary: Store one reading sent by a device.
- Method: `POST /api/readings`
- Request(Input)
  - Header: `Authorization: Bearer <token>`, one fixed token
  - Body: a Reading as JSON
    ```json
    {
      "device": "living-room",
      "co2_ppm": 812,
      "temperature_c": 23.4,
      "humidity_percent": 41.2,
      "rssi_dbm": -58,
      "uptime_s": 86400,
      "measured_at": 1796274300
    }
    ```
- Response(Output)
  - `201 Created`: the stored Reading as JSON. `measured_at` is always present, whether or not the device sent it.
  - `401 Unauthorized`: the token is missing or wrong. The two cases are not told apart.
  - `422 Unprocessable Entity`: the body breaks the format or the allowed values. The response body is FastAPI's default validation error.

## Service Flow
- Step 1: [Receiving request and emitting response process step by step]

## Out of Scope
- [NOT-TO-IMPLEMENT for this feature]

## Units of Work
Whoever plans the work (the head, when roles are used) maintains this list. Each unit is one feature branch with its own `plan.md`; leave Branch empty until the unit is planned. Where a unit stands is read from git (`scripts/integrate --status`), not written here.

| Unit | Branch |
|---|---|
| [What the unit delivers] | `feature/[unit-of-work]` |
