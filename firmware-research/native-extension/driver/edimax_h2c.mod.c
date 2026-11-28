#include <linux/module.h>
#include <linux/export-internal.h>
#include <linux/compiler.h>

MODULE_INFO(name, KBUILD_MODNAME);

__visible struct module __this_module
__section(".gnu.linkonce.this_module") = {
	.name = KBUILD_MODNAME,
	.init = init_module,
#ifdef CONFIG_MODULE_UNLOAD
	.exit = cleanup_module,
#endif
	.arch = MODULE_ARCH_INIT,
};



static const struct modversion_info ____versions[]
__used __section("__versions") = {
	{ 0xbdfb6dbb, "__fentry__" },
	{ 0xdc50aae2, "__ref_stack_chk_guard" },
	{ 0xc6cbbc89, "capable" },
	{ 0x13c49cc2, "_copy_from_user" },
	{ 0x89940875, "mutex_lock_interruptible" },
	{ 0xc7a4fbed, "rtnl_lock" },
	{ 0xae607043, "init_net" },
	{ 0x8e9d4ded, "dev_get_by_name" },
	{ 0xe2d5255a, "strcmp" },
	{ 0x6e720ff2, "rtnl_unlock" },
	{ 0x3213f038, "mutex_unlock" },
	{ 0x7aa64851, "dev_driver_string" },
	{ 0x38c13a75, "wiphy_to_ieee80211_hw" },
	{ 0x37916fc8, "rtl92c_fill_h2c_cmd" },
	{ 0xf0fdf6cb, "__stack_chk_fail" },
	{ 0x754d539c, "strlen" },
	{ 0x00c4f972, "debugfs_create_dir" },
	{ 0x37aab9c6, "debugfs_create_file_full" },
	{ 0x122c3a7e, "_printk" },
	{ 0xfbe267e5, "param_ops_charp" },
	{ 0x86968dad, "debugfs_remove" },
	{ 0x5b8239ca, "__x86_return_thunk" },
	{ 0x1fa88b5b, "module_layout" },
};

MODULE_INFO(depends, "mac80211,rtl8192c-common");

