# @NAME@: a pedal on flowerbox (the flowerbox/ submodule).
# TARGET names build/sram/<TARGET>.bin and is what the "id" remote command
# reports.
TARGET = @NAME@

# Uncomment if the effect uses a module from DaisySP's LGPL part (Balance,
# ATone, Tone, ReverbSc, Allpass, Comb, ...): flowerbox/docs/daisysp.md
# "LGPL modules".
# USE_DAISYSP_LGPL = 1

# More source files of the pedal's own, besides effect.cpp. Their names must
# differ from flowerbox core's (main, remote_commands, remote_serial,
# version).
# CPP_SOURCES += dsp.cpp

# Where the program runs: BOOT_SRAM (default), BOOT_QSPI, or BOOT_NONE for
# internal flash, which replaces the Daisy Bootloader
# (flowerbox/docs/flashing.md).
# APP_TYPE = BOOT_NONE

include flowerbox/pedal.mk
