.PHONY: test demo quickstart clean

test:
	python3 -m unittest discover -s tests -v

demo:
	@python3 -m factory.demo

quickstart: demo
	@echo 'Next, run `python3 -m factory status --run out/demo-run` to inspect the result.'

clean:
	rm -rf out
