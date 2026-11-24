FROM python:3.12-slim
WORKDIR /workspace
COPY pyproject.toml requirements.json ./
COPY src/ src/
COPY tests/ tests/
COPY tools/ tools/
RUN pip install --no-cache-dir -e '.[test]'
CMD ["sh", "-c", "python -m pytest --junitxml=reports/junit.xml --cov=diagnostic_workflow --cov-branch --cov-report=term-missing && python tools/check_mutants.py && python tools/check_reporting.py"]
