# The 9603N models are generated from module.json. The Wuerth footprint variant copies the standoff pads
# from a fetched KiCad footprint, and the models include the fetched KiCad U.FL STEP; each footprint's
# model adds its own standoffs. base.step is written once by "tools/model.py register" and committed.
M9603N               := modules/9603N
WUERTH_9603N         := $(THIRD_PARTY)/kicad/Mounting_Wuerth_WA-SMSI-M2_H6mm_9774060243.kicad_mod
UFL_9603N            := $(THIRD_PARTY)/kicad/U.FL_Hirose_U.FL-R-SMT-1_Vertical.step
FP_9603N_WA          := $(call fp,9603N_WA-SMSI-M2)
NONFREE_STEP_9603N   := $(call step,9603N_Nonfree)
NONFREE_STEP_9603N_WA := $(call step,9603N_WA-SMSI-M2_Nonfree)
LABELS_9603N         := $(OUT)/build/9603N/label-top.svg $(OUT)/build/9603N/label-bottom.svg

# The same models with labels made only from openly licensed fonts, without the approval marks
FREE_LABELS_9603N  := $(OUT)/build/9603N/label-top-free.svg $(OUT)/build/9603N/label-bottom-free.svg
FREE_STEP_9603N    := $(call step,9603N)
FREE_STEP_9603N_WA := $(call step,9603N_WA-SMSI-M2)

FOOTPRINTS  += $(FP_9603N_WA)
STEPS       += $(FREE_STEP_9603N_WA)
NONFREE_STEPS += $(NONFREE_STEP_9603N) $(NONFREE_STEP_9603N_WA)

$(eval $(call fetch-rule,kicad/Mounting_Wuerth_WA-SMSI-M2_H6mm_9774060243.kicad_mod,kicad-wuerth-wa-smsi-m2-h6-footprint))
$(eval $(call fetch-rule,kicad/U.FL_Hirose_U.FL-R-SMT-1_Vertical.step,kicad-ufl-step))
$(call label-rules,9603N,top bottom)

$(call fp,9603N): $(M9603N)/pads.json

$(FP_9603N_WA): tools/kicad.py library.json $(M9603N)/module.json $(M9603N)/pads.json $(WUERTH_9603N)
	$(PYTHON) tools/kicad.py footprint --module $(M9603N) --variant WA-SMSI-M2 --out $@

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
