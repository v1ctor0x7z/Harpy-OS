#include <linux/init.h>
#include <linux/module.h>

static int __init harpy_sig_probe_init(void)
{
    pr_info("HARPY signed-module probe loaded\\n");
    return 0;
}

static void __exit harpy_sig_probe_exit(void)
{
    pr_info("HARPY signed-module probe unloaded\\n");
}

module_init(harpy_sig_probe_init);
module_exit(harpy_sig_probe_exit);

MODULE_LICENSE("GPL");
MODULE_AUTHOR("HARPY OS");
MODULE_DESCRIPTION("HARPY kernel module signature enforcement smoke probe");
