.PHONY: build test eval install clean

build:
	python3 generate.py --no-install

test:
	./tests/gate.sh

eval:
	./evals/theme-contract.sh

install:
	./scripts/install.sh

clean:
	rm -rf dist
