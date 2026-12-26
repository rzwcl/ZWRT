# SPDX-License-Identifier: GPL-2.0-only
#
# ZTE ZXHN G7615TV2 (China Telecom, VID162) -- wired-management RAM profile.
#
# Four MDIO0 PHYs (10..13) are exposed through the ZX279133 direct-SMAC path.
# The NPPT/UNI-SerDes path is kept as a separate WAN interface.
#
# MT7915E is intentionally not installed in this recovery image: normal boot
# currently stalls when its PCI probe begins. Re-enable Wi-Fi after the
# management LAN is working and the driver probe issue has been isolated.
#
# The OEM flash layout still has unresolved overlapping kernel/rootfs slots.
# This profile emits no sysupgrade image and is only for U-Boot/TFTP RAM boot.

define Device/zte_g7615tv2
  $(Device/zte-xgpon-onu)
  DEVICE_VENDOR := ZTE
  DEVICE_MODEL := ZXHN G7615TV2
  DEVICE_VARIANT := China Telecom VID162
  DEVICE_DTS := zx279133-zte-g7615tv2
  DEVICE_DTS_CONFIG := conf@133wifi
  DEVICE_PACKAGES += \
	kmod-zte-direct-ge \
	kmod-zte-npu-pon \
	luci-base \
	luci-mod-admin-full \
	luci-app-firewall \
	luci-theme-bootstrap \
	uhttpd \
	uhttpd-mod-ubus \
	uhttpd-mod-ucode \
	dropbear \
	dnsmasq-full \
	firewall4 \
	nftables-json \
	zte-wlan-caldata
  IMAGES :=
  SUPPORTED_DEVICES := zte,g7615tv2 zte,zxhn-g7615tv2
endef
TARGET_DEVICES += zte_g7615tv2
