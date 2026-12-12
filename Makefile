.PHONY: test demo quickstart clean check-data metrics

test:
	python3 -m unittest discover -s tests -v

demo:
	@python3 -m factory.demo

quickstart: demo
	@echo 'Next, run `python3 -m factory status --run out/demo-run` to inspect the result.'

check-data:
	@python3 -m factory.metrics --check-data

metrics:
	@python3 -m factory.metrics

clean:
	rm -rf out
