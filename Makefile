PYTHON ?= python3
KICAD_CLI ?= kicad-cli
OUT    ?= out
THIRD_PARTY  ?= third_party
export THIRD_PARTY

LIB       := RF_Module_Iridium
MODULES   ?= $(sort $(patsubst modules/%/module.json,%,$(wildcard modules/*/module.json)))
# A derived symbol needs its parent in the library
override MODULES := $(sort $(MODULES) $(shell sed -n 's/^  "extends": "\(.*\)",$$/\1/p' $(MODULES:%=modules/%/module.json)))
FOOTPRINTS := $(foreach m,$(MODULES),$(OUT)/$(LIB).pretty/Iridium_$(m).kicad_mod)
STEPS     := $(foreach m,$(MODULES),$(OUT)/$(LIB).3dshapes/Iridium_$(m).step)
SYMBOL    := $(OUT)/$(LIB).kicad_sym
ZIP       := $(OUT)/$(LIB)-kicad-lib.zip
PCM_ZIP   := $(OUT)/$(LIB)-pcm.zip
INSTALL   := $(OUT)/build/INSTALL.txt
NOTICES   := package/REUSE.toml package/LicenseRef-Third-Party-Content.txt
LICENSE_TEXTS := $(addprefix $(THIRD_PARTY)/licenses/,CC-BY-SA-4.0.txt KiCad-libraries-exception.txt)
RENDER_DIR := $(OUT)/render
RENDERS   := $(foreach m,$(MODULES),$(RENDER_DIR)/$(m)/render-top.png)
MODULE_ARGS := $(addprefix --module modules/,$(MODULES))

FONTS_STAMP := $(THIRD_PARTY)/.fetched

.DEFAULT_GOAL := all

# Each module.mk adds its label and can targets to these, defines the rule for its STEP and
# lists the files its footprint is built from
LABELS :=
CANS   :=
# Models with third-party content, which the footprints show
NONFREE_STEPS :=
include $(foreach m,$(MODULES),modules/$(m)/module.mk)

# A module with one label lists label.svg and label-free.svg in LABELS
$(filter $(OUT)/build/%/label.svg,$(LABELS)): $(OUT)/build/%/label.svg: $(FONTS_STAMP) modules/%/label.py tools/labellib.py
	@mkdir -p $(dir $@)
	$(PYTHON) modules/$*/label.py --fonts $(THIRD_PARTY)/fonts --assets $(THIRD_PARTY)/logos --out $@

$(filter $(OUT)/build/%/label-free.svg,$(LABELS)): $(OUT)/build/%/label-free.svg: $(FONTS_STAMP) modules/%/label.py tools/labellib.py
	@mkdir -p $(dir $@)
	$(PYTHON) modules/$*/label.py --free --fonts $(THIRD_PARTY)/fonts --out $@

.PHONY: all fetch verify footprint symbol label can step package pcm render render-symbol check repro compare lint klc clean distclean FORCE

all: footprint symbol step

fetch:
	THIRD_PARTY=$(THIRD_PARTY) $(PYTHON) tools/fetch.py --dest $(THIRD_PARTY)
	@touch $(FONTS_STAMP)

$(FONTS_STAMP): assets.lock tools/fetch.py
	THIRD_PARTY=$(THIRD_PARTY) $(PYTHON) tools/fetch.py --dest $(THIRD_PARTY)
	@touch $@

verify:
	$(PYTHON) tools/fetch.py --verify

footprint: $(FOOTPRINTS)
symbol: $(SYMBOL)
label: $(LABELS)
can: $(CANS)
step: $(STEPS) $(NONFREE_STEPS)
package: $(ZIP)
render: $(RENDERS)

$(OUT)/$(LIB).pretty/Iridium_%.kicad_mod: tools/kicad.py modules/%/module.json
	$(PYTHON) tools/kicad.py footprint --module modules/$* --out $@

$(SYMBOL): tools/kicad.py $(foreach m,$(MODULES),modules/$(m)/module.json)
	$(PYTHON) tools/kicad.py symbol $(MODULE_ARGS) --out $@

# Images of each module's footprint, symbol and 3D model; needs kicad-cli (KICAD_CLI) and rsvg-convert.
$(RENDER_DIR)/%/render-top.png: $(OUT)/$(LIB).pretty/Iridium_%.kicad_mod $(SYMBOL) $(OUT)/$(LIB).3dshapes/Iridium_%_Nonfree.step tools/render.py
	KICAD_CLI="$(KICAD_CLI)" $(PYTHON) tools/render.py --lib $(OUT) --out $(RENDER_DIR) --module modules/$*

render-symbol: $(SYMBOL)
	KICAD_CLI="$(KICAD_CLI)" $(PYTHON) tools/render.py --symbol-only --lib $(OUT) --out $(RENDER_DIR) $(MODULE_ARGS)

define INSTALL_TEXT
Iridium modules KiCad library

Setting up

1. Keep the files of this directory together, in a place they can stay.
2. In Preferences > Manage Symbol Libraries, add $(LIB).kicad_sym with the nickname $(LIB).
3. In Preferences > Manage Footprint Libraries, add $(LIB).pretty with the nickname $(LIB).
4. In Preferences > Configure Paths, add RF_MODULE_IRIDIUM_3DMODEL_DIR and set it to the full path of
   this directory. The footprints use it to find their 3D models in $(LIB).3dshapes.

Choosing a 3D model

Each footprint lists two 3D models. The one ending in _Nonfree is shown: it has third-party logos,
approval marks, font outlines or vendor geometry. The other one has none of these and is hidden. To use
it, open the properties of the placed footprint and, on the 3D Models tab, change which one is shown.

Licences

REUSE.toml lists the licence of each file, and LICENSES/ holds the texts. Some files are adapted from
the KiCad libraries, and the _Nonfree 3D models contain content that belongs to third parties.
endef
export INSTALL_TEXT

# Rewritten only when the text changes, which also rebuilds the zip for another set of MODULES
$(INSTALL): FORCE
	@mkdir -p $(dir $@)
	@printf '%s\n' "$$INSTALL_TEXT" | cmp -s - $@ || printf '%s\n' "$$INSTALL_TEXT" > $@

# Deterministic zip: fixed file order, timestamps normalised, no extra attributes.
$(ZIP): $(FOOTPRINTS) $(SYMBOL) $(STEPS) $(NONFREE_STEPS) $(INSTALL) $(NOTICES) LICENSES/MIT.txt $(FONTS_STAMP)
	@rm -rf $(OUT)/build/stage $@
	@mkdir -p $(OUT)/build/stage/LICENSES
	@cp -R $(OUT)/$(LIB).pretty $(OUT)/$(LIB).3dshapes $(SYMBOL) $(INSTALL) package/REUSE.toml $(OUT)/build/stage/
	@cp LICENSES/MIT.txt package/LicenseRef-Third-Party-Content.txt $(LICENSE_TEXTS) $(OUT)/build/stage/LICENSES/
	@find $(OUT)/build/stage -exec touch -t 202001010000 {} +
	cd $(OUT)/build/stage && find . -type f | LC_ALL=C sort | sed 's|^\./||' | zip -X -q -@ $(abspath $@)
	@echo "wrote $@"

# The package for KiCad's Plugin and Content Manager; a release passes its version.
PCM_VERSION ?= 0.0.0

pcm: $(FOOTPRINTS) $(SYMBOL) $(STEPS) $(NONFREE_STEPS) $(NOTICES) $(FONTS_STAMP)
	$(PYTHON) tools/pcm.py package --lib $(OUT) --version $(PCM_VERSION) --out $(PCM_ZIP) \
		--licenses LICENSES/MIT.txt package/LicenseRef-Third-Party-Content.txt $(LICENSE_TEXTS)

# CHECK_STEP=1 also requires every STEP model to exist and be non-empty.
CHECK_STEP ?= 0

check: $(FOOTPRINTS) $(SYMBOL)
	$(PYTHON) tools/check.py --lib $(OUT) $(if $(filter 1,$(CHECK_STEP)),--step) $(MODULE_ARGS)

# Builds the library a second time, with another hash seed, and fails if a file differs.
repro: all
	rm -rf $(OUT)/repro
	PYTHONHASHSEED=1 $(MAKE) OUT=$(OUT)/repro all
	$(PYTHON) tools/compare.py --exact --base $(OUT)/repro --head $(OUT)

# Lists the modules whose images differ from those of the library in BASE.
compare:
	@$(PYTHON) tools/compare.py --base $(BASE) --head $(OUT) $(if $(COMPARE_SUMMARY),--summary $(COMPARE_SUMMARY)) $(MODULE_ARGS)

# Needs the tools in requirements-ci.txt.
lint:
	ruff check tools modules
	shellcheck tools/*.sh
	actionlint
	$(PYTHON) tools/repo_check.py
	$(PYTHON) tools/klc_check.py --doc docs/KLC.md

# KLC_DIR is the library_utils directory of a kicad-library-tools checkout.
KLC_DIR ?= kicad-library-tools/library_utils

klc: $(FOOTPRINTS) $(SYMBOL)
	$(PYTHON) tools/klc_check.py --klc $(KLC_DIR) --lib $(OUT)

clean:
	rm -rf $(OUT)

distclean: clean
	rm -rf $(THIRD_PARTY)
