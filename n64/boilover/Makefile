# make            -> boilover-vN.z64, N being BUILD in src/game.h
# make TEST=1     -> boilover_test.z64 (boots into the scene in rom:/test.cfg, see tools/shoot.sh)
BUILD_DIR := build$(if $(TEST),_test,)
ifndef T3D_INST
$(error set T3D_INST to a built tiny3d checkout)
endif
include $(N64_INST)/include/n64.mk
include $(T3D_INST)/t3d.mk
N64_CFLAGS += -std=gnu2x -O2 -ffast-math -ftrapping-math -Wno-error -Wno-misleading-indentation -Ibuild/gen
N64_LDFLAGS += --wrap=__rsp_crash --wrap=debug_assert_func_f      # ours fit on one photograph, see src/crash.c
ifdef TEST
N64_CFLAGS += -DTEST_SCENE
N64_MKDFS_ROOT := build/fs_test
endif
VER := $(shell sed -n 's/^\#define BUILD \([0-9]*\).*/\1/p' src/game.h)
ROM := boilover$(if $(TEST),_test,-v$(VER))
PY := python3
GEN := build/gen
FS := filesystem
SRC := $(wildcard src/*.c)

all: $(ROM).z64

$(GEN)/model.ok: tools/models.py tools/levels.py tools/shape.py tools/meshlib.py
	@mkdir -p $(GEN)/m $(GEN)/ico $(FS)
	$(PY) tools/models.py $(GEN)/m $(GEN)/ico
	$(PY) tools/levels.py $(GEN)/m $(GEN)/level_gen.h
	$(N64_BINDIR)/mkasset -c 2 -w 256 -o $(FS) $(GEN)/m/*.msh
	cd $(GEN)/ico && $(N64_MKSPRITE) -c 1 -o ../../../$(FS) *.png
	@touch $@
$(GEN)/tex.ok: tools/texgen.py
	@mkdir -p $(GEN)/tex $(FS)
	$(PY) tools/texgen.py $(GEN)/tex
	cp $(GEN)/tex/font_gen.h $(GEN)/
	cd $(GEN)/tex && $(N64_MKSPRITE) -c 1 -o ../../../$(FS) *.png
	@touch $@
$(GEN)/audio.ok: tools/audiogen.py
	@mkdir -p $(GEN)/wav $(FS)
	$(PY) tools/audiogen.py $(GEN)/wav
	$(N64_AUDIOCONV) --wav-compress 0 -o $(FS) $(GEN)/wav     # not packed: unpacking costs time on every frame a sound plays
	@touch $@

ASSETS := $(addprefix $(GEN)/,model.ok tex.ok audio.ok)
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
$(ROM).z64: N64_ROM_TITLE="Boilover 64 v$(VER)"
$(ROM).z64: N64_ROM_SAVETYPE=eeprom4k
$(ROM).z64: $(BUILD_DIR)/$(ROM).dfs

clean:
	rm -rf build build_test $(FS) boilover_test.z64
-include $(wildcard $(BUILD_DIR)/src/*.d)
.PHONY: all clean
