# The 9603 has the footprints of the 9603N under its own name, and no 3D models yet.
PARENT_9603 := tools/kicad.py modules/9603N/module.json modules/9603N/pads.json
FP_9603_WA  := $(OUT)/$(LIB).pretty/Iridium_9603_WA-SMSI-M2.kicad_mod

FOOTPRINTS += $(FP_9603_WA)
STEPS      := $(filter-out $(OUT)/$(LIB).3dshapes/Iridium_9603.step,$(STEPS))
RENDERS    := $(filter-out $(RENDER_DIR)/9603/%,$(RENDERS))

$(OUT)/$(LIB).pretty/Iridium_9603.kicad_mod: $(PARENT_9603)

$(FP_9603_WA): $(PARENT_9603) modules/9603/module.json \
		$(THIRD_PARTY)/kicad/Mounting_Wuerth_WA-SMSI-M2_H6mm_9774060243.kicad_mod
	$(PYTHON) tools/kicad.py footprint --module modules/9603 --variant WA-SMSI-M2 --out $@
