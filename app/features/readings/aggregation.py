"""SQL that averages readings per bucket of time."""

import sqlite3

from app.features.readings.schemas import AveragePoint

# Integer division puts each reading in the bucket that starts at or before it.
_AVERAGE_PER_BUCKET = """
SELECT
  measured_at / ? * ? AS start,
  AVG(co2_ppm),
  AVG(temperature_c),
  AVG(humidity_percent),
  COUNT(*)
FROM readings
WHERE device = ? AND measured_at >= ? AND measured_at < ?
GROUP BY start
ORDER BY start
"""


def average_per_bucket(
    connection: sqlite3.Connection, device: str, from_: int, to: int, bucket_s: int
) -> list[AveragePoint]:
    """Average one device's readings in a time range per bucket of time.

    Buckets without a reading are left out, and the averages are not rounded.

    Args:
        connection: The database to read from.
        device: The device whose readings are averaged.
        from_: Unix seconds; readings measured at or after it are used.
        to: Unix seconds; readings measured before it are used.
        bucket_s: The length of a bucket in seconds.

    Returns:
        One point per bucket that holds a reading, in order of `start`.
    """
    rows = connection.execute(
        _AVERAGE_PER_BUCKET,
        (bucket_s, bucket_s, device, from_, to),
    )
    return [
        AveragePoint(
            start=start,
            co2_ppm_avg=co2_ppm_avg,
            temperature_c_avg=temperature_c_avg,
            humidity_percent_avg=humidity_percent_avg,
            count=count,
        )
        for start, co2_ppm_avg, temperature_c_avg, humidity_percent_avg, count in rows
    ]
