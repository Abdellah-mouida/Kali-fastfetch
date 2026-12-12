.PHONY: help lint test install uninstall preview preview-animate check

help:
	@printf '%s\n' \
		'KaliFastfetch Makefile Targets:' \
		'  make lint             Validate POSIX sh syntax for all scripts' \
		'  make test             Run full automated test suite' \
		'  make preview          Preview static KaliFastfetch from repo' \
		'  make preview-animate  Preview animated startup sequence from repo' \
		'  make check            Run environment diagnostics' \
		'  make install          Install KaliFastfetch for current user' \
		'  make uninstall        Uninstall KaliFastfetch and restore backups'

lint:
	@for f in install.sh uninstall.sh bin/kalifastfetch scripts/*.sh tests/*.sh; do \
		sh -n "$$f" && printf '[OK] sh -n %s\n' "$$f"; \
	done

test: lint
	@sh tests/test-config.sh
	@sh tests/test-installer.sh
	@sh tests/test-rendering.sh

preview:
	@./bin/kalifastfetch --static

preview-animate:
	@./bin/kalifastfetch --animate

check:
	@./bin/kalifastfetch --check

install:
	@./install.sh

uninstall:
	@./uninstall.sh
