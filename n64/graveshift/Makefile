# make            -> graveshift-vN.z64, N being BUILD in src/game.h
# make TEST=1     -> graveshift_test.z64 (boots into the scene in rom:/test.cfg, see tools/shoot.sh)
BUILD_DIR := build$(if $(TEST),_test,)
ifndef T3D_INST
$(error set T3D_INST to a built tiny3d checkout)
endif
include $(N64_INST)/include/n64.mk
include $(T3D_INST)/t3d.mk
N64_CFLAGS += -std=gnu2x -O2 -ffast-math -Wno-error -Wno-misleading-indentation -Ibuild/gen
ifdef TEST
N64_CFLAGS += -DTEST_SCENE
N64_MKDFS_ROOT := build/fs_test
endif
VER := $(shell sed -n 's/^\#define BUILD \([0-9]*\).*/\1/p' src/game.h)
ROM := graveshift$(if $(TEST),_test,-v$(VER))
PY := python3
GEN := build/gen
FS := filesystem
SRC := $(wildcard src/*.c)

all: $(ROM).z64

$(GEN)/arena.ok $(GEN)/hill.ok $(GEN)/line.ok: $(GEN)/%.ok: tools/mapgen.py tools/%.py tools/twice.py tools/meshlib.py tools/vis.c
	@mkdir -p $(GEN)/$* $(FS)
	$(PY) tools/mapgen.py $(GEN)/$* $(GEN)/$*_gen.h $*
	$(N64_BINDIR)/mkasset -c 2 -w 256 -o $(FS) $(GEN)/$*/*.map
	@touch $@
$(GEN)/map.ok: tools/mapgen.py tools/station.py tools/meshlib.py tools/vis.c
	@mkdir -p $(GEN)/m $(FS)
	$(PY) tools/mapgen.py $(GEN)/m $(GEN)/map_gen.h
	$(N64_BINDIR)/mkasset -c 2 -w 256 -o $(FS) $(GEN)/m/*.map $(GEN)/m/*.msh
	@touch $@
$(GEN)/gun.ok: tools/gungen.py tools/gunvis.c tools/meshlib.py
	@mkdir -p $(GEN)/g $(FS)
	$(PY) tools/gungen.py $(GEN)/g $(GEN)/gun_gen.h
	$(N64_BINDIR)/mkasset -c 2 -w 256 -o $(FS) $(GEN)/g/*.msh
	cd $(GEN)/g && $(N64_MKSPRITE) -c 1 -o ../../../$(FS) *.png
	@touch $@
$(GEN)/zombie.ok: tools/zombiegen.py tools/meshlib.py
	@mkdir -p $(GEN)/z $(FS)
	$(PY) tools/zombiegen.py $(GEN)/z/zombie.zmb $(GEN)/zombie_gen.h
	$(N64_BINDIR)/mkasset -c 2 -w 256 -o $(FS) $(GEN)/z/zombie.zmb
	@touch $@
$(GEN)/soldier.ok: tools/soldiergen.py tools/zombiegen.py tools/meshlib.py
	@mkdir -p $(GEN)/z $(FS)
	$(PY) tools/soldiergen.py $(GEN)/z $(GEN)/soldier_gen.h
	$(N64_BINDIR)/mkasset -c 2 -w 256 -o $(FS) $(GEN)/z/soldier_up.zmb $(GEN)/z/soldier_leg.zmb
	@touch $@
MIPTEX := brick plaster tile floorhall floorcafe concrete planks panel corrug gravel grass steel ceil metal hedge
$(GEN)/tex.ok: tools/texgen.py
	@mkdir -p $(GEN)/tex $(FS)
	$(PY) tools/texgen.py $(GEN)/tex
	cp $(GEN)/tex/font_gen.h $(GEN)/
	cd $(GEN)/tex && $(N64_MKSPRITE) -c 1 -o ../../../$(FS) *.png && $(N64_MKSPRITE) -c 1 -m BOX -o ../../../$(FS) $(MIPTEX:%=%.ci4.png)
	@touch $@
$(GEN)/audio.ok: tools/audiogen.py
	@mkdir -p $(GEN)/wav $(FS)
	$(PY) tools/audiogen.py $(GEN)/wav
	$(N64_AUDIOCONV) --wav-compress 0 -o $(FS) $(GEN)/wav     # not packed: unpacking costs time on every frame a sound plays
	@touch $@

ASSETS := $(addprefix $(GEN)/,map.ok arena.ok hill.ok line.ok gun.ok zombie.ok soldier.ok tex.ok audio.ok)
OBJS := $(SRC:src/%.c=$(BUILD_DIR)/src/%.o)
$(OBJS): $(ASSETS) $(MAKEFILE_LIST)
$(BUILD_DIR)/$(ROM).dfs: $(ASSETS)
ifdef TEST
$(BUILD_DIR)/$(ROM).dfs: build/fs_test/test.cfg
build/fs_test/test.cfg: $(ASSETS)
	rm -rf build/fs_test && cp -r $(FS) build/fs_test
	$(PY) -c "print('TSTCFG:'+' '*120, end='\0')" > $@
endif
$(BUILD_DIR)/$(ROM).elf: $(OBJS)
$(ROM).z64: N64_ROM_TITLE="Grave Shift v$(VER)"
$(ROM).z64: N64_ROM_SAVETYPE=eeprom4k
$(ROM).z64: $(BUILD_DIR)/$(ROM).dfs

clean:
	rm -rf build build_test $(FS) graveshift_test.z64
-include $(wildcard $(BUILD_DIR)/src/*.d)
.PHONY: all clean
