# 3D model build for the 9704: a vendor-derived shielding can plus a generated label.
M9704            := modules/9704
LABEL_9704       := $(OUT)/build/9704/label.svg
CAN_9704         := $(OUT)/build/9704/can.step
VENDOR_STEP_9704 := $(THIRD_PARTY)/vendor/RockBLOCK_9704-SMA-2A.step

# The same model with openly licensed fonts, a generated can and no third-party marks
FREE_LABEL_9704 := $(OUT)/build/9704/label-free.svg
PLAIN_CAN_9704  := $(OUT)/build/9704/can-plain.step
FREE_STEP_9704  := $(OUT)/$(LIB).3dshapes/Iridium_9704_Free.step

LABELS += $(LABEL_9704) $(FREE_LABEL_9704)
CANS   += $(CAN_9704) $(PLAIN_CAN_9704)
EXTRA_STEPS += $(FREE_STEP_9704)

define INSTALL_NOTES_9704

Choosing a 3D model for the 9704

The 9704 footprint loads Iridium_9704.step, whose shield is taken from vendor CAD and whose label has
the Iridium logo, the CE and GMPCS-MoU marks, and text in Myriad Pro and Times New Roman.
Iridium_9704_Free.step has a plain shield of the same size and a label with openly licensed fonts, the
name "iridium" in place of the logo, and no CE or GMPCS-MoU mark. To use it, open the properties of the
placed footprint and, on the 3D Models tab, change the file name to
$${RF_MODULE_IRIDIUM_3DMODEL_DIR}/$(LIB).3dshapes/Iridium_9704_Free.step

endef
INSTALL_NOTES := $(INSTALL_NOTES)$(INSTALL_NOTES_9704)

$(OUT)/$(LIB).pretty/Iridium_9704.kicad_mod: $(M9704)/pads.json

$(LABEL_9704): $(FONTS_STAMP) $(M9704)/label.py tools/labellib.py
	@mkdir -p $(dir $@)
	$(PYTHON) $(M9704)/label.py --fonts $(THIRD_PARTY)/fonts --assets $(THIRD_PARTY)/logos --out $@

$(CAN_9704): $(FONTS_STAMP) tools/model.py $(M9704)/module.json
	@mkdir -p $(dir $@)
	$(PYTHON) tools/model.py can --module $(M9704) --vendor $(VENDOR_STEP_9704) --out $@

$(OUT)/$(LIB).3dshapes/Iridium_9704.step: $(LABEL_9704) $(CAN_9704) tools/model.py $(M9704)/module.json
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
