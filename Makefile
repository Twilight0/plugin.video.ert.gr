ADDON_ID := plugin.video.ert.gr
VERSION := $(shell sed -n 's/.*<addon[^>]*version="\([^"]*\)".*/\1/p' addon.xml)
ZIP := $(ADDON_ID)-$(VERSION).zip
STAGE := build/$(ADDON_ID)

.PHONY: zip verify clean

zip:
	@rm -rf build
	@mkdir -p $(STAGE)
	@tar \
		--exclude='./.git' \
		--exclude='./build' \
		--exclude='./tests' \
		--exclude='./__pycache__' \
		--exclude='*/__pycache__' \
		--exclude='./*.zip' \
		-cf - . | tar -xf - -C $(STAGE)
	@rm -f $(ZIP)
	@cd build && zip -rq ../$(ZIP) $(ADDON_ID)
	@$(MAKE) verify
	@echo "Created $(ZIP)"

verify:
	@unzip -tq $(ZIP)
	@unzip -Z1 $(ZIP) | grep -qx '$(ADDON_ID)/addon.xml'
	@if unzip -Z1 $(ZIP) | grep -Eq '(^|/)(tests|\.git|__pycache__)($|/)'; then \
		echo "Archive contains development artifacts"; \
		exit 1; \
	fi
	@if unzip -Z1 $(ZIP) | grep -q '\.zip$$'; then \
		echo "Archive contains nested ZIP files"; \
		exit 1; \
	fi

clean:
	@rm -rf build
	@rm -f $(ZIP)
