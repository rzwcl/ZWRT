#!/usr/bin/env python3
# This diagnostic build deliberately links both link-up driver objects into vmlinux.
"""Inject serial-visible ZXDBG markers into the final patched G7615TV2 GE link-up path."""
from pathlib import Path

BUILD_DIR = Path("build_dir")
DRIVER_PARTS = ("drivers", "net", "ethernet", "zte")


def find_driver_source(filename: str) -> Path:
    if not BUILD_DIR.is_dir():
        raise SystemExit("build_dir is missing; run make target/linux/prepare first")
    matches = []
    for path in BUILD_DIR.rglob(filename):
        if not path.is_file():
            continue
        parts = path.parts
        if any(tuple(parts[i:i + len(DRIVER_PARTS)]) == DRIVER_PARTS
               for i in range(len(parts) - len(DRIVER_PARTS) + 1)):
            matches.append(path)
    matches = sorted(set(matches))
    if len(matches) != 1:
        raise SystemExit(
            f"Expected exactly one generated {filename}, found {len(matches)}:\n"
            + "\n".join(str(p) for p in matches)
        )
    return matches[0]


def add_printk_include(text: str, filename: str) -> str:
    if "#include <linux/printk.h>" in text:
        return text
    marker = "// SPDX-License-Identifier: GPL-2.0-only\n"
    if text.count(marker) != 1:
        raise SystemExit(f"{filename}: SPDX marker not found exactly once")
    return text.replace(marker, marker + "\n#include <linux/printk.h>\n", 1)


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count}: {old!r}")
    return text.replace(old, new, 1)


def edit_function(text: str, start_marker: str, end_marker: str,
                  edits: list[tuple[str, str, str]], filename: str) -> str:
    start = text.find(start_marker)
    if start < 0 or text.find(start_marker, start + 1) >= 0:
        raise SystemExit(f"{filename}: function start missing or ambiguous: {start_marker}")
    end = text.find(end_marker, start + len(start_marker))
    if end < 0:
        raise SystemExit(f"{filename}: function end marker not found: {end_marker}")
    body = text[start:end]
    for old, new, label in edits:
        body = replace_once(body, old, new, f"{filename}: {label}")
    return text[:start] + body + text[end:]


