FROM python:3.13-slim AS build
COPY . /src
RUN pip wheel --no-cache-dir --wheel-dir /wheels /src

FROM python:3.13-slim
COPY --from=build /wheels /wheels
RUN pip install --no-cache-dir --no-index --find-links /wheels aman-demining && rm -rf /wheels \
    && useradd --system --uid 10001 aman
USER 10001
ENV PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
ENTRYPOINT ["aman"]
CMD ["serve", "--host", "0.0.0.0"]
