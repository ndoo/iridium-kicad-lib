# 3D model build for the 9704: a shielding can plus a generated label.
M9704      := modules/9704
LABEL_9704 := $(OUT)/build/9704/label.svg
PLAIN_CAN_9704 := $(OUT)/build/9704/can-plain.step
# An overlay may set another can and its own options before this file is read
CAN_9704   ?= $(PLAIN_CAN_9704)
# KiCad draws the plain block lighter than a can with sheet-metal detail; this grey matches that look
CAN_ARGS_9704 ?= --can-gray 0.6

CANS += $(PLAIN_CAN_9704)

$(call label-rules,9704)

$(call fp,9704): $(M9704)/pads.json

$(PLAIN_CAN_9704): tools/model.py $(M9704)/module.json
	@mkdir -p $(dir $@)
	$(PYTHON) tools/model.py plain-can --module $(M9704) --out $@

$(call step,9704): $(LABEL_9704) $(CAN_9704) tools/model.py $(M9704)/module.json
	@mkdir -p $(dir $@)
	$(PYTHON) tools/model.py assemble --module $(M9704) --label $(LABEL_9704) --can $(CAN_9704) $(CAN_ARGS_9704) --out $@
