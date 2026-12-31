SELECT
    System.Timestamp() AS window_end,
    category,
    COUNT(*) AS EventVolume,
    AVG(metric_value) AS AvgMetricValue,
    MAX(latency_ms) AS MaxLatencyMs
INTO StreamingOutput
FROM [electronics-events]
TIMESTAMP BY event_timestamp
GROUP BY category, TumblingWindow(second, 10)