def patch_mac(path: Path) -> None:
    text = add_printk_include(path.read_text(), path.name)
    # Patch 728 replaced the old direct 0x00b8 writes with NPPT gate helpers.
    text = edit_function(
        text,
        "void zx279133_smac_init(struct zx279133_eth *eth, unsigned int smac_idx)",
        "void zx279133_smac_link_up(",
        [
            ("\tu32 val;\n\n\t/* Ensure 25MHz",
             '\tu32 val;\n\n\tpr_emerg("ZXDBG init enter idx=%u\\n", smac_idx);\n\n\t/* Ensure 25MHz',
             "init enter"),
            ("writel(val & ~GENMASK(25, 23), uni_reg);",
             'writel(val & ~GENMASK(25, 23), uni_reg);\n\tpr_emerg("ZXDBG init 1 uni\\n");',
             "init uni"),
            ("writel(val & ~BIT(18), runt_reg);",
             'writel(val & ~BIT(18), runt_reg);\n\tpr_emerg("ZXDBG init 2 runt\\n");',
             "init runt"),
            ("\t/* Disable SOPC auto gate (0x00b8 BIT(4) = 0) */\n"
             "\t{\n"
             "\t\tu32 gate = zx279133_nppt_gate_get(eth, BIT(4));",
             '\t/* Disable SOPC auto gate (0x00b8 BIT(4) = 0) */\n'
             '\t{\n'
             '\t\tu32 gate = zx279133_nppt_gate_get(eth, BIT(4));\n'
             '\t\tpr_emerg("ZXDBG init 3 gateoff\\n");',
             "init gateoff"),
            ("writel(0x00ba2200, smac + 0x0000);",
             'writel(0x00ba2200, smac + 0x0000);\n\t\tpr_emerg("ZXDBG init 4 txdis\\n");',
             "init txdis"),
            ("writel(val | ZX279133_SMAC_RESET_BIT(smac_idx), reset);",
             'writel(val | ZX279133_SMAC_RESET_BIT(smac_idx), reset);\n'
             '\t\tpr_emerg("ZXDBG init 5 resetpulse\\n");',
             "init resetpulse"),
            ("writel(readl(smac + 0x0d30) | BIT(5), smac + 0x0d30);",
             'writel(readl(smac + 0x0d30) | BIT(5), smac + 0x0d30);\n'
             '\t\tpr_emerg("ZXDBG init 6 regs\\n");',
             "init regs"),
            ("zx279133_nppt_gate_put(eth, gate);\n\t}",
             'zx279133_nppt_gate_put(eth, gate);\n'
             '\t\tpr_emerg("ZXDBG init done idx=%u\\n", smac_idx);\n\t}',
             "init done"),
        ],
        path.name,
    )

    # Patch 737 added rx_pause to this SMAC function and its caller.
    text = edit_function(
        text,
        "void zx279133_smac_link_up(",
        "void zx279133_smac_link_down(",
        [
            ("\tu32 gate, val;\n\n\tzx279133_smac_init(eth, smac_idx);",
             '\tu32 gate, val;\n\n'
             '\tpr_emerg("ZXDBG linkup enter idx=%u speed=%d duplex=%d\\n", smac_idx, speed, duplex);\n'
             '\tzx279133_smac_init(eth, smac_idx);',
             "linkup enter"),
            ("zx279133_smac_init(eth, smac_idx);",
             'zx279133_smac_init(eth, smac_idx);\n\tpr_emerg("ZXDBG linkup A after_init\\n");',
             "linkup after init"),
            ("writel(conf, smac + 0x0000);",
             'writel(conf, smac + 0x0000);\n\tpr_emerg("ZXDBG linkup B conf=%x\\n", conf);',
             "linkup conf"),
            ("writel(val, eth->base + 0x343f0);",
             'writel(val, eth->base + 0x343f0);\n\tpr_emerg("ZXDBG linkup C duplex\\n");',
             "linkup duplex"),
            ("\treadl_poll_timeout(eth->base + ZX279133_SMAC_SOPC_READY(smac_idx),\n"
             "\t\t\t   val, val & BIT(0), 100, 10000);",
             '\treadl_poll_timeout(eth->base + ZX279133_SMAC_SOPC_READY(smac_idx),\n'
             '\t\t\t   val, val & BIT(0), 100, 10000);\n'
             '\tpr_emerg("ZXDBG linkup D poll val=%x\\n", val);',
             "linkup poll"),
            ("writel(1, eth->base + ZX279133_SMAC_SOPC_SEND_ENABLE(smac_idx));",
             'writel(1, eth->base + ZX279133_SMAC_SOPC_SEND_ENABLE(smac_idx));\n'
             '\tpr_emerg("ZXDBG linkup E send_en\\n");',
             "linkup send enable"),
            ("zx279133_nppt_gate_put(eth, gate);\n}",
             'zx279133_nppt_gate_put(eth, gate);\n'
             '\tpr_emerg("ZXDBG linkup F gate\\n");\n'
             '\tpr_emerg("ZXDBG linkup done\\n");\n}',
             "linkup gate and done"),
        ],
        path.name,
    )
    path.write_text(text)


