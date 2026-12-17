# The 9603N models are generated from module.json. The Wuerth footprint variant copies the standoff pads
# from the KiCad footprint fetched from assets.lock, and the models include the KiCad U.FL STEP fetched from
# assets.lock; each footprint's model adds its own standoffs. base.step is written once by
# "tools/model.py register" and committed.
M9603N               := modules/9603N
WUERTH_9603N         := $(THIRD_PARTY)/kicad/Mounting_Wuerth_WA-SMSI-M2_H6mm_9774060243.kicad_mod
UFL_9603N            := $(THIRD_PARTY)/kicad/U.FL_Hirose_U.FL-R-SMT-1_Vertical.step
FP_9603N_WA          := $(OUT)/$(LIB).pretty/Iridium_9603N_WA-SMSI-M2.kicad_mod
NONFREE_STEP_9603N   := $(OUT)/$(LIB).3dshapes/Iridium_9603N_Nonfree.step
NONFREE_STEP_9603N_WA := $(OUT)/$(LIB).3dshapes/Iridium_9603N_WA-SMSI-M2_Nonfree.step
LABELS_9603N         := $(OUT)/build/9603N/label-top.svg $(OUT)/build/9603N/label-bottom.svg

# The same models with labels made only from openly licensed fonts, without the approval marks
FREE_LABELS_9603N  := $(OUT)/build/9603N/label-top-free.svg $(OUT)/build/9603N/label-bottom-free.svg
FREE_STEP_9603N    := $(OUT)/$(LIB).3dshapes/Iridium_9603N.step
FREE_STEP_9603N_WA := $(OUT)/$(LIB).3dshapes/Iridium_9603N_WA-SMSI-M2.step

FOOTPRINTS  += $(FP_9603N_WA)
STEPS       += $(FREE_STEP_9603N_WA)
LABELS      += $(LABELS_9603N) $(FREE_LABELS_9603N)
NONFREE_STEPS += $(NONFREE_STEP_9603N) $(NONFREE_STEP_9603N_WA)

$(WUERTH_9603N): assets.lock tools/fetch.py
	$(PYTHON) tools/fetch.py --dest $(THIRD_PARTY) kicad-wuerth-wa-smsi-m2-h6-footprint
	@touch $@

$(UFL_9603N): assets.lock tools/fetch.py
	$(PYTHON) tools/fetch.py --dest $(THIRD_PARTY) kicad-ufl-step
	@touch $@

$(OUT)/$(LIB).pretty/Iridium_9603N.kicad_mod: $(M9603N)/pads.json

$(FP_9603N_WA): tools/kicad.py $(M9603N)/module.json $(M9603N)/pads.json $(WUERTH_9603N)
	$(PYTHON) tools/kicad.py footprint --module $(M9603N) --variant WA-SMSI-M2 --out $@

$(LABELS_9603N): $(OUT)/build/9603N/label-%.svg: $(FONTS_STAMP) $(M9603N)/label.py tools/labellib.py
	@mkdir -p $(dir $@)
	$(PYTHON) $(M9603N)/label.py --side $* --fonts $(THIRD_PARTY)/fonts --assets $(THIRD_PARTY)/logos --out $@

$(FREE_LABELS_9603N): $(OUT)/build/9603N/label-%-free.svg: $(FONTS_STAMP) $(M9603N)/label.py tools/labellib.py
	@mkdir -p $(dir $@)
	$(PYTHON) $(M9603N)/label.py --side $* --free --fonts $(THIRD_PARTY)/fonts --out $@

STEPS_9603N := $(NONFREE_STEP_9603N) $(NONFREE_STEP_9603N_WA) $(FREE_STEP_9603N) $(FREE_STEP_9603N_WA)
$(NONFREE_STEP_9603N) $(NONFREE_STEP_9603N_WA): $(LABELS_9603N)
$(NONFREE_STEP_9603N) $(NONFREE_STEP_9603N_WA): LABEL_SUFFIX_9603N :=
$(FREE_STEP_9603N) $(FREE_STEP_9603N_WA): $(FREE_LABELS_9603N)
$(FREE_STEP_9603N) $(FREE_STEP_9603N_WA): LABEL_SUFFIX_9603N := -free
# The variant's footprint loads a model named after itself; it adds the Wuerth standoffs
$(NONFREE_STEP_9603N_WA) $(FREE_STEP_9603N_WA): VARIANT_9603N := --variant WA-SMSI-M2

$(STEPS_9603N): tools/model.py $(M9603N)/module.json $(M9603N)/base.step $(M9603N)/pads.json $(UFL_9603N)
	@mkdir -p $(dir $@)
	$(PYTHON) tools/model.py parametric --module $(M9603N) $(VARIANT_9603N) \
		$(foreach side,top bottom,--label $(side)=$(OUT)/build/9603N/label-$(side)$(LABEL_SUFFIX_9603N).svg) --out $@
