# make         -> wingnut-vN.z64, N being BUILD in src/game.h
# make TEST=1  -> wingnut_test.z64, boots into the scene tools/shoot.sh asks for
ifndef T3D_INST
$(error set T3D_INST to a built tiny3d checkout)
endif
LIBDRAGON_PREVIEW := 2
BUILD_DIR := build$(if $(TEST),_test,)
include $(N64_INST)/include/n64.mk
include $(T3D_INST)/t3d.mk
N64_CFLAGS += -std=gnu2x -O2 -ffast-math -ftrapping-math -Wno-error -Wno-misleading-indentation
VER := $(shell sed -n 's/^.define BUILD \([0-9]*\).*/\1/p' src/game.h)
ROM := wingnut$(if $(TEST),_test,-v$(VER))
FS := build/fs$(if $(TEST),_test,)
N64_MKDFS_ROOT := $(FS)
ifdef TEST
N64_CFLAGS += -DTEST_SCENE
endif
OBJS := $(sort $(patsubst src/%.c,$(BUILD_DIR)/src/%.o,$(wildcard src/*.c) src/gen.c))
all: $(ROM).z64
src/gen.c: tools/gen.py
	python3 tools/gen.py
$(OBJS): src/gen.c $(MAKEFILE_LIST)
build/music.ok: tools/music.py tools/songs.py
	mkdir -p build/wav build/fs
	python3 tools/music.py build/wav
	$(N64_AUDIOCONV) --wav-compress 1 -o build/fs build/wav/music*.wav
	touch $@
build/audio.ok: tools/audiogen.py build/music.ok
	mkdir -p build/wav build/fs
	python3 tools/audiogen.py build/wav
	$(N64_AUDIOCONV) --wav-compress 0 -o build/fs $(addprefix build/wav/,$(addsuffix .wav,engine skid wind move ok back beep go nut box got boost turbo jump land bump hit boom throw lap win lose storm horn pop glide fall warn star slip tag))
	touch $@
$(BUILD_DIR)/$(ROM).dfs: build/audio.ok
ifdef TEST
$(BUILD_DIR)/$(ROM).dfs: $(FS)/test.cfg
$(FS)/test.cfg: build/audio.ok
	rm -rf $(FS); cp -r build/fs $(FS); python3 -c "print('TSTCFG:'+' '*60, end='\0')" > $@
endif
$(BUILD_DIR)/$(ROM).elf: $(OBJS)
$(ROM).z64: N64_ROM_TITLE = "Wingnut 64"
$(ROM).z64: N64_ROM_SAVETYPE = eeprom4k
$(ROM).z64: $(BUILD_DIR)/$(ROM).dfs
clean:
	rm -rf build build_test wingnut_test.z64
-include $(wildcard $(BUILD_DIR)/src/*.d)
.PHONY: all clean
