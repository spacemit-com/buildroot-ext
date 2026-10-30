################################################################################
#
# tinymembench
#
################################################################################

TINYMEMBENCH_K3_VERSION = 0.4
TINYMEMBENCH_K3_SITE = $(call github,ssvb,tinymembench,v$(TINYMEMBENCH_K3_VERSION))
TINYMEMBENCH_K3_SOURCE = tinymembench-$(TINYMEMBENCH_K3_VERSION).tar.gz
TINYMEMBENCH_K3_DL_SUBDIR = tinymembench
TINYMEMBENCH_K3_LICENSE = MIT
TINYMEMBENCH_K3_LICENSE_FILES = LICENSE

define TINYMEMBENCH_K3_BUILD_CMDS
	$(TARGET_CONFIGURE_OPTS) $(MAKE) -C $(@D)
endef

define TINYMEMBENCH_K3_INSTALL_TARGET_CMDS
	$(INSTALL) -m 0755 -D $(@D)/tinymembench \
		$(TARGET_DIR)/usr/bin/tinymembench
endef

$(eval $(generic-package))
