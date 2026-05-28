# Project: EcoMonitor IoT
## System Overview
A network of low-power sensors for monitoring urban air quality and noise pollution.

## Hardware Stack
- ESP32 Microcontrollers
- SDS011 Particulate Matter Sensor
- LoRaWAN for long-range data transmission

## Data Pipeline
Sensors -> MQTT Broker -> InfluxDB -> Grafana Dashboard.
