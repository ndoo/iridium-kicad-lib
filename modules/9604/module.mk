# The 9604 reuses the KiCad SARA footprint's pads and the KiCad SARA STEP, fetched from assets.lock.
M9604          := modules/9604
SARA_FP_9604   := $(THIRD_PARTY)/kicad/ublox_SARA_LGA-96.kicad_mod
SARA_STEP_9604 := $(THIRD_PARTY)/kicad/ublox_SARA_LGA-96.step
LABEL_9604     := $(OUT)/build/9604/label.svg

$(eval $(call fetch-rule,kicad/ublox_SARA_LGA-96.kicad_mod,kicad-ublox-sara-footprint))
$(eval $(call fetch-rule,kicad/ublox_SARA_LGA-96.step,kicad-ublox-sara-step))
$(call label-rules,9604)

$(call fp,9604): $(SARA_FP_9604)

$(call step,9604): $(SARA_STEP_9604) $(LABEL_9604) tools/model.py $(M9604)/module.json
	@mkdir -p $(dir $@)
	$(PYTHON) tools/model.py step-edit --module $(M9604) --label $(LABEL_9604) --out $@
