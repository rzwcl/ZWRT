# SPDX-License-Identifier: GPL-2.0-only
#
# ZTE ZXHN G7615TV2 (China Telecom, VID162) -- first-stage RAM-only profile.
#
# The OEM FIT uses conf@133wifi. The board has two MT7916 PCIe devices and
# 512 MiB RAM. The OEM flash layout uses two kernel/rootfs slots with
# overlapping/nested partition descriptions; it is intentionally NOT mapped
# here. No sysupgrade image is emitted until flash/slot/rollback semantics are
# independently resolved and tested.
#
# The companion DTS is a discovery DTS: it enables UART, both OEM-enabled
# MDIO controllers, both PCIe roots and the MT7916 WOE window. NPPT, PON,
# Ethernet PHY bindings, USB, LEDs, and keys remain disabled or undefined
# until TV2-specific wiring is verified. Only the confirmed early SPI-NAND
# factory/configuration partitions are exposed read-only.

define Device/zte_g7615tv2
  $(Device/zte-xgpon-onu)
  DEVICE_VENDOR := ZTE
  DEVICE_MODEL := ZXHN G7615TV2
  DEVICE_VARIANT := China Telecom VID162
  DEVICE_DTS := zx279133-zte-g7615tv2
  DEVICE_DTS_CONFIG := conf@133wifi
  DEVICE_PACKAGES += \
	kmod-mt7915e \
	kmod-mt7916-firmware \
	wpad-openssl \
	zte-wlan-caldata \
	$(ZTE_WIFI_MESH_PACKAGES)
  IMAGES :=
  SUPPORTED_DEVICES := zte,g7615tv2 zte,zxhn-g7615tv2
endef
TARGET_DEVICES += zte_g7615tv2
