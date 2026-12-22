# Included by the Makefile for FLAVOR=nonfree, before the module.mk files of modules/.
LOCKS         += nonfree/assets.lock
FETCH_STAMP   := $(THIRD_PARTY)/.fetched-nonfree
LABEL_ROOT    := nonfree/modules
LABEL_ARGS    := --assets $(THIRD_PARTY)/logos
LABEL_DEPS    := nonfree/tools/artwork.py nonfree/tools/pdf_paths.py
REUSE_PARTS   += nonfree/package/REUSE.toml
INSTALL_PARTS += nonfree/package/INSTALL.txt
PCM_METADATA  := nonfree/package/pcm-metadata.json
EXTRA_LICENSES := nonfree/package/LicenseRef-Third-Party-Content.txt

include $(wildcard $(foreach m,$(MODULES),nonfree/modules/$(m)/module.mk))