def patch_netdev(path: Path) -> None:
    text = add_printk_include(path.read_text(), path.name)
    # Patch 737 renamed sg351_ge_link_up to zx279133_ge_link_up and added rx_pause.
    text = edit_function(
        text,
        "static void zx279133_ge_link_up(",
        "static void zx279133_ge_link_down(",
        [
            ("\tint p;\n\n\tmutex_lock(&eth->xmac_lock);",
             '\tint p;\n\n'
             '\tpr_emerg("ZXDBG ge_link_up enter mac=%u speed=%d\\n", mac_idx, speed);\n'
             '\tmutex_lock(&eth->xmac_lock);',
             "GE link-up enter"),
            ("\tif (eth->hardware_prepared)\n"
             "\t\tzx279133_smac_link_up(eth, mac_idx, speed, duplex, rx_pause);\n",
             '\tpr_emerg("ZXDBG ge_link_up before smac\\n");\n'
             '\tif (eth->hardware_prepared)\n'
             '\t\tzx279133_smac_link_up(eth, mac_idx, speed, duplex, rx_pause);\n'
             '\tpr_emerg("ZXDBG ge_link_up after smac\\n");\n',
             "GE around SMAC call"),
        ],
        path.name,
    )
    path.write_text(text)


def patch_ge(path: Path) -> None:
    text = add_printk_include(path.read_text(), path.name)
    # Patch 737 renamed sg351_ge_adjust_link to zx279133_ge_adjust_link.
    text = edit_function(
        text,
        "static void zx279133_ge_adjust_link(struct net_device *ndev)",
        "/*\n * Only apply ZTE's internal ZX279051 GE PHY",
        [
            ("\tbool tx_pause = false, rx_pause = false;\n\n\tif (!phydev",
             '\tbool tx_pause = false, rx_pause = false;\n\n'
             '\tpr_emerg("ZXDBG adjust_link enter link=%d\\n", phydev ? phydev->link : -1);\n'
             '\tif (!phydev',
             "adjust_link enter"),
            ("\t\t\t\t\t\t       rx_pause);\n"
             "\t\tnetif_carrier_on(ndev);",
             '\t\t\t\t\t\t       rx_pause);\n'
             '\t\tpr_emerg("ZXDBG adjust_link A\\n");\n'
             '\t\tnetif_carrier_on(ndev);',
             "adjust_link after GE link-up"),
            ("\t\tnetif_tx_wake_all_queues(ndev);",
             '\t\tnetif_tx_wake_all_queues(ndev);\n'
             '\t\tpr_emerg("ZXDBG adjust_link B carrier\\n");',
             "adjust_link carrier"),
        ],
        path.name,
    )
    path.write_text(text)


def force_linkup_drivers_builtin(path: Path) -> None:
    text = path.read_text()
    text = replace_once(
        text,
        "obj-$(CONFIG_ZTE_ZX279133_ETH) += npu.o",
        "obj-y += npu.o",
        "Kbuild: force NPU/SMAC core into kernel image",
    )
    text = replace_once(
        text,
        "obj-$(CONFIG_ZTE_ZX279133_DIRECT_GE) += zx279133-ge.o",
        "obj-y += zx279133-ge.o",
        "Kbuild: force direct GE netdev into kernel image",
    )
    path.write_text(text)
    check = path.read_text()
    if "obj-y += npu.o" not in check or "obj-y += zx279133-ge.o" not in check:
        raise SystemExit("Kbuild built-in conversion did not persist")
    print("Forced npu.o and zx279133-ge.o into vmlinux (built-in, not .ko)")


def main() -> None:
    files = {
        "mac": find_driver_source("zx279133-mac.c"),
        "netdev": find_driver_source("zx279133-netdev.c"),
        "ge": find_driver_source("zx279133-ge.c"),
    }
    for label, path in files.items():
        if "ZXDBG " in path.read_text():
            raise SystemExit(f"{path}: ZXDBG markers already exist; refusing duplicate injection")
        print(f"Injecting {label}: {path}")

    patch_mac(files["mac"])
    patch_netdev(files["netdev"])
    patch_ge(files["ge"])
    force_linkup_drivers_builtin(files["mac"].parent / "Makefile")

    total = sum(p.read_text().count("ZXDBG ") for p in files.values())
    if total != 22:
        raise SystemExit(f"Expected 22 ZXDBG markers, found {total}")
    print(f"ZXDBG instrumentation inserted successfully: {total} markers")


if __name__ == "__main__":
    main()
