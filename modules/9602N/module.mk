# The 9602N model is generated from module.json. The footprint copies the socket and the MMCX plug pads from
# fetched KiCad footprints.
M9602N       := modules/9602N
SOCKET_9602N := $(THIRD_PARTY)/kicad/PinSocket_2x10_P1.27mm_Vertical_SMD.kicad_mod
MMCX_9602N   := $(THIRD_PARTY)/kicad/MMCX_Molex_73415-1471_Vertical.kicad_mod

$(eval $(call fetch-rule,kicad/PinSocket_2x10_P1.27mm_Vertical_SMD.kicad_mod,kicad-pinsocket-2x10-p1.27-footprint))
$(eval $(call fetch-rule,kicad/MMCX_Molex_73415-1471_Vertical.kicad_mod,kicad-mmcx-tht-footprint))
$(call label-rules,9602N,top bottom)

ENGRAVING_SRC_9602N ?= $(M9602N)/engraving.py
ENGRAVING_9602N     := $(OUT)/build/9602N/engraving-top.svg

$(ENGRAVING_9602N): $(FETCH_STAMP) $(ENGRAVING_SRC_9602N) tools/labellib.py $(LABEL_DEPS)
	@mkdir -p $(dir $@)
	$(PYTHON) $(ENGRAVING_SRC_9602N) --fonts $(THIRD_PARTY)/fonts $(LABEL_ARGS) --out $@

$(foreach side,top bottom,$(OUT)/build/9602N/label-$(side).svg): modules/9603N/label.py

$(call fp,9602N): $(SOCKET_9602N) $(MMCX_9602N)

$(call step,9602N): tools/model.py $(M9602N)/module.json $(SOCKET_9602N) \
		$(OUT)/build/9602N/label-top.svg $(OUT)/build/9602N/label-bottom.svg $(ENGRAVING_9602N)
	@mkdir -p $(dir $@)
	$(PYTHON) tools/model.py parametric --module $(M9602N) \
		$(foreach side,top bottom,--label $(side)=$(OUT)/build/9602N/label-$(side).svg) --engrave top=$(ENGRAVING_9602N) --out $@
