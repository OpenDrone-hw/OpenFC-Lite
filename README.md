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
| Analog VTX control | SmartAudio or IRC Tramp, on pad TP0 |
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

DJI O3 or O4: the SBUS wire (VTX connector pin 6) reaches UART1 RX, the default receiver input, only through solder jumper JP1, which ships open. A receiver on the RX1 pad works with the stock DJI cable. To take SBUS from the air unit instead, bridge JP1. On rev3.3 boards pin 6 is wired to RX1 directly: remove the SBUS wire from the DJI cable when a receiver is fitted.

Technical write-up, part list and layout constraints: [AGENTS.md](AGENTS.md).

The schematic is also published as a PDF, so you can read it without KiCad:
open the [latest release](https://github.com/OpenDrone-hw/OpenFC-Lite/releases/latest)
and download `OpenFC-Lite-<rev>-schematic.pdf` from its assets.

## Firmware

The board runs Betaflight. INAV, ArduPilot and PX4 have no release for it.

Which build a board ships with, which file to install and how to update:
[opendrone.be/guides/flash](https://opendrone.be/guides/flash).

**Boards before rev3.4: connect the battery before you plug in USB.** USB on its
own can damage the 3.3 V and gyro regulators
([#125](https://github.com/OpenDrone-hw/OpenFC-Lite/issues/125)). The revision is printed on
the back of the board.

The [rev3.3 image](firmware/) here is an OpenDrone build of Betaflight 2026.6.3,
target [`OPENFC_LITE`](https://github.com/betaflight/config/tree/master/configs/ODRO/OPENFC_LITE)
(`ODRO`), the name upstream Betaflight uses for this board.
Despite its name it is the build flashed on both rev3.3 and rev3.4 boards.
Rev2 boards (no revision marking on the PCB) need the rev2 image from the
[archive](firmware/archive/): rev3.3 moves motor outputs to GPIOs that are
grounded on rev2.

### Build the rev3.3 and rev3.4 image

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
`obj/betaflight_2026.6.3_RP2350B_OPENFC_LITE.uf2` with the [rev3.3 file](firmware/), the file flashed on rev3.3 and rev3.4.

For an RP2350A-family build example, see [OpenFC Lite Mini](https://github.com/OpenDrone-hw/betaflight-config/tree/3b9d568418e1f9f9987ab29de2426f628fd30091/configs/ODRO/OPENFC_LITE_MINI).
Its ODRO build uses `CONFIG=OPENFC_LITE_MINI` and `SOURCE_DATE_EPOCH=1796315823`;
that file is archived there and is not the one flashed on Mini boards.
The boards have different pin assignments. Use only the image for your board.

## Connectors

In the [back view](images/back.png), USB-C is on the left. Pin 1 is listed
first; TX and RX are named from the controller's side.
This is rev3.4. The revision is printed on the back, next to the camera socket;
for an older board see [Rev3.3 boards](#rev33-boards).

| Socket | Where | Pins |
|---|---|---|
| ESC (P1), 8-pin | Top edge, right | +BATT, GND, current sense, ESC telemetry, M1-M4. The cable goes pin 1 to pin 1 on an OpenESC |
| Camera (U13), 3-pin | Top edge, left | 5 V, GND, video in |
| Serial (CN1), 4-pin | Left edge, above USB-C | 4.5 V (+4v5, also powered from USB), GND, PIO UART0 RX, TX |
| Video transmitter (U8), 6-pin | Bottom edge, left | Switched 10 V, GND, UART0 TX, RX, GND, DJI SBUS (to UART1 RX only through JP1) |
| Serial (U14), 4-pin | Bottom edge, right | 4.5 V (+4v5, marked `4.5v`, also powered from USB), GND, PIO UART1 RX, TX |

I2C0 is on solder pads (SDA, SCL), not on a socket. UART1 is on the solder
pads `RX1` (J9) and `TX1` (J13) only.

The 10 V output (U8 pin 1 and the `10V` pads) is on as soon as the battery is
connected, and off on USB power alone. Mode `USER1` in the Modes tab turns it off.

What the Betaflight 2026.6.3 build
([opendrone.be/guides/flash](https://opendrone.be/guides/flash)) puts on each
serial port by default:

| Betaflight port | Where | Default |
|---|---|---|
| UART0 | Video transmitter (U8) pins 3, 4 | MSP DisplayPort |
| UART1 | Pads `RX1` (J9), `TX1` (J13); U8 pin 6 through JP1 | Serial RX, CRSF |
| PIO UART0 | Serial (CN1) pins 3, 4 | nothing |
| PIO UART1 | Serial (U14) pins 3, 4; RX also on ESC (P1) pin 4 | nothing (ESC sensor off) |

A receiver on CN1 needs Serial RX moved to PIO UART0 in the Ports tab.

**Analog OSD**: Betaflight 2026.6.3 starts set up for a digital video system. In
the OSD tab set Video Format to Auto, PAL or NTSC and save.

**Analog VTX control** (SmartAudio or IRC Tramp): solder the control wire to pad
`TP0` and set PIO UART0 to `VTX (TBS SmartAudio)` or `VTX (IRC Tramp)` in the
Ports tab. `TX0` and `TX1` do not work for this: the VTX answers on the same
wire, and UART0 and UART1 cannot listen on their TX pin. With a GPS on U14 and
an LED strip as well, VTX control stays off, because the three share four PIO
state machines: put the GPS on `TX0` and `RX0`, which an analog VTX leaves free.

**GPS on U14**: set PIO UART1 to GPS in the Ports tab. The RX line (U14 pin 3)
is the same net as P1 pin 4, ESC telemetry. That is fine with OpenESC, which
leaves pin 4 unconnected; an ESC that drives its telemetry pin would fight the
GPS.

### Boards that report another firmware version

The steps above are for Betaflight 2026.6.3. Type `version` in the CLI tab to see
what your board runs; [updating](https://opendrone.be/guides/flash) is the
simplest way out of what follows.

**2026.12.0-alpha** sets each port in the tab of its function (GPS, Video
Transmitter, Motors); the Ports tab only shows them, and a Betaflight app older
than 2026.12 cannot save them. The ESC sensor is preset on PIO UART1, the port of
U14. When GPS and the ESC sensor claim one port, this version takes the port away
from both and turns GPS off, also when the ESC sensor switch is off. Free the
port first, in the CLI tab:

```
feature -ESC_SENSOR
set esc_sensor_uart = NONE
feature GPS
set gps_uart = PIOUART1
save
```

The 10 V output is always on with this version; `USER1` does nothing. With its
build `d593400` the analog OSD stays blank while the LED strip is on
([#80](https://github.com/OpenDrone-hw/OpenFC-Lite/issues/80)).

**2026.6.0-alpha** cannot do SmartAudio or IRC Tramp on any port.

### Rev3.3 boards

| Where | On rev3.3 |
|---|---|
| Serial (U14) | 6-pin: 4.5 V, GND, PIO UART1 RX (marked `TP1`), TX (marked `RP1`), SDA, SCL. The video transmitter plug (U8) looks the same, with 10 V on pin 1: a GPS plugged in there breaks |
| Front pads | The labels `TP1` and `RP1` are swapped here too: the pad marked `RP1` is TX |
| Serial (CN1) | Pin 1 is 5 V, not powered from USB |
| Video transmitter (U8) | Pin 6, DJI SBUS, is wired to UART1 RX directly, without JP1 |

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). What pairs with what, and what is
available: [opendrone.be](https://opendrone.be).

## License

Hardware licensed under [CERN-OHL-S-2.0](https://ohwr.org/cern_ohl_s_v2.txt),
see [LICENSE](LICENSE).
