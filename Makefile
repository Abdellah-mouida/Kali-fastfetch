SHELL = /bin/sh

.PHONY: test test-shell test-config test-rendering test-installer

test: test-shell test-config test-rendering test-installer

test-shell:
	sh tests/test-shell.sh

test-config:
	sh tests/test-config.sh

test-rendering:
	sh tests/test-rendering.sh

test-installer:
	sh tests/test-installer.sh
