# "make venv" creates this environment; once it exists its Python and lint tools are used
VENV ?= .venv
ifneq ($(wildcard $(VENV)/bin/python),)
PYTHON ?= $(VENV)/bin/python
export PATH := $(abspath $(VENV)/bin):$(PATH)
endif
PYTHON ?= python3
KICAD_CLI ?= kicad-cli
OUT    ?= out
THIRD_PARTY  ?= third_party
export THIRD_PARTY

# library.json holds the library name and the path variable of the 3D models
LIBRARY := $(shell $(PYTHON) tools/kicad.py library)
LIB     := $(or $(word 1,$(LIBRARY)),$(error cannot read library.json with $(PYTHON)))
MODEL_DIR_VAR := $(word 2,$(LIBRARY))
MODULES   ?= $(sort $(patsubst modules/%/module.json,%,$(wildcard modules/*/module.json)))
# A derived symbol needs its parent in the library
override MODULES := $(or $(shell $(PYTHON) tools/kicad.py modules --closure $(MODULES)),$(error cannot list the modules))

# $(call fp,<name>) and $(call step,<name>) are the footprint and the 3D model called Iridium_<name>
fp   = $(OUT)/$(LIB).pretty/Iridium_$(1).kicad_mod
step = $(OUT)/$(LIB).3dshapes/Iridium_$(1).step

FOOTPRINTS := $(foreach m,$(MODULES),$(call fp,$(m)))
STEPS     := $(foreach m,$(MODULES),$(call step,$(m)))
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

# $(eval $(call fetch-rule,<file under THIRD_PARTY>,<assets.lock entry>)) fetches one entry when a rule needs its file
define fetch-rule
$$(THIRD_PARTY)/$(1): assets.lock tools/fetch.py
	$$(PYTHON) tools/fetch.py --dest $$(THIRD_PARTY) $(2)
	@touch $$@
endef

# One label SVG with third-party artwork and one without: $(1) module, $(2) file stem, $(3) label.py options
define label-rule
LABELS += $$(OUT)/build/$(1)/$(2).svg $$(OUT)/build/$(1)/$(2)-free.svg

$$(OUT)/build/$(1)/$(2).svg: $$(FONTS_STAMP) modules/$(1)/label.py tools/labellib.py
	@mkdir -p $$(dir $$@)
	$$(PYTHON) modules/$(1)/label.py $(3) --fonts $$(THIRD_PARTY)/fonts --assets $$(THIRD_PARTY)/logos --out $$@

$$(OUT)/build/$(1)/$(2)-free.svg: $$(FONTS_STAMP) modules/$(1)/label.py tools/labellib.py
	@mkdir -p $$(dir $$@)
	$$(PYTHON) modules/$(1)/label.py $(3) --free --fonts $$(THIRD_PARTY)/fonts --out $$@
endef

# $(call label-rules,<module>) builds label.svg; $(call label-rules,<module>,<sides>) builds label-<side>.svg per side
label-rules = $(if $(2),$(foreach s,$(2),$(eval $(call label-rule,$(1),label-$(s),--side $(s)))),$(eval $(call label-rule,$(1),label,)))

# Each module.mk adds its label and can targets to these, defines the rule for its STEP and
# lists the files its footprint is built from
LABELS :=
CANS   :=
# Models with third-party content, which the footprints show
NONFREE_STEPS :=
include $(foreach m,$(MODULES),modules/$(m)/module.mk)

.PHONY: all help venv fetch verify footprint symbol label can step package pcm render render-symbol check repro compare lint klc clean distclean

all: footprint symbol step ## Footprints, symbols and 3D models in out/ (the default)

help: ## List the targets
	@awk -F ':.*## ' '/^[a-z-]+:.*## / {printf "  %-14s %s\n", $$1, $$2}' Makefile

# Python 3.13 is the version the pinned packages are tested with
VENV_PYTHON ?= python3.13

venv: ## Create .venv with the build and lint tools; later runs of make use it
	$(VENV_PYTHON) -m venv $(VENV)
	$(VENV)/bin/pip install -r requirements.txt -r requirements-ci.txt

define fetch-all
$(PYTHON) tools/fetch.py --dest $(THIRD_PARTY)
@touch $(FONTS_STAMP)
endef

fetch: ## Download every input in assets.lock into third_party/
	$(fetch-all)

$(FONTS_STAMP): assets.lock tools/fetch.py
	$(fetch-all)

verify: ## Check the fetched files against assets.lock, without network access
	$(PYTHON) tools/fetch.py --verify

footprint: $(FOOTPRINTS) ## Footprints only
symbol: $(SYMBOL) ## Symbol library only
label: $(LABELS)
can: $(CANS)
step: $(STEPS) $(NONFREE_STEPS) ## 3D models only
package: $(ZIP) ## Zip for manual installation
render: $(RENDERS) ## Images of each module; needs KiCad 10's kicad-cli (KICAD_CLI) and rsvg-convert

$(call fp,%): tools/kicad.py library.json modules/%/module.json
	$(PYTHON) tools/kicad.py footprint --module modules/$* --out $@

$(SYMBOL): tools/kicad.py library.json $(foreach m,$(MODULES),modules/$(m)/module.json)
	$(PYTHON) tools/kicad.py symbol $(MODULE_ARGS) --out $@

$(RENDER_DIR)/%/render-top.png: $(call fp,%) $(SYMBOL) $(call step,%_Nonfree) tools/render.py
	KICAD_CLI="$(KICAD_CLI)" $(PYTHON) tools/render.py --lib $(OUT) --out $(RENDER_DIR) --module modules/$*

render-symbol: $(SYMBOL)
	KICAD_CLI="$(KICAD_CLI)" $(PYTHON) tools/render.py --symbol-only --lib $(OUT) --out $(RENDER_DIR) $(MODULE_ARGS)

$(INSTALL): package/INSTALL.txt library.json
	@mkdir -p $(dir $@)
	sed -e 's/@LIB@/$(LIB)/g' -e 's/@MODEL_DIR_VAR@/$(MODEL_DIR_VAR)/g' $< > $@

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

pcm: $(FOOTPRINTS) $(SYMBOL) $(STEPS) $(NONFREE_STEPS) $(NOTICES) $(FONTS_STAMP) ## Plugin and Content Manager package
	$(PYTHON) tools/pcm.py package --lib $(OUT) --version $(PCM_VERSION) --out $(PCM_ZIP) \
		--licenses LICENSES/MIT.txt package/LicenseRef-Third-Party-Content.txt $(LICENSE_TEXTS)

# CHECK_STEP=1 also requires every STEP model to exist and be non-empty.
CHECK_STEP ?= 0

check: $(FOOTPRINTS) $(SYMBOL) ## Check each module.json against its schema, and the built files against it
	$(PYTHON) tools/check.py --lib $(OUT) $(if $(filter 1,$(CHECK_STEP)),--step) $(MODULE_ARGS)

# Builds the library a second time, with another hash seed, and fails if a file differs.
repro: all ## Build a second time and fail if a file differs
	rm -rf $(OUT)/repro
	PYTHONHASHSEED=1 $(MAKE) OUT=$(OUT)/repro all
	$(PYTHON) tools/compare.py --exact --base $(OUT)/repro --head $(OUT)

# Lists the modules whose images differ from those of the library in BASE.
compare: ## List the modules whose files differ from the library in BASE
	@$(PYTHON) tools/compare.py --base $(BASE) --head $(OUT) $(if $(COMPARE_SUMMARY),--summary $(COMPARE_SUMMARY)) $(MODULE_ARGS)

# Needs the tools in requirements-ci.txt.
lint: ## Run ruff, shellcheck, actionlint and the repository checks
	ruff check tools modules
	shellcheck tools/*.sh
	actionlint
	$(PYTHON) tools/repo_check.py
	$(PYTHON) tools/klc_check.py --doc docs/KLC.md

# KiCad's checker, fetched at this commit; set KLC_DIR to the library_utils directory of another checkout
KLC_REPO ?= https://gitlab.com/kicad/libraries/kicad-library-tools.git
KLC_REV  := a903a695bf4e69905e9e56548f44dd46cdc1130e
KLC_CHECKOUT := $(THIRD_PARTY)/klc
KLC_STAMP := $(KLC_CHECKOUT)/.rev-$(KLC_REV)
KLC_DIR ?= $(KLC_CHECKOUT)/library_utils

$(KLC_STAMP):
	rm -rf $(KLC_CHECKOUT)
	git clone --quiet --filter=blob:none --no-checkout $(KLC_REPO) $(KLC_CHECKOUT)
	git -C $(KLC_CHECKOUT) checkout --quiet $(KLC_REV)
	@touch $@

klc: $(FOOTPRINTS) $(SYMBOL) $(if $(filter $(KLC_CHECKOUT)/library_utils,$(KLC_DIR)),$(KLC_STAMP)) ## Run the KiCad Library Convention checks
	$(PYTHON) tools/klc_check.py --klc $(KLC_DIR) --lib $(OUT)

clean: ## Remove out/
	rm -rf $(OUT)

distclean: clean ## Also remove third_party/
	rm -rf $(THIRD_PARTY)
