# "make venv" creates this environment; once it exists its Python and lint tools are used
VENV ?= .venv
ifneq ($(wildcard $(VENV)/bin/python),)
PYTHON ?= $(VENV)/bin/python
export PATH := $(abspath $(VENV)/bin):$(PATH)
endif
PYTHON ?= python3
KICAD_CLI ?= kicad-cli
# free builds from openly licensed inputs only; nonfree adds the overlay in nonfree/
FLAVOR ?= free
ifeq ($(filter $(FLAVOR),free nonfree),)
$(error FLAVOR must be free or nonfree)
endif
OUT    ?= out/$(FLAVOR)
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
ZIP       := $(OUT)/$(LIB)-$(FLAVOR)-kicad-lib.zip
PCM_ZIP   := $(OUT)/$(LIB)-$(FLAVOR)-pcm.zip
INSTALL   := $(OUT)/build/INSTALL.txt
REUSE     := $(OUT)/build/REUSE.toml
LICENSE_TEXTS := LICENSES/MIT.txt $(addprefix $(THIRD_PARTY)/licenses/,CC-BY-SA-4.0.txt KiCad-libraries-exception.txt)
RENDER_DIR := $(OUT)/render
RENDERS   := $(foreach m,$(MODULES),$(RENDER_DIR)/$(m)/render-top.png)
MODULE_ARGS := $(addprefix --module modules/,$(MODULES))

.DEFAULT_GOAL := all

# The nonfree overlay adds to these or replaces them
LOCKS         := assets.lock
FETCH_STAMP   := $(THIRD_PARTY)/.fetched
LABEL_ROOT    := modules
LABEL_ARGS    :=
LABEL_DEPS    :=
REUSE_PARTS   := package/REUSE.toml
INSTALL_PARTS := package/INSTALL.txt
PCM_METADATA  := package/pcm-metadata.json
EXTRA_LICENSES :=
LABELS :=
CANS   :=
ifeq ($(FLAVOR),nonfree)
ifeq ($(wildcard nonfree/nonfree.mk),)
$(error FLAVOR=nonfree needs the nonfree/ directory)
endif
include nonfree/nonfree.mk
endif
LOCK_ARGS := $(addprefix --lock ,$(LOCKS))

# $(eval $(call fetch-rule,<file under THIRD_PARTY>,<assets.lock entry>)) fetches one entry when a rule needs its file
define fetch-rule
$$(THIRD_PARTY)/$(1): $$(LOCKS) tools/fetch.py
	$$(PYTHON) tools/fetch.py --dest $$(THIRD_PARTY) $$(LOCK_ARGS) $(2)
	@touch $$@
endef

# One label SVG from the flavor's label.py: $(1) module, $(2) file stem, $(3) label.py options
define label-rule
LABELS += $$(OUT)/build/$(1)/$(2).svg

$$(OUT)/build/$(1)/$(2).svg: $$(FETCH_STAMP) $$(LABEL_ROOT)/$(1)/label.py modules/$(1)/label.py tools/labellib.py $$(LABEL_DEPS)
	@mkdir -p $$(dir $$@)
	$$(PYTHON) $$(LABEL_ROOT)/$(1)/label.py $(3) --fonts $$(THIRD_PARTY)/fonts $$(LABEL_ARGS) --out $$@
endef

# $(call label-rules,<module>) builds label.svg; $(call label-rules,<module>,<sides>) builds label-<side>.svg per side
label-rules = $(if $(2),$(foreach s,$(2),$(eval $(call label-rule,$(1),label-$(s),--side $(s)))),$(eval $(call label-rule,$(1),label,)))

# Each module.mk adds its can targets to CANS, defines the rule for its STEP and lists the files its
# footprint is built from
include $(foreach m,$(MODULES),modules/$(m)/module.mk)

.PHONY: all help venv fetch verify footprint symbol label can step package pcm release render render-symbol check repro compare lint klc clean distclean

all: footprint symbol step ## Footprints, symbols and 3D models in out/free/, or out/nonfree/ with FLAVOR=nonfree

help: ## List the targets
	@awk -F ':.*## ' '/^[a-z-]+:.*## / {printf "  %-14s %s\n", $$1, $$2}' Makefile

# Python 3.13 is the version the pinned packages are tested with
VENV_PYTHON ?= python3.13

