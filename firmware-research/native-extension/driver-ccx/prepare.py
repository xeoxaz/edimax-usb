from pathlib import Path
p = Path('/root/edimax-native-build/driver-source/rtlwifi/rtl8192cu/trx.c')
s = p.read_text()
needle = '#include "../rtl8192c/fw_common.h"\n'
add = '\n/* Explicitly armed, single descriptor-only CCX experiment. */\nstatic atomic_t edimax_report_armed = ATOMIC_INIT(0);\nstatic int edimax_report_set(const char *value, const struct kernel_param *kp)\n{\n bool arm;\n int ret = kstrtobool(value, &arm);\n if (ret) return ret;\n atomic_set(&edimax_report_armed, arm);\n return 0;\n}\nstatic int edimax_report_get(char *buffer, const struct kernel_param *kp)\n{\n return sysfs_emit(buffer, "%d\\n", atomic_read(&edimax_report_armed));\n}\nstatic const struct kernel_param_ops edimax_report_ops = {\n .set = edimax_report_set, .get = edimax_report_get,\n};\nmodule_param_cb(edimax_report_once, &edimax_report_ops, NULL, 0600);\nMODULE_PARM_DESC(edimax_report_once, "Arm a single Edimax unicast data CCX report");\n'
if not s.count(needle) == 1:
    raise AssertionError()
s = s.replace(needle, needle + add)
needle2 = '\t_rtl_fill_usb_tx_desc(txdesc);\n\t_rtl_tx_desc_checksum(txdesc);'
add2 = '\t/* Require the exact USB device and a data-frame unicast destination. */\n\tif (atomic_read(&edimax_report_armed) && ieee80211_is_data(fc) &&\n\t    !is_multicast_ether_addr(ieee80211_get_DA(hdr))) {\n\t\tstruct usb_device *udev = rtl_usbdev(rtl_usbpriv(hw))->udev;\n\t\tif (udev && le16_to_cpu(udev->descriptor.idVendor) == 0x7392 &&\n\t\t    le16_to_cpu(udev->descriptor.idProduct) == 0x7811 &&\n\t\t    le16_to_cpu(udev->descriptor.bcdDevice) == 0x0200 &&\n\t\t    atomic_cmpxchg(&edimax_report_armed, 1, 0) == 1) {\n\t\t\ttxdesc[2] |= cpu_to_le32(BIT(19));\n\t\t\tpr_info("rtl8192cu: Edimax one-shot CCX requested\\n");\n\t\t}\n\t}\n'
if not s.count(needle2) == 1:
    raise AssertionError()
s = s.replace(needle2, add2 + needle2)
p.write_text(s)
