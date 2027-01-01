# make            -> apex64-vN.z64, N being BUILD in src/game.h
# make TEST=1     -> apex64_test.z64 (boots into the scene in rom:/test.cfg, see tools/shoot.sh)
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
BUILD_NO := $(shell sed -n 's/^.define BUILD \([0-9]*\).*/\1/p' src/game.h)
# the crash screen would free our pictures, see gfx.c
# and says too little about a stuck RDP, see crash.c
N64_LDFLAGS += --wrap surface_free --wrap __rsp_crash
ROM := apex64$(if $(TEST),_test,-v$(BUILD_NO))
PY := python3
FONT := /usr/share/fonts/opentype/inter
GEN := build/gen
FS := filesystem
SRC := $(filter-out src/crash.c,$(wildcard src/*.c)) src/crash.c    # last, so that it does not move the code that runs every frame

all: $(ROM).z64

$(GEN)/cars.ok: tools/cargen.py tools/meshlib.py
	@mkdir -p $(GEN) $(FS)
	$(PY) tools/cargen.py $(GEN)/cars $(GEN)/cars_gen.h
	cp $(GEN)/cars/*.car $(FS)/
	@touch $@
$(GEN)/tracks.ok: tools/trackgen.py tools/meshlib.py tools/pvs.c
	@mkdir -p $(GEN)/trk $(FS)
	$(PY) tools/trackgen.py --maps $(GEN)/maps_gen.h
	$(PY) -c "import subprocess,sys; p=[subprocess.Popen(['$(PY)','tools/trackgen.py','$(GEN)/trk',str(i)]) for i in range(7)]; sys.exit(sum(q.wait() for q in p))"
	cc -O3 -march=native -ffast-math -w -o $(GEN)/pvs tools/pvs.c -lm -lpthread
	for q in hartfield pineridge solara neonbay louise seattle sauble; do $(GEN)/pvs $(GEN)/trk/$$q.trk || exit 1; done
	$(N64_BINDIR)/mkasset -c 2 -w 256 -o $(FS) $(GEN)/trk/*.trk
	@touch $@
$(GEN)/tex.ok: tools/texgen.py
	@mkdir -p $(GEN)/tex $(FS)
	rm -f $(FS)/*.sprite
	$(PY) tools/texgen.py $(GEN)/tex
	cd $(GEN)/tex && for f in road.i4 roadcity.i4 grass.i4 dirt.i4 wall.i4 rock.i4 water.i4 curb.ci4 crowd.ci4 bldg0.ci4 bldg1.ci4 bldg2.ci4 bldg3.ci4 bldg4.ci4 bldg5.ci4 bldg6.ci4 bldg7.ci4 bldg8.ci4 garage.ci4; do $(N64_MKSPRITE) -c 1 -m BOX -o ../../../$(FS) $$f.png || exit 1; done
	cd $(GEN)/tex && for f in *.png; do [ -f ../../../$(FS)/$${f%.png}.sprite ] || $(N64_MKSPRITE) -c 1 -o ../../../$(FS) $$f || exit 1; done
	cp $(GEN)/tex/*.pan $(FS)/
	@touch $@
$(GEN)/audio.ok: tools/audiogen.py
	@mkdir -p $(GEN)/wav $(FS)
	rm -f $(GEN)/wav/*.wav $(FS)/*.wav64
	$(PY) tools/audiogen.py $(GEN)/wav
	$(N64_AUDIOCONV) --wav-compress vadpcm,huffman=false -o $(FS) $(GEN)/wav   # Huffman would save a fifth of the ROM and cost the CPU every frame
	for f in $(GEN)/wav/eng*.wav $(GEN)/wav/skid.wav $(GEN)/wav/wind.wav $(GEN)/wav/rough.wav; do $(N64_AUDIOCONV) --wav-compress 0 -o $(FS) $$f || exit 1; done      # loops that play all race long: nothing to decode
	@touch $@
$(GEN)/font.ok: Makefile
	@mkdir -p $(GEN)/font $(FS)
	cp $(FONT)/InterDisplay-Bold.otf $(GEN)/font/small.otf; cp $(FONT)/InterDisplay-BlackItalic.otf $(GEN)/font/med.otf; cp $(GEN)/font/med.otf $(GEN)/font/big.otf; cp $(GEN)/font/med.otf $(GEN)/font/num.otf
	$(N64_MKFONT) -s 10 --outline 1 -o $(FS) $(GEN)/font/small.otf
	$(N64_MKFONT) -s 14 --outline 1 -o $(FS) $(GEN)/font/med.otf
	$(N64_MKFONT) -s 28 --outline 1.4 -o $(FS) $(GEN)/font/big.otf
	$(N64_MKFONT) -s 18 --outline 1 -o $(FS) $(GEN)/font/num.otf
	mkdir -p $(GEN)/fontw; for q in small:10:1 med:14:1 big:28:1.4 num:18:1; do set -- $$(echo $$q | tr : ' '); cp $(GEN)/font/$$1.otf $(GEN)/fontw/w$$1.otf; $(N64_MKFONT) --display 320x240,16:9 -s $$2 --outline $$3 -o $(FS) $(GEN)/fontw/w$$1.otf || exit 1; done
	@touch $@

ASSETS := $(addprefix $(GEN)/,cars.ok tracks.ok tex.ok audio.ok font.ok)
OBJS := $(SRC:src/%.c=$(BUILD_DIR)/src/%.o)
$(OBJS): $(GEN)/cars.ok $(GEN)/tracks.ok $(MAKEFILE_LIST)
$(BUILD_DIR)/$(ROM).dfs: $(ASSETS)
ifdef TEST
$(BUILD_DIR)/$(ROM).dfs: build/fs_test/test.cfg
build/fs_test/test.cfg: $(ASSETS)
	rm -rf build/fs_test && cp -r $(FS) build/fs_test
	$(PY) -c "print('TSTCFG:'+' '*120, end='\0')" > $@
endif
$(BUILD_DIR)/$(ROM).elf: $(OBJS)
$(ROM).z64: N64_ROM_TITLE="Apex 64"
$(ROM).z64: N64_ROM_SAVETYPE=eeprom4k
$(ROM).z64: N64_ROM_EXPANSIONPAK=required
$(ROM).z64: $(BUILD_DIR)/$(ROM).dfs

clean:
	rm -rf build build_test $(FS) apex64_test.z64
-include $(wildcard $(BUILD_DIR)/src/*.d)
.PHONY: all clean
