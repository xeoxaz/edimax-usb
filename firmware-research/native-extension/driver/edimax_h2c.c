// SPDX-License-Identifier: GPL-2.0
/* Isolated transport adapter, not a replacement rtl8192cu driver.
 * Delegates slot allocation and synchronization to the native exported sender.
 * No arbitrary command IDs, register access, persistent writes or firmware load.
 */
#include <linux/module.h>
#include <linux/debugfs.h>
#include <linux/netdevice.h>
#include <linux/rtnetlink.h>
#include <linux/usb.h>
#include <linux/uaccess.h>
#include <linux/capability.h>
#include <net/mac80211.h>
#include <net/net_namespace.h>

extern void rtl92c_fill_h2c_cmd(struct ieee80211_hw *hw, u8 element_id,
			      u32 cmd_len, u8 *cmdbuffer);

static char *ifname = "wlu1";
module_param(ifname, charp, 0444);
MODULE_PARM_DESC(ifname, "Existing rtl8192cu interface for the inspected Edimax");
static struct dentry *directory;
static DEFINE_MUTEX(command_lock);

static ssize_t command_write(struct file *file, const char __user *user,
			     size_t count, loff_t *offset)
{
	struct net_device *ndev;
	struct device *parent;
	struct usb_interface *intf;
	struct usb_device *udev;
	struct ieee80211_hw *hw;
	u8 payload[5];
	int rc = -ENODEV;

	if (!capable(CAP_NET_ADMIN))
		return -EPERM;
	if (count != sizeof(payload))
		return -EMSGSIZE;
	if (copy_from_user(payload, user, sizeof(payload)))
		return -EFAULT;
	if (mutex_lock_interruptible(&command_lock))
		return -ERESTARTSYS;
	/* Serialize device lifetime and link changes; rtlwifi owns its H2C lock. */
	rtnl_lock();
	ndev = dev_get_by_name(&init_net, ifname);
	if (!ndev)
		goto unlock;
	if (!netif_running(ndev) || !ndev->ieee80211_ptr) {
		rc = -ENETDOWN;
		goto put;
	}
	parent = wiphy_dev(ndev->ieee80211_ptr->wiphy);
	/* Exact parent driver and USB device type before applying USB casts. */
	if (!parent || !parent->type || !parent->type->name ||
	    strcmp(parent->type->name, "usb_interface") ||
	    strcmp(dev_driver_string(parent), "rtl8192cu"))
		goto put;
	intf = to_usb_interface(parent);
	udev = interface_to_usbdev(intf);
	if (le16_to_cpu(udev->descriptor.idVendor) != 0x7392 ||
	    le16_to_cpu(udev->descriptor.idProduct) != 0x7811 ||
	    le16_to_cpu(udev->descriptor.bcdDevice) != 0x0200)
		goto put;
	hw = wiphy_to_ieee80211_hw(ndev->ieee80211_ptr->wiphy);
	/* Always one five-byte custom request; native code sets extension bit. */
	rtl92c_fill_h2c_cmd(hw, 0x7e, sizeof(payload), payload);
	/* The native API returns void. This means submitted, not acknowledged. */
	rc = sizeof(payload);
put:
	dev_put(ndev);
unlock:
	rtnl_unlock();
	mutex_unlock(&command_lock);
	return rc;
}

static const struct file_operations command_ops = {
	.owner = THIS_MODULE,
	.write = command_write,
};

static int __init extension_init(void)
{
	struct dentry *file;
	if (!ifname || !*ifname || strlen(ifname) >= IFNAMSIZ)
		return -EINVAL;
	directory = debugfs_create_dir("edimax_native_extension", NULL);
	if (IS_ERR(directory))
		return PTR_ERR(directory);
	file = debugfs_create_file("h2c", 0200, directory, NULL, &command_ops);
	if (IS_ERR(file)) {
		debugfs_remove_recursive(directory);
		return PTR_ERR(file);
	}
	pr_info("edimax_h2c: bounded H2C transport for %s; native driver retained\n", ifname);
	return 0;
}

static void __exit extension_exit(void)
{
	debugfs_remove_recursive(directory);
}
module_init(extension_init);
module_exit(extension_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Bounded Edimax experiment using the native rtl92c H2C sender");
MODULE_AUTHOR("Local Edimax firmware research");
