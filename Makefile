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
	@for f in install.sh uninstall.sh bin/fastfetch scripts/*.sh tests/*.sh; do \
		sh -n "$$f" && printf '[OK] sh -n %s\n' "$$f"; \
	done
	@if command -v python3 >/dev/null 2>&1; then \
		for pyf in scripts/dashboard.py scripts/telemetry.py scripts/tui.py; do \
			python3 -c "import ast,sys; ast.parse(open(sys.argv[1], encoding='utf-8').read())" "$$pyf" && printf '[OK] python3 ast check %s\n' "$$pyf"; \
		done; \
	fi

test: lint
	@sh tests/test-config.sh
	@sh tests/test-installer.sh
	@sh tests/test-rendering.sh
	@python3 -m unittest tests/test-tui.py

preview:
	@./bin/fastfetch --static

preview-animate:
	@./bin/fastfetch

check:
	@./bin/fastfetch --check

install:
	@./install.sh

uninstall:
	@./uninstall.sh
