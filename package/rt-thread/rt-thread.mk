################################################################################
#
# RT-Thread Smart (K3 AMP companion OS)
#
################################################################################

RT_THREAD_LICENSE = Apache-2.0
RT_THREAD_LICENSE_FILES = LICENSE

RT_THREAD_VERSION = custom
RT_THREAD_SITE = $(BR2_EXTERNAL_Bianbu_PATH)/../bsp-src/rt-thread
RT_THREAD_SITE_METHOD = local
RT_THREAD_DEPENDENCIES = host-scons host-dtc host-uboot-tools

RT_THREAD_TC_ARCHIVE = riscv64-unknown-linux-musl-rv64imafdcv-lp64d-20230222.tar.bz2
RT_THREAD_TC_URL = http://nexus.bianbu.xyz/repository/toolchain/rt-smart/$(RT_THREAD_TC_ARCHIVE)
RT_THREAD_TC_SHA256 = fccafc7817c6817ca8422af9503c49d7c0d164a8384616422afe1b901fb565bf
RT_THREAD_TC_DLDIR = $(DL_DIR)/rt-thread

RT_THREAD_BSP = $(@D)/bsp/spacemit
RT_THREAD_BUILD_TOOLS = $(@D)/../tools/toolchain
RT_THREAD_MKIMAGE = $(HOST_DIR)/bin/mkimage

RT_THREAD_INSTALL_IMAGES = YES
RT_THREAD_INSTALL_TARGET = NO

define RT_THREAD_CONFIGURE_CMDS
	mkdir -p $(RT_THREAD_TC_DLDIR) $(RT_THREAD_BUILD_TOOLS)
	if [ ! -f $(RT_THREAD_TC_DLDIR)/$(RT_THREAD_TC_ARCHIVE) ]; then \
		echo "Downloading $(RT_THREAD_TC_ARCHIVE)"; \
		rm -f $(RT_THREAD_TC_DLDIR)/$(RT_THREAD_TC_ARCHIVE).tmp; \
		wget -O $(RT_THREAD_TC_DLDIR)/$(RT_THREAD_TC_ARCHIVE).tmp \
			$(RT_THREAD_TC_URL) || \
			{ rm -f $(RT_THREAD_TC_DLDIR)/$(RT_THREAD_TC_ARCHIVE).tmp; exit 1; }; \
		mv -f $(RT_THREAD_TC_DLDIR)/$(RT_THREAD_TC_ARCHIVE).tmp \
			$(RT_THREAD_TC_DLDIR)/$(RT_THREAD_TC_ARCHIVE); \
	fi
	echo "$(RT_THREAD_TC_SHA256)  $(RT_THREAD_TC_DLDIR)/$(RT_THREAD_TC_ARCHIVE)" \
		| sha256sum -c -
	ln -f $(RT_THREAD_TC_DLDIR)/$(RT_THREAD_TC_ARCHIVE) \
		$(RT_THREAD_BUILD_TOOLS)/$(RT_THREAD_TC_ARCHIVE) 2>/dev/null || \
	cp -f $(RT_THREAD_TC_DLDIR)/$(RT_THREAD_TC_ARCHIVE) \
		$(RT_THREAD_BUILD_TOOLS)/$(RT_THREAD_TC_ARCHIVE)
	printf '%s\n' \
		'export TARGET_ARCH=risc-v' \
		'export TARGET_CHIP=k3' \
		'export TARGET_BOARD=spacemit' \
		'export BSP_DIR=$(@D)/bsp/spacemit' \
		'export OUTPUT_DIR=$${BSP_DIR}' \
		> $(@D)/.build.config
	command -v lzop >/dev/null || \
		{ echo "ERROR: lzop not found on build host"; exit 1; }
endef

define RT_THREAD_BUILD_CMDS
	cd $(@D) && PATH=$(BR_PATH) env -u PYTHONPATH bash ./build.sh
	cd $(RT_THREAD_BSP) && lzop -9 -c rtthread.bin > rtthread.bin.lzo
	mkdir -p $(@D)/amp
	$(INSTALL) -m 0644 $(RT_THREAD_BSP)/rtthread.bin.lzo $(@D)/amp/rtthread.bin.lzo
	cd $(@D) && $(RT_THREAD_MKIMAGE) -f rtthread.its rtthread.itb
endef

define RT_THREAD_INSTALL_IMAGES_CMDS
	$(INSTALL) -D -m 0644 $(RT_THREAD_BSP)/rtthread.bin $(BINARIES_DIR)/rtthread.bin
	$(INSTALL) -D -m 0644 $(RT_THREAD_BSP)/rtthread.bin.lzo $(BINARIES_DIR)/rtthread.bin.lzo
	$(INSTALL) -D -m 0644 $(@D)/rtthread.itb $(BINARIES_DIR)/rtthread.itb
	$(INSTALL) -D -m 0644 $(RT_THREAD_BSP)/rtthread.map $(BINARIES_DIR)/rtthread.map
endef

$(eval $(generic-package))
