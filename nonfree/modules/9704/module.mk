# The 9704 can is cut out of the vendor's STEP of the RockBLOCK 9704, fetched from nonfree/assets.lock.
VENDOR_STEP_9704 := $(THIRD_PARTY)/vendor/RockBLOCK_9704-SMA-2A.step
CAN_9704      := $(OUT)/build/9704/can.step
CAN_ARGS_9704 :=

CANS += $(CAN_9704)

$(CAN_9704): $(FETCH_STAMP) nonfree/tools/vendor_can.py tools/model.py nonfree/modules/9704/vendor.json
	@mkdir -p $(dir $@)
	$(PYTHON) nonfree/tools/vendor_can.py --config nonfree/modules/9704/vendor.json --vendor $(VENDOR_STEP_9704) --out $@
