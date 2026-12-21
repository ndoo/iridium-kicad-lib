# The 9603 has the footprints and the models of the 9603N under its own name, with its own labels.
PARENT_9603 := tools/kicad.py library.json modules/9603N/module.json \
		$(THIRD_PARTY)/kicad/Samtec_SS4-10-3.50-x-D-K-xR_2x10_P0.4mm_Socket.kicad_mod
FP_9603_WA  := $(call fp,9603_WA-SMSI-M2)
STEPS_9603  := $(call step,9603) $(call step,9603_WA-SMSI-M2)
LABELS_9603 := $(foreach side,top bottom,$(OUT)/build/9603/label-$(side).svg)

FOOTPRINTS += $(FP_9603_WA)
STEPS      += $(call step,9603_WA-SMSI-M2)

$(call label-rules,9603,top bottom)

$(LABELS_9603): modules/9603N/label.py $(wildcard $(LABEL_ROOT)/9603N/label.py)

$(call fp,9603): $(PARENT_9603)

$(FP_9603_WA): $(PARENT_9603) modules/9603/module.json \
		$(THIRD_PARTY)/kicad/Mounting_Wuerth_WA-SMSI-M2_H6mm_9774060243.kicad_mod
	$(PYTHON) tools/kicad.py footprint --module modules/9603 --variant WA-SMSI-M2 --out $@

$(call step,9603_WA-SMSI-M2): VARIANT_9603 := --variant WA-SMSI-M2

$(STEPS_9603): tools/model.py $(PARENT_9603) modules/9603/module.json modules/9603N/base.step \
		$(THIRD_PARTY)/kicad/U.FL_Hirose_U.FL-R-SMT-1_Vertical.step $(LABELS_9603)
	@mkdir -p $(dir $@)
	$(PYTHON) tools/model.py parametric --module modules/9603 $(VARIANT_9603) \
		$(foreach side,top bottom,--label $(side)=$(OUT)/build/9603/label-$(side).svg) --out $@
