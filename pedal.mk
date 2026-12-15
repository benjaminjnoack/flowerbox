# Build rules for a pedal on flowerbox. A pedal's Makefile sets TARGET (and
# USE_DAISYSP_LGPL, extra CPP_SOURCES) and then includes this file:
#
#   TARGET = Pedal-Reverb
#   include flowerbox/pedal.mk
#
# It compiles flowerbox's core/ (hardware, audio callback, remote control)
# with the pedal's effect.cpp, against the libDaisy and DaisySP pinned in
# flowerbox/lib/. Object files are named after the source file alone, so a
# pedal's own sources must not reuse core's names (main, remote_commands,
# remote_serial, version).

# Where flowerbox is, and where the pedal's effect.cpp is, relative to the
# directory make runs in. flowerbox's own Makefile sets both.
FLOWERBOX_DIR ?= flowerbox
PEDAL_DIR     ?= .

FLOWERBOX_CORE = $(FLOWERBOX_DIR)/core
CPP_SOURCES += \
	$(FLOWERBOX_CORE)/main.cpp \
	$(FLOWERBOX_CORE)/remote_commands.cpp \
	$(FLOWERBOX_CORE)/remote_serial.cpp \
	$(FLOWERBOX_CORE)/version.cpp \
	$(PEDAL_DIR)/effect.cpp
C_INCLUDES += -I$(FLOWERBOX_CORE) -I$(PEDAL_DIR)

# libDaisy and DaisySP are git submodules of flowerbox, pinned in lib/
# (docs/sources.md). Build them once with `make libs` or tools/setup.sh.
LIBDAISY_DIR ?= $(FLOWERBOX_DIR)/lib/libDaisy
DAISYSP_DIR  ?= $(FLOWERBOX_DIR)/lib/DaisySP

SYSTEM_FILES_DIR = $(LIBDAISY_DIR)/core
include $(SYSTEM_FILES_DIR)/Makefile

# Build identification for the "id" command (core/version.cpp): the
# revision of the repository make runs in (the pedal's, which pins
# flowerbox's). Rebuilt every time so it is never stale.
GIT_REV := $(shell git describe --always --dirty 2>/dev/null || echo unknown)
$(BUILD_DIR)/version.o: CPPFLAGS += -DGIT_REV=\"$(GIT_REV)\" -DPROJECT_NAME=\"$(TARGET)\"
$(BUILD_DIR)/version.o: FORCE
.PHONY: FORCE libs
FORCE:

# Builds libDaisy and DaisySP (DaisySP's Makefile also builds DaisySP-LGPL).
libs:
	$(MAKE) -C $(LIBDAISY_DIR)
	$(MAKE) -C $(DAISYSP_DIR)
