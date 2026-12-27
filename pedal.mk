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

# Where the program runs, chosen in the pedal's Makefile (before the include)
# or per build, `make APP_TYPE=BOOT_NONE` (docs/flashing.md):
#   BOOT_SRAM  stored in QSPI flash, run from SRAM by the Daisy Bootloader
#              (the default: keeps the bootloader, reflashes over J7 without
#              buttons)
#   BOOT_NONE  internal flash, flashed over the ROM's DFU; replaces the
#              bootloader
#   BOOT_QSPI  stored in and run from QSPI flash, under the Daisy Bootloader
# Each has its own output directory, because objects built for one can't be
# linked into another. libDaisy's Makefile sets BUILD_DIR unconditionally,
# hence the override.
APP_TYPE ?= BOOT_SRAM
APP_NAME_BOOT_NONE = flash
APP_NAME_BOOT_SRAM = sram
APP_NAME_BOOT_QSPI = qspi
APP_NAME := $(APP_NAME_$(APP_TYPE))
ifneq ($(APP_TYPE),BOOT_NONE)
override BUILD_DIR := build/$(APP_NAME)
endif

SYSTEM_FILES_DIR = $(LIBDAISY_DIR)/core

# The bootloader `make program-boot` installs. "extdfu" takes DFU on
# D29/D30, which is the kit's J7; libDaisy's default takes it on the Seed3's
# own USB-C (Daisy docs: bootloader).
BOOT_BIN ?= $(SYSTEM_FILES_DIR)/dsy_bootloader_v6_4-extdfu-2000ms.bin

include $(SYSTEM_FILES_DIR)/Makefile

# libDaisy's rule for BUILD_DIR is a plain mkdir, which needs the parent.
ifneq ($(APP_TYPE),BOOT_NONE)
$(BUILD_DIR): | build
build:
	mkdir -p $@
endif

# Build identification for the "id" command (core/version.cpp): the version
# of the repository make runs in, and of flowerbox. Versions are git tags,
# vX.Y.Z (docs/releasing.md): v1.0.0 for a release, v1.0.0-3-gabc1234 three
# commits later, the bare commit before the first. --tags also takes
# lightweight tags, which is what GitHub's checkout can leave of ours.
# Rebuilt every time so it is never stale.
DESCRIBE       = describe --tags --match 'v[0-9]*' --always --dirty
GIT_REV       := $(shell git $(DESCRIBE) 2>/dev/null || echo unknown)
FLOWERBOX_REV := $(shell git -C $(FLOWERBOX_DIR) $(DESCRIBE) 2>/dev/null || echo unknown)
$(BUILD_DIR)/version.o: CPPFLAGS += -DGIT_REV=\"$(GIT_REV)\" -DFLOWERBOX_REV=\"$(FLOWERBOX_REV)\" -DPROJECT_NAME=\"$(TARGET)\" -DAPP_NAME=\"$(APP_NAME)\"
$(BUILD_DIR)/version.o: FORCE
.PHONY: FORCE libs
FORCE:

# Builds libDaisy and DaisySP (DaisySP's Makefile also builds DaisySP-LGPL).
libs:
	$(MAKE) -C $(LIBDAISY_DIR)
	$(MAKE) -C $(DAISYSP_DIR)

# Flashing and testing on the bench, without buttons (docs/flashing.md,
# docs/testing.md):
#   make flash      build, flash over J7, check that the new build answers
#   make test       the same, then the bench tests
#   make test-only  the bench tests, on the firmware already on the board
# Options for the tests: RECORD=1 saves the results in bench/, ANY=1 lets
# test-only accept firmware that isn't this checkout's, PYTEST_ARGS="-k ..."
# goes to pytest.
PYTHON      ?= .venv/bin/python
BENCH_TOOLS  = $(FLOWERBOX_DIR)/tools/bench

.PHONY: flash test test-only
ifeq ($(APP_TYPE),BOOT_NONE)
flash test:
	@echo "make $@: an internal-flash build can't be flashed without buttons." >&2
	@echo "Flash it by hand (docs/flashing.md), then: make test-only APP_TYPE=BOOT_NONE" >&2
	@exit 1
else
flash: all
	@$(PYTHON) $(BENCH_TOOLS)/flash.py --target $(TARGET) \
		--bin $(BUILD_DIR)/$(TARGET).bin -- \
		$(MAKE) --no-print-directory program-dfu APP_TYPE=$(APP_TYPE)
endif

RUN_TESTS = PYTHONPATH=$(BENCH_TOOLS) $(PYTHON) -m pytest -p pedal_test \
	-p no:cacheprovider --import-mode=importlib --rootdir=. -q --tb=short \
	--target $(TARGET) $(if $(RECORD),--record) $(PYTEST_ARGS) \
	$(BENCH_TOOLS)/shared_tests $(wildcard tests)

.PHONY: check-pytest
check-pytest:
	@$(PYTHON) -c "import pytest" 2>/dev/null || { \
		echo "pytest is missing: run $(FLOWERBOX_DIR)/tools/setup.sh" >&2; exit 1; }

ifneq ($(APP_TYPE),BOOT_NONE)
test: check-pytest flash
	@$(RUN_TESTS) --flashed
endif
test-only: check-pytest
	@$(RUN_TESTS) $(if $(ANY),--any-firmware)

# Releases (docs/releasing.md):
#   make dist                         the files of a release, in build/dist/
#   make release VERSION=1.0.0        tag this commit and push the tag;
#                                     GitHub Actions then drafts the release
#   make release-check VERSION=1.0.0  flash the draft's own .bin and run the
#                                     bench tests on it
RELEASE_SH = $(FLOWERBOX_DIR)/tools/release.sh

.PHONY: dist release release-check
dist: all
	@$(RELEASE_SH) dist $(BUILD_DIR)/$(TARGET).bin $(TARGET) $(GIT_REV) $(if $(filter 1,$(USE_DAISYSP_LGPL)),lgpl)

release:
	@$(RELEASE_SH) tag "$(VERSION)"

release-check: check-pytest
	@$(RELEASE_SH) check "$(VERSION)" $(TARGET) $(PYTHON)
	@$(RUN_TESTS) --flashed
