# Pipeline Python de coleta e anotação do dataset. O código e as saídas ficam em volume (./ montado em /app),
# então os CSVs/planilhas gerados aparecem no repositório e as dependências vivem só na imagem.
FROM python:3.13-slim
WORKDIR /app
COPY lupa_pipeline/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
ENV PYTHONIOENCODING=utf-8 PYTHONUNBUFFERED=1
ENTRYPOINT ["python", "-m"]
CMD ["lupa_pipeline.run_pipeline", "--help"]
