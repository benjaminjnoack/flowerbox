# flowerbox's own build: the pedal template (template/effect.cpp, a clean
# passthrough) on core/, as the "flowerbox" firmware. This is what flowerbox
# flashes and measures to check core/ on hardware. A pedal's Makefile is
# template/Makefile.
TARGET        = flowerbox
FLOWERBOX_DIR = .
PEDAL_DIR     = template

include pedal.mk
