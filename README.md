# OpenFC Lite 30x30

Open source Betaflight flight controller built on the RP2354B, 30.5 x 30.5 mm
mounting pattern, part of the incutec OpenDrone line.

<p>
<img src="images/front.png" width="400" alt="OpenFC Lite 30x30 top" />
<img src="images/back.png" width="400" alt="OpenFC Lite 30x30 bottom" />
</p>

[![Status](https://img.shields.io/endpoint?url=https://opendrone.be/api/status/OpenFC-Lite.json)](https://github.com/OpenDrone-hw/.github/blob/main/CONTRIBUTING.md#the-life-of-a-project)
[![Shop](https://img.shields.io/badge/shop-opendrone.be-ffb700)](https://opendrone.be/products/openfc-lite?Model=30%C3%9730)
[![Discord](https://img.shields.io/badge/Discord-%23flight--controllers-5865F2?logo=discord&logoColor=white)](https://discord.com/channels/1494019459822653512/1494783056026796262)
[![Video](https://img.shields.io/badge/YouTube-How%20Flight%20Controllers%20Work-FF0000?logo=youtube&logoColor=white)](https://www.youtube.com/watch?v=XDYZoMRJFeQ)
[![OSHWA](https://img.shields.io/badge/OSHWA-BE000026-0099b0)](https://certification.oshwa.org/be000026.html)

## Specifications

| | |
|---|---|
| Firmware | Betaflight |
| MCU | RP2354B |
| IMU | BMI270 |
| Barometer | None |
| Blackbox | microSD |
| OSD | Analog and digital |
| UARTs | 4 |
| General-purpose I/O | 4 PWM-capable pins (GPIO28-31) on the 8-pin connector, bidirectional DShot in Betaflight |
| RX | External, CRSF or SBUS |
| Input | 3-8S* LiPo (9.0-33.6 V) |
| BEC | 10 V switchable + 5 V always-on, 3.5 A |
| Current sense | Yes |
| USB | USB-C |
| Mounting | 30.5 x 30.5 mm, 4.0 mm holes |
| Dimensions | 37.9 x 37.9 mm |
| PCB | 6-layer, 1.6 mm |

* 2S also works. The 10 V output then drops to battery voltage.

DJI O3 or O4 together with a receiver: remove the SBUS wire (pin 6) from the DJI cable. Connector pin 6 is on the same net as the RX1 pad (UART1 RX, the default receiver input), so the air unit's SBUS output and the receiver drive one line and the receiver is not detected.

Technical write-up, part list and layout constraints: [AGENTS.md](AGENTS.md).

The schematic is also published as a PDF, so you can read it without KiCad:
open the [latest release](https://github.com/OpenDrone-hw/OpenFC-Lite/releases/latest)
and download `OpenFC-Lite-<rev>-schematic.pdf` from its assets.

## Firmware

Which build a board ships with, which file to install and how to update:
[opendrone.be/guides/flash](https://opendrone.be/guides/flash).

Official firmware: Betaflight 2026.12.x, target
[`OPENFC_LITE`](https://github.com/betaflight/config/tree/master/configs/ODRO/OPENFC_LITE) (`ODRO`).
The [rev3.3 image](firmware/) here is an OpenDrone build of Betaflight 2026.6.3.
Rev2 boards (no revision marking on the PCB) need the rev2 image from the
[archive](firmware/archive/): rev3.3 moves motor outputs to GPIOs that are
grounded on rev2.

### Build the rev3.3 image

Check out [betaflight `d6939ca`](https://github.com/OpenDrone-hw/betaflight/tree/d6939ca84d12bfe4b0f56fbb3495af1af1c97d0f)
and [betaflight-config `3b9d568`](https://github.com/OpenDrone-hw/betaflight-config/tree/3b9d568418e1f9f9987ab29de2426f628fd30091/configs/ODRO/OPENFC_LITE)
side by side. The target uses `config.h`, `config.mk` and `pico_flash_mem.ld`.
Start in a clean `betaflight/` tree with [Arm GCC 13.3.Rel1](https://github.com/OpenDrone-hw/betaflight/blob/baf5976e73618a0379da63f28613f7d0d5128bf2/OPENDRONE.md#build)
and `picotool` 2.3.0 on your path. The submodule pins Pico SDK `ee68c78d`.

```sh
git submodule update --init --checkout --recursive -- lib/modules/pico-sdk
SOURCE_DATE_EPOCH=1796315832 make \
  CONFIG=OPENFC_LITE \
  CONFIG_DIR=../betaflight-config \
  OPTIONS="USE_MAG USE_BARO" \
  PICOTOOL="$(command -v picotool)"
```

The timestamp reproduces the release build date. Compare the resulting
`obj/betaflight_2026.6.3_RP2350B_OPENFC_LITE.uf2` with the [rev3.3 file](firmware/).

For an RP2350A-family build example, see [OpenFC Lite Mini](https://github.com/OpenDrone-hw/betaflight-config/tree/3b9d568418e1f9f9987ab29de2426f628fd30091/configs/ODRO/OPENFC_LITE_MINI).
Its rev3.3 image uses `CONFIG=OPENFC_LITE_MINI` and `SOURCE_DATE_EPOCH=1796315823`.
The boards have different pin assignments. Use only the image for your board.

## Six-pin connectors on rev3.3

**Check the labels before connecting a cable.** Both sockets accept the
same plug but supply different voltages. In the [back view](images/back.png),
with USB-C on the left, the two sockets are along the bottom edge.

| Socket | Labels | Pin 1 |
|---|---|---|
| Left, video transmitter (U8) | `10V`, `SBUS` | Switched 10 V rail |
| Right, peripherals (U14) | `SDA`, `SCL` | +4v5 rail, marked `5V` |

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). What pairs with what, and what is
available: [opendrone.be](https://opendrone.be).

## License

Hardware licensed under [CERN-OHL-S-2.0](https://ohwr.org/cern_ohl_s_v2.txt),
see [LICENSE](LICENSE).
