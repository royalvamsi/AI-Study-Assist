# Retrieval

Text extraction retains PDF page and slide numbers, OCR flags and stable chunk references per upload. DOCX and text use one logical page. Windows contain up to 210 words with 30 words of overlap. A user can inspect the extracted page from each source chip.

Default BM25 retrieval scores authorized chunks. Optional HYBRID=1 requires pip install -r backend/requirements-semantic.txt and available model downloads. It fuses dense and lexical lists with reciprocal rank fusion, then reranks the top 16 candidates. This path initializes legacy Chroma but computes dense vectors on demand. It has not been performance-tested.

Only matching passage IDs are cached, for five minutes across at most 256 keys. Keys include owner, query, ordered chunk IDs, hybrid flag, version and depth. Lookup resolves IDs against the authorized records for the current request.

Reference checks flag out-of-range citations. The answer view also flags numbers that do not occur verbatim in the referenced text. This can flag valid calculations. They cannot prove factual support. Practice generation additionally checks literal quotations. The system has no calibrated answer-confidence metric. Avoid treating citations alone as evidence of faithfulness.
