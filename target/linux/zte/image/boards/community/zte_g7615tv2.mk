# SPDX-License-Identifier: GPL-2.0-only
#
# ZTE ZXHN G7615TV2 (China Telecom, VID162).
#
# The RAM recovery image and persistent NAND/UBI sysupgrade image share this
# board profile.  The candidate flash map preserves the six verified factory
# partitions, places a 16 MiB raw FIT kernel at 0x01700000, a shared 216 MiB
# UBI partition at 0x02700000, and reserves the final 1 MiB for NAND BBT.
#
# The flash layout must be checked against the unit's U-Boot mtdparts and a
# complete factory NAND backup before any sysupgrade is run.
#
# Keep the wired-management topology conservative: only verified direct-GE
# PHY11..13 are exposed as LAN2..LAN4.  MT7915E remains disabled until its
# PCI probe issue is resolved.

define Device/zte_g7615tv2
  $(Device/zte-xgpon-onu-nand-ubi)
  DEVICE_VENDOR := ZTE
  DEVICE_MODEL := ZXHN G7615TV2
  DEVICE_VARIANT := China Telecom VID162
  DEVICE_DTS := zx279133-zte-g7615tv2
  DEVICE_DTS_CONFIG := conf@133wifi
  KERNEL_SIZE := 16384k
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
	nftables-json
  SUPPORTED_DEVICES := zte,g7615tv2 zte,zxhn-g7615tv2
endef
TARGET_DEVICES += zte_g7615tv2
