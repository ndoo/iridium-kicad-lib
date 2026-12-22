# The 9602 has the footprint and the model of the 9602N under its own name, with its own labels.
PARENT_9602 := tools/kicad.py library.json modules/9602N/module.json \
		$(THIRD_PARTY)/kicad/PinSocket_2x10_P1.27mm_Vertical_SMD.kicad_mod \
		$(THIRD_PARTY)/kicad/MMCX_Molex_73415-1471_Vertical.kicad_mod
LABELS_9602 := $(foreach side,top bottom,$(OUT)/build/9602/label-$(side).svg)

$(call label-rules,9602,top bottom)

$(LABELS_9602): modules/9602N/label.py modules/9603N/label.py $(wildcard $(LABEL_ROOT)/9602N/label.py)

$(call fp,9602): $(PARENT_9602)

$(call step,9602): tools/model.py $(PARENT_9602) modules/9602/module.json $(LABELS_9602) $(ENGRAVING_9602N)
	@mkdir -p $(dir $@)
	$(PYTHON) tools/model.py parametric --module modules/9602 \
		$(foreach side,top bottom,--label $(side)=$(OUT)/build/9602/label-$(side).svg) --engrave top=$(ENGRAVING_9602N) --out $@
