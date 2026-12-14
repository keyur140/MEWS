# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
FROM python:3.13-slim
ENV PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1
WORKDIR /mews
COPY requirements.txt .
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 g++ && rm -rf /var/lib/apt/lists/* \
 && pip install -r requirements.txt
COPY . .
ENV PYTHONPATH=/mews/src
# The local AI runs on the host with Ollama. Start the container with:
#   docker run -e MEWS_OLLAMA_URL=http://host.docker.internal:11434 --add-host=host.docker.internal:host-gateway ...
EXPOSE 8501
CMD ["python", "-m", "mews", "all"]
