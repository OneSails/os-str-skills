.PHONY: skills-list skills-validate skills-install-local

skills-list:
	python3 scripts/validate-skills.py --list

skills-validate:
	python3 scripts/validate-skills.py

skills-install-local:
	python3 scripts/install-local.py $(ARGS)
