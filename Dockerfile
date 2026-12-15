FROM python:3.13-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends tzdata && rm -rf /var/lib/apt/lists/* && useradd --create-home --uid 10001 lab && mkdir /state && chown lab:lab /state
COPY index.html /app/index.html
COPY tools/market_data.py tools/market_journal.py tools/factor_data.py tools/nefin_market.py tools/prospective.py tools/audit_prospective.py tools/serve_market.py /app/tools/
COPY data/b3-seed.json data/prospective-registration.json /app/data/
USER lab
EXPOSE 8000
CMD ["python","-u","tools/serve_market.py","--cache","/state/market-cache.json","--container-listen"]
