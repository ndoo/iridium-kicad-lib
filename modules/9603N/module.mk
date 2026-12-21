# The 9603N models are generated from module.json. The socket of each footprint is a fetched KiCad
# footprint, the Wuerth variant copies the standoff pads from another one, and the models include the fetched KiCad U.FL STEP; each footprint's
# model adds its own standoffs. base.step is written once by "tools/model.py register" and committed.
M9603N       := modules/9603N
WUERTH_9603N := $(THIRD_PARTY)/kicad/Mounting_Wuerth_WA-SMSI-M2_H6mm_9774060243.kicad_mod
UFL_9603N    := $(THIRD_PARTY)/kicad/U.FL_Hirose_U.FL-R-SMT-1_Vertical.step
SOCKET_9603N := $(THIRD_PARTY)/kicad/Samtec_SS4-10-3.50-x-D-K-xR_2x10_P0.4mm_Socket.kicad_mod
FP_9603N_WA  := $(call fp,9603N_WA-SMSI-M2)
STEPS_9603N  := $(call step,9603N) $(call step,9603N_WA-SMSI-M2)

FOOTPRINTS += $(FP_9603N_WA)
STEPS      += $(call step,9603N_WA-SMSI-M2)

$(eval $(call fetch-rule,kicad/Mounting_Wuerth_WA-SMSI-M2_H6mm_9774060243.kicad_mod,kicad-wuerth-wa-smsi-m2-h6-footprint))
$(eval $(call fetch-rule,kicad/Samtec_SS4-10-3.50-x-D-K-xR_2x10_P0.4mm_Socket.kicad_mod,kicad-samtec-ss4-10-socket-footprint))
$(eval $(call fetch-rule,kicad/U.FL_Hirose_U.FL-R-SMT-1_Vertical.step,kicad-ufl-step))
$(call label-rules,9603N,top bottom)

$(call fp,9603N): $(SOCKET_9603N)

$(FP_9603N_WA): tools/kicad.py library.json $(M9603N)/module.json $(SOCKET_9603N) $(WUERTH_9603N)
	$(PYTHON) tools/kicad.py footprint --module $(M9603N) --variant WA-SMSI-M2 --out $@

# The variant's footprint loads a model named after itself; it adds the Wuerth standoffs
$(call step,9603N_WA-SMSI-M2): VARIANT_9603N := --variant WA-SMSI-M2

$(STEPS_9603N): tools/model.py $(M9603N)/module.json $(M9603N)/base.step $(SOCKET_9603N) $(UFL_9603N) \
		$(OUT)/build/9603N/label-top.svg $(OUT)/build/9603N/label-bottom.svg
	@mkdir -p $(dir $@)
	$(PYTHON) tools/model.py parametric --module $(M9603N) $(VARIANT_9603N) \
		$(foreach side,top bottom,--label $(side)=$(OUT)/build/9603N/label-$(side).svg) --out $@
