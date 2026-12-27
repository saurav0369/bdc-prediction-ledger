# BDC Prediction Ledger: run from the top folder.
#   make verify    seals, hashes and Bitcoin timestamps; needs nothing but Python
#   make check     every number shown still matches its result file
#   make control   the control with no training, from the saved LLM answers
#   make figures   the charts (ARCHIVO=folder with archivo-400.ttf and archivo-500.ttf)
#   make pictures  the 3D pictures; needs bpy and pillow, about 40 minutes on two cores

PY ?= python3

.PHONY: verify check control figures pictures

verify:
	$(PY) verify.py

check: verify
	$(PY) -m pytest -q tests

control:
	$(PY) results/fair_control/no_training_rule.py

figures:
	$(PY) figures/charts.py && $(PY) figures/figure1.py

pictures:
	$(PY) figures/spiral.py
