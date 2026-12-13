"""Regression cases built from the board's own schematic, in memory."""

import copy
import os
import shutil
import unittest

import audit_design as audit


class ControllerAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cli = os.getenv("KICAD_CLI") or shutil.which("kicad-cli") or audit.MAC_CLI
        cls.source = audit.export(cli)
        cls.labels = audit.gpio_map((audit.ROOT / "AGENTS.md").read_text(encoding="utf-8"))

    def setUp(self):
        self.xml = copy.deepcopy(self.source)

    def test_gpio_map_and_filters(self):
        _, errors = audit.audit(self.xml, self.labels)
        self.assertEqual(errors, [])

    def test_missing_current_filter(self):
        # The capacitor goes on the MCU side of the resistor.
        self.xml.find('./components/comp[@ref="C15"]/value').text = "1n"
        _, errors = audit.audit(self.xml, self.labels)
        self.assertTrue(any("GPIO40" in item and "100 nF" in item for item in errors))

    def test_reversed_divider(self):
        self.xml.find('./components/comp[@ref="R1"]/value').text = "10k"
        self.xml.find('./components/comp[@ref="R2"]/value').text = "100k"
        _, errors = audit.audit(self.xml, self.labels)
        self.assertEqual(2, sum("VBAT divider" in item for item in errors))

    def test_connector_pin_swap(self):
        for node in self.xml.findall('./nets/net/node[@ref="P1"]'):
            if node.get("pin") in ("5", "6"):
                node.set("pin", str(11 - int(node.get("pin"))))
        _, errors = audit.audit(self.xml, self.labels)
        self.assertTrue(any("P1.5" in item and "MOTOR1" in item for item in errors))

    def test_different_target(self):
        with self.assertRaises(ValueError):
            audit.target_pins("#define BOARD_NAME OPENFC_LITE_MINI\n")

    def test_literal_target(self):
        header = ("#define BOARD_NAME OPENFC_LITE\n#define MANUFACTURER_ID ODRO\n"
                  "#define FC_TARGET_MCU RP2350B\n#define UART0_TX_PIN PA0\n")
        self.assertEqual(audit.target_pins(header), {"UART0_TX": 0})
        for invalid in [header.replace("PA0", "PA00"), header.replace("RP2350B", "RP2350A"),
                        header.replace("ODRO", "OPDR"), header + "#define MAX_PIN OTHER_PIN\n",
                        header + "#undef UART0_TX_PIN\n", header + "#define UART0_TX_PIN PA1\n"]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                audit.target_pins(invalid)


if __name__ == "__main__":
    unittest.main()
