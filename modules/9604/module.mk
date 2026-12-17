# The 9604 reuses the KiCad SARA footprint's pads and the KiCad SARA STEP, fetched from assets.lock.
M9604          := modules/9604
SARA_FP_9604   := $(THIRD_PARTY)/kicad/ublox_SARA_LGA-96.kicad_mod
SARA_STEP_9604 := $(THIRD_PARTY)/kicad/ublox_SARA_LGA-96.step
LABEL_9604     := $(OUT)/build/9604/label.svg

# The same model with a label made only from openly licensed fonts, without the logo graphic
FREE_LABEL_9604 := $(OUT)/build/9604/label-free.svg
FREE_STEP_9604  := $(OUT)/$(LIB).3dshapes/Iridium_9604_Free.step

LABELS += $(LABEL_9604) $(FREE_LABEL_9604)
EXTRA_STEPS += $(FREE_STEP_9604)

define INSTALL_NOTES_9604

Choosing a 3D model for the 9604

The 9604 footprint loads Iridium_9604.step, whose label has the Iridium logo and text in Arial and
Times New Roman. Iridium_9604_Free.step is the same model with openly licensed fonts, the name
"iridium" in place of the logo, and an empty frame in place of the barcode. To use it, open the
properties of the placed footprint and, on the 3D Models tab, change the file name to
$${RF_MODULE_IRIDIUM_3DMODEL_DIR}/$(LIB).3dshapes/Iridium_9604_Free.step

endef
INSTALL_NOTES := $(INSTALL_NOTES)$(INSTALL_NOTES_9604)

$(SARA_FP_9604): assets.lock tools/fetch.py
	$(PYTHON) tools/fetch.py --dest $(THIRD_PARTY) kicad-ublox-sara-footprint
	@touch $@

$(SARA_STEP_9604): assets.lock tools/fetch.py
	$(PYTHON) tools/fetch.py --dest $(THIRD_PARTY) kicad-ublox-sara-step
	@touch $@

$(OUT)/$(LIB).pretty/Iridium_9604.kicad_mod: $(SARA_FP_9604)

$(LABEL_9604): $(FONTS_STAMP) $(M9604)/label.py tools/labellib.py
	@mkdir -p $(dir $@)
	$(PYTHON) $(M9604)/label.py --fonts $(THIRD_PARTY)/fonts --assets $(THIRD_PARTY)/logos --out $@

$(OUT)/$(LIB).3dshapes/Iridium_9604.step: $(SARA_STEP_9604) $(LABEL_9604) tools/model.py $(M9604)/module.json
	@mkdir -p $(dir $@)
	$(PYTHON) tools/model.py step-edit --module $(M9604) --label $(LABEL_9604) --out $@

$(FREE_LABEL_9604): $(FONTS_STAMP) $(M9604)/label.py tools/labellib.py
	@mkdir -p $(dir $@)
	$(PYTHON) $(M9604)/label.py --free --fonts $(THIRD_PARTY)/fonts --out $@

$(FREE_STEP_9604): $(SARA_STEP_9604) $(FREE_LABEL_9604) tools/model.py $(M9604)/module.json
	@mkdir -p $(dir $@)
	$(PYTHON) tools/model.py step-edit --module $(M9604) --label $(FREE_LABEL_9604) --out $@