venv: ## Create .venv with the build and lint tools; later runs of make use it
	$(VENV_PYTHON) -m venv $(VENV)
	$(VENV)/bin/pip install -r requirements.txt -r requirements-ci.txt

define fetch-all
$(PYTHON) tools/fetch.py --dest $(THIRD_PARTY) $(LOCK_ARGS)
@touch $(FETCH_STAMP)
endef

fetch: ## Download every input of the flavor's lock files into third_party/
	$(fetch-all)

$(FETCH_STAMP): $(LOCKS) tools/fetch.py
	$(fetch-all)

verify: ## Check the fetched files against the lock files, without network access
	$(PYTHON) tools/fetch.py $(LOCK_ARGS) --verify

footprint: $(FOOTPRINTS) ## Footprints only
symbol: $(SYMBOL) ## Symbol library only
label: $(LABELS)
can: $(CANS)
step: $(STEPS) ## 3D models only
package: $(ZIP) ## Zip for manual installation
render: $(RENDERS) ## Images of each module; needs KiCad 10's kicad-cli (KICAD_CLI) and rsvg-convert

$(call fp,%): tools/kicad.py library.json modules/%/module.json
	$(PYTHON) tools/kicad.py footprint --module modules/$* --out $@

$(SYMBOL): tools/kicad.py library.json $(foreach m,$(MODULES),modules/$(m)/module.json)
	$(PYTHON) tools/kicad.py symbol $(MODULE_ARGS) --out $@

$(RENDER_DIR)/%/render-top.png: $(call fp,%) $(SYMBOL) $(call step,%) tools/render.py
	KICAD_CLI="$(KICAD_CLI)" $(PYTHON) tools/render.py --lib $(OUT) --out $(RENDER_DIR) --module modules/$*

render-symbol: $(SYMBOL)
	KICAD_CLI="$(KICAD_CLI)" $(PYTHON) tools/render.py --symbol-only --lib $(OUT) --out $(RENDER_DIR) $(MODULE_ARGS)

$(INSTALL): $(INSTALL_PARTS) library.json
	@mkdir -p $(dir $@)
	cat $(INSTALL_PARTS) | sed -e 's/@LIB@/$(LIB)/g' -e 's/@MODEL_DIR_VAR@/$(MODEL_DIR_VAR)/g' > $@

$(REUSE): $(REUSE_PARTS)
	@mkdir -p $(dir $@)
	cat $(REUSE_PARTS) > $@

# Deterministic zip: fixed file order, timestamps normalised, no extra attributes.
$(ZIP): $(FOOTPRINTS) $(SYMBOL) $(STEPS) $(INSTALL) $(REUSE) $(EXTRA_LICENSES) LICENSES/MIT.txt $(FETCH_STAMP)
	@rm -rf $(OUT)/build/stage $@
	@mkdir -p $(OUT)/build/stage/LICENSES
	@cp -R $(OUT)/$(LIB).pretty $(OUT)/$(LIB).3dshapes $(SYMBOL) $(INSTALL) $(REUSE) $(OUT)/build/stage/
	@cp $(LICENSE_TEXTS) $(EXTRA_LICENSES) $(OUT)/build/stage/LICENSES/
	@find $(OUT)/build/stage -exec touch -t 202001010000 {} +
	cd $(OUT)/build/stage && find . -type f | LC_ALL=C sort | sed 's|^\./||' | zip -X -q -@ $(abspath $@)
	@echo "wrote $@"

# The package for KiCad's Plugin and Content Manager; a release passes its version.
PCM_VERSION ?= 0.0.0

pcm: $(FOOTPRINTS) $(SYMBOL) $(STEPS) $(REUSE_PARTS) $(PCM_METADATA) $(EXTRA_LICENSES) $(FETCH_STAMP) ## Plugin and Content Manager package
	$(PYTHON) tools/pcm.py package --lib $(OUT) --version $(PCM_VERSION) --out $(PCM_ZIP) \
		--metadata $(PCM_METADATA) --reuse $(REUSE_PARTS) --licenses $(LICENSE_TEXTS) $(EXTRA_LICENSES)

release: ## Both zips of both flavors
	$(MAKE) FLAVOR=free package pcm
	$(MAKE) FLAVOR=nonfree package pcm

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
	ruff check tools modules nonfree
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
	rm -rf out $(OUT)

distclean: clean ## Also remove third_party/
	rm -rf $(THIRD_PARTY)
