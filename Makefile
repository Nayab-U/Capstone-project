.PHONY: help setup reproduce cohort features dictionary dashboard-data app train predict test lint format clean

help:           ## show this list of commands
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/'

setup:          ## install everything the project needs
	uv sync --all-groups

reproduce:      ## rebuild everything from the raw CSVs: data, notebooks, dashboard (~2-3 h)
	$(MAKE) cohort features dictionary
	for nb in 02-HELIOS 03-HELIOS-models 04-HELIOS-test-results 05-HELIOS-drivers \
	          06-HELIOS-timeline; do \
		uv run jupyter nbconvert --to notebook --execute --inplace \
			--ExecutePreprocessor.timeout=-1 notebooks/$$nb.ipynb || exit 1; \
	done
	$(MAKE) dashboard-data

cohort:         ## build the HELIOS cohort, flow table and train/test split
	uv run python -m src.cohort

features:       ## build the feature tables for every checkpoint (2-48 h)
	uv run python -m src.feature_engine

dictionary:     ## regenerate docs/data_dictionary.md
	uv run python -m src.data_dictionary

dashboard-data: ## prepare the dashboard tables and calculator models (after notebooks 03-06)
	uv run python -m src.dashboard_data

app:            ## open the HELIOS dashboard in the browser
	uv run streamlit run app/streamlit_app.py

train:          ## train the model and save it to models/
	uv run python -m src.train

predict:        ## use the saved model to predict on the test split
	uv run python -m src.predict

test:           ## run the tests
	uv run pytest

lint:           ## point out mistakes and messy code
	uv run ruff check .

format:         ## tidy up the code formatting automatically
	uv run ruff format .
	uv run ruff check --fix .

clean:          ## delete temporary files
	rm -rf .pytest_cache .ruff_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
