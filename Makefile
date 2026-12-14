# flowerbox: starter firmware for the Daisy Seed3 in the Seed3 Pedal dev kit.
# TARGET is the project's name: it names build/<TARGET>.bin and is what the
# "id" remote command reports (version.cpp). Rename it when cloning.
TARGET = flowerbox
CPP_SOURCES = main.cpp effect.cpp remote_commands.cpp remote_serial.cpp version.cpp

# Uncomment if the effect uses a module from DaisySP's LGPL part (Balance,
# ATone, Tone, ReverbSc, Allpass, Comb, ...): docs/daisysp.md "LGPL modules".
# USE_DAISYSP_LGPL = 1

# libDaisy and DaisySP are git submodules pinned in lib/ (docs/sources.md).
# Build them once with `make libs` or tools/setup.sh.
LIBDAISY_DIR ?= lib/libDaisy
DAISYSP_DIR  ?= lib/DaisySP

SYSTEM_FILES_DIR = $(LIBDAISY_DIR)/core
include $(SYSTEM_FILES_DIR)/Makefile

# Build identification for the "id" command (version.cpp). Rebuilt every
# time so the revision is never stale.
GIT_REV := $(shell git describe --always --dirty 2>/dev/null || echo unknown)
$(BUILD_DIR)/version.o: CPPFLAGS += -DGIT_REV=\"$(GIT_REV)\" -DPROJECT_NAME=\"$(TARGET)\"
$(BUILD_DIR)/version.o: FORCE
.PHONY: FORCE libs
FORCE:

# Builds libDaisy and DaisySP (DaisySP's Makefile also builds DaisySP-LGPL).
libs:
	$(MAKE) -C $(LIBDAISY_DIR)
	$(MAKE) -C $(DAISYSP_DIR)
