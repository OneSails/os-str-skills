.PHONY: skills-list skills-validate skills-install-local skills-test

skills-list:
	python3 scripts/validate-skills.py --list

skills-validate: skills-test
	python3 scripts/validate-skills.py

skills-test:
	python3 -B -m unittest discover -s tests

skills-install-local:
	python3 scripts/install-local.py $(ARGS)
