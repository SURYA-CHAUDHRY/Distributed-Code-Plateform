FROM python:3.12-slim

RUN useradd -m -u 1000 runner && \
    mkdir -p /code && \
    chown runner:runner /code

WORKDIR /code

USER runner

# Default command overridden by worker at runtime
CMD ["python", "/code/main.py"]
