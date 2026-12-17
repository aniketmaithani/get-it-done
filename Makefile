.PHONY: check analyse build status release-check
check:
	./sivs evaluate
analyse build status release-check:
	./sivs $@
