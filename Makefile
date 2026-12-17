PYTHON := python3
CONFIG ?= config.txt
PKG_DIR := mazegen

.PHONY: install run debug lint lint-strict test package clean

install:
	$(PYTHON) -m pip install -r requirements.txt

run:
	$(PYTHON) a_maze_ing.py $(CONFIG)

debug:
	$(PYTHON) -m pdb a_maze_ing.py $(CONFIG)

lint:
	flake8 .
	mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports \
		--disallow-untyped-defs --check-untyped-defs

lint-strict:
	flake8 .
	mypy . --strict

test:
	pytest tests/

package:
	cd $(PKG_DIR) && $(PYTHON) -m build
	cp $(PKG_DIR)/dist/mazegen-*.whl .
	cp $(PKG_DIR)/dist/mazegen-*.tar.gz .

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .mypy_cache .pytest_cache
	rm -rf $(PKG_DIR)/dist $(PKG_DIR)/build $(PKG_DIR)/*.egg-info