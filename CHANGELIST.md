# Changes for the next revision

Known changes to make in the next hardware revision. The current boards (rev3.3) ship as they are.

| Change | Why |
| --- | --- |
| Split the 6-pin peripheral connector (U14: +4v5, GND, PIO UART1 RX/TX, I2C0 SDA/SCL) into a 4-pin serial and a 4-pin I2C connector | Betaflight connector standard v2.0 deprecated the 6-pin UART + I2C layout: it is physically the same as the 6-pin digital VTX connector, which carries 8 to 26 V |
| Gyro (U9) still open. Candidate: BMI423 | Betaflight accepts the BMI270 only as a second source. The ICM-42688-P is too expensive. The BMI423 driver is on Betaflight master (#15742, uses the BMI270 pin-out) but not in 2026.6 |
