# The 9603 models are generated from module.json. The Wuerth footprint variant copies the standoff pads
# from the KiCad footprint fetched from assets.lock, and the models include the KiCad U.FL STEP fetched from
# assets.lock; each footprint's model adds its own standoffs. base.step is written once by
# "tools/model.py register" and committed.
M9603        := modules/9603
WUERTH_9603  := $(THIRD_PARTY)/kicad/Mounting_Wuerth_WA-SMSI-M2_H6mm_9774060243.kicad_mod
UFL_9603     := $(THIRD_PARTY)/kicad/U.FL_Hirose_U.FL-R-SMT-1_Vertical.step
FP_9603_WA   := $(OUT)/$(LIB).pretty/Iridium_9603_WA-SMSI-M2.kicad_mod
STEP_9603    := $(OUT)/$(LIB).3dshapes/Iridium_9603.step
STEP_9603_WA := $(OUT)/$(LIB).3dshapes/Iridium_9603_WA-SMSI-M2.step
LABELS_9603  := $(OUT)/build/9603/label-top.svg $(OUT)/build/9603/label-bottom.svg

# The same models with labels made only from openly licensed fonts, without the approval marks
FREE_LABELS_9603  := $(OUT)/build/9603/label-top-free.svg $(OUT)/build/9603/label-bottom-free.svg
FREE_STEP_9603    := $(OUT)/$(LIB).3dshapes/Iridium_9603_Free.step
FREE_STEP_9603_WA := $(OUT)/$(LIB).3dshapes/Iridium_9603_WA-SMSI-M2_Free.step

FOOTPRINTS  += $(FP_9603_WA)
STEPS       += $(STEP_9603_WA)
LABELS      += $(LABELS_9603) $(FREE_LABELS_9603)
EXTRA_STEPS += $(FREE_STEP_9603) $(FREE_STEP_9603_WA)

define INSTALL_NOTES_9603

Choosing a 3D model for the 9603

The 9603 footprints load Iridium_9603.step and Iridium_9603_WA-SMSI-M2.step, whose 9603N labels have the
CE and GMPCS-MoU marks, and text in Arial, Myriad Pro and Times New Roman. Iridium_9603_Free.step and
Iridium_9603_WA-SMSI-M2_Free.step are the same models with openly licensed fonts and without these
marks. To use one, open the properties of the placed footprint and, on the 3D Models tab, change the file
name to $${RF_MODULE_IRIDIUM_3DMODEL_DIR}/$(LIB).3dshapes/Iridium_9603_Free.step (or
Iridium_9603_WA-SMSI-M2_Free.step)

endef
INSTALL_NOTES := $(INSTALL_NOTES)$(INSTALL_NOTES_9603)

$(WUERTH_9603): assets.lock tools/fetch.py
	$(PYTHON) tools/fetch.py --dest $(THIRD_PARTY) kicad-wuerth-wa-smsi-m2-h6-footprint
	@touch $@

$(UFL_9603): assets.lock tools/fetch.py
	$(PYTHON) tools/fetch.py --dest $(THIRD_PARTY) kicad-ufl-step
	@touch $@

$(OUT)/$(LIB).pretty/Iridium_9603.kicad_mod: $(M9603)/pads.json

$(FP_9603_WA): tools/kicad.py $(M9603)/module.json $(M9603)/pads.json $(WUERTH_9603)
	$(PYTHON) tools/kicad.py footprint --module $(M9603) --variant WA-SMSI-M2 --out $@

$(LABELS_9603): $(OUT)/build/9603/label-%.svg: $(FONTS_STAMP) $(M9603)/label.py tools/labellib.py
	@mkdir -p $(dir $@)
	$(PYTHON) $(M9603)/label.py --side $* --fonts $(THIRD_PARTY)/fonts --assets $(THIRD_PARTY)/logos --out $@

$(FREE_LABELS_9603): $(OUT)/build/9603/label-%-free.svg: $(FONTS_STAMP) $(M9603)/label.py tools/labellib.py
	@mkdir -p $(dir $@)
	$(PYTHON) $(M9603)/label.py --side $* --free --fonts $(THIRD_PARTY)/fonts --out $@

STEPS_9603 := $(STEP_9603) $(STEP_9603_WA) $(FREE_STEP_9603) $(FREE_STEP_9603_WA)
$(STEP_9603) $(STEP_9603_WA): $(LABELS_9603)
$(STEP_9603) $(STEP_9603_WA): LABEL_SUFFIX_9603 :=
$(FREE_STEP_9603) $(FREE_STEP_9603_WA): $(FREE_LABELS_9603)
$(FREE_STEP_9603) $(FREE_STEP_9603_WA): LABEL_SUFFIX_9603 := -free
# The variant's footprint loads a model named after itself; it adds the Wuerth standoffs
$(STEP_9603_WA) $(FREE_STEP_9603_WA): VARIANT_9603 := --variant WA-SMSI-M2

$(STEPS_9603): tools/model.py $(M9603)/module.json $(M9603)/base.step $(M9603)/pads.json $(UFL_9603)
	@mkdir -p $(dir $@)
	$(PYTHON) tools/model.py parametric --module $(M9603) $(VARIANT_9603) \
		$(foreach side,top bottom,--label $(side)=$(OUT)/build/9603/label-$(side)$(LABEL_SUFFIX_9603).svg) --out $@
