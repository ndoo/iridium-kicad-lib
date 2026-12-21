# The 9603 has the footprints of the 9603N under its own name, and no 3D models yet.
PARENT_9603 := tools/kicad.py library.json modules/9603N/module.json \
		$(THIRD_PARTY)/kicad/Samtec_SS4-10-3.50-x-D-K-xR_2x10_P0.4mm_Socket.kicad_mod
FP_9603_WA  := $(call fp,9603_WA-SMSI-M2)

FOOTPRINTS += $(FP_9603_WA)
STEPS      := $(filter-out $(call step,9603),$(STEPS))
RENDERS    := $(filter-out $(RENDER_DIR)/9603/%,$(RENDERS))

$(call fp,9603): $(PARENT_9603)

$(FP_9603_WA): $(PARENT_9603) modules/9603/module.json \
		$(THIRD_PARTY)/kicad/Mounting_Wuerth_WA-SMSI-M2_H6mm_9774060243.kicad_mod
	$(PYTHON) tools/kicad.py footprint --module modules/9603 --variant WA-SMSI-M2 --out $@
