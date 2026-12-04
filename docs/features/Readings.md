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

### Accuracy Range
The SCD41 specifies its accuracy only inside these ranges (datasheet 1.5). Both ends are inside.

| Field | Accuracy range |
|---|---|
| `co2_ppm` | 400 to 5000 |
| `temperature_c` | -10 to 60 |

`humidity_percent` has no narrower range: its accuracy is specified for all of 0 to 100.

A value outside its range is stored and used like any other, also for the verdict. The server judges it when it answers "List the Devices", and names the field in `outside_accuracy_range`. The averages do not mark such values.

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

### 2. List the Devices
- Summary: The current state of every device: its latest reading and its ventilation verdict.
- Method: `GET /api/devices`
- Request(Input)
  - No header and no parameters. Reading needs no token.
- Response(Output)
  - `200 OK`: a JSON array with one item for each device that has a reading, in order of `device`. With no readings, an empty array.
    ```json
    [
      {
        "device": "living-room",
        "ventilation_needed": true,
        "stale": false,
        "outside_accuracy_range": [],
        "latest": {
          "device": "living-room",
          "co2_ppm": 1042,
          "temperature_c": 23.4,
          "humidity_percent": 41.2,
          "rssi_dbm": -58,
          "uptime_s": 86400,
          "measured_at": 1796274300
        }
      }
    ]
    ```
    - `latest`: the device's Reading with the greatest `measured_at`. If several share it, the one stored last.
    - `ventilation_needed`: the device's Ventilation Verdict after all of its readings.
    - `stale`: true when `measured_at` of `latest` is more than 600 seconds before the server's time. The device has stopped sending, and `ventilation_needed` is only its last verdict.
    - `outside_accuracy_range`: the names of the fields of `latest` whose value is outside its Accuracy Range, in the order `co2_ppm`, `temperature_c`. Usually empty; for a reading of 380 ppm, `["co2_ppm"]`.

The verdict is not stored. It is computed when asked for: it is "needed" exactly when the device's latest reading outside 801 to 999 is 1000 or more. A reading stored late with an earlier `measured_at` therefore needs no correction.

### 3. Averages of a Device
- Summary: The readings of one device in a time range, averaged per bucket of time, for a graph.
- Method: `GET /api/devices/{device}/averages`
- Request(Input)
  - No header. Reading needs no token.
  - Path `device`: a device name, with the allowed values of `device` in a Reading.
  - Query, all required:

    | Parameter | Type | Allowed values | Meaning |
    |---|---|---|---|
    | `from` | integer | 0 or more | Unix seconds. Readings with `measured_at` at or after it are used. |
    | `to` | integer | More than `from` | Unix seconds. Readings with `measured_at` before it are used. |
    | `bucket_s` | integer | 60 or more, and `(to - from) / bucket_s` at most 500 | Length of a bucket in seconds |

  - Example: `GET /api/devices/living-room/averages?from=1796188800&to=1796275200&bucket_s=300`
- Response(Output)
  - `200 OK`:
    ```json
    {
      "device": "living-room",
      "bucket_s": 300,
      "points": [
        {
          "start": 1796274300,
          "co2_ppm_avg": 812.4,
          "temperature_c_avg": 23.4,
          "humidity_percent_avg": 41.2,
          "count": 5
        }
      ]
    }
    ```
    - A reading belongs to the bucket whose `start` is `measured_at / bucket_s * bucket_s`, with integer division. When `from` is not a multiple of `bucket_s`, the first `start` is before `from`, and that bucket holds only the readings at or after `from`.
    - `points` is in order of `start`. A bucket with no reading is left out.
    - The three averages are numbers, not rounded. `count` is the number of readings in the bucket.
    - A device with no reading in the range, or a name no device has used, gives an empty `points`, not an error.
  - `422 Unprocessable Entity`: a parameter is missing or breaks the allowed values. Only the status code is part of the interface.

## Service Flow
- Step 1: [Receiving request and emitting response process step by step]

## Out of Scope
- An endpoint that returns stored readings as they are, without averaging.
- The lowest and highest value of a bucket.
- Deleting or renaming a device.

## Units of Work
Whoever plans the work (the head, when roles are used) maintains this list. Each unit is one feature branch with its own `plan.md`; leave Branch empty until the unit is planned. Where a unit stands is read from git (`scripts/integrate --status`), not written here.

| Unit | Branch |
|---|---|
| [What the unit delivers] | `feature/[unit-of-work]` |
