# 3D model build for the 9704: a vendor-derived shielding can plus a generated label.
M9704            := modules/9704
LABEL_9704       := $(OUT)/build/9704/label.svg
CAN_9704         := $(OUT)/build/9704/can.step
VENDOR_STEP_9704 := $(THIRD_PARTY)/vendor/RockBLOCK_9704-SMA-2A.step
NONFREE_STEP_9704 := $(OUT)/$(LIB).3dshapes/Iridium_9704_Nonfree.step

# The same model with openly licensed fonts, a generated can and no third-party marks
FREE_LABEL_9704 := $(OUT)/build/9704/label-free.svg
PLAIN_CAN_9704  := $(OUT)/build/9704/can-plain.step
FREE_STEP_9704  := $(OUT)/$(LIB).3dshapes/Iridium_9704.step

LABELS += $(LABEL_9704) $(FREE_LABEL_9704)
CANS   += $(CAN_9704) $(PLAIN_CAN_9704)
NONFREE_STEPS += $(NONFREE_STEP_9704)

$(OUT)/$(LIB).pretty/Iridium_9704.kicad_mod: $(M9704)/pads.json

$(LABEL_9704): $(FONTS_STAMP) $(M9704)/label.py tools/labellib.py
	@mkdir -p $(dir $@)
	$(PYTHON) $(M9704)/label.py --fonts $(THIRD_PARTY)/fonts --assets $(THIRD_PARTY)/logos --out $@

$(CAN_9704): $(FONTS_STAMP) tools/model.py $(M9704)/module.json
	@mkdir -p $(dir $@)
	$(PYTHON) tools/model.py can --module $(M9704) --vendor $(VENDOR_STEP_9704) --out $@

$(NONFREE_STEP_9704): $(LABEL_9704) $(CAN_9704) tools/model.py $(M9704)/module.json
	@mkdir -p $(dir $@)
	$(PYTHON) tools/model.py assemble --module $(M9704) --label $(LABEL_9704) --can $(CAN_9704) --out $@

$(FREE_LABEL_9704): $(FONTS_STAMP) $(M9704)/label.py tools/labellib.py
	@mkdir -p $(dir $@)
	$(PYTHON) $(M9704)/label.py --free --fonts $(THIRD_PARTY)/fonts --out $@

$(PLAIN_CAN_9704): tools/model.py $(M9704)/module.json
	@mkdir -p $(dir $@)
	$(PYTHON) tools/model.py plain-can --module $(M9704) --out $@

# KiCad draws the plain block lighter than the vendor can; this grey matches its look
$(FREE_STEP_9704): $(FREE_LABEL_9704) $(PLAIN_CAN_9704) tools/model.py $(M9704)/module.json
	@mkdir -p $(dir $@)
	$(PYTHON) tools/model.py assemble --module $(M9704) --label $(FREE_LABEL_9704) --can $(PLAIN_CAN_9704) --can-gray 0.6 --out $@
