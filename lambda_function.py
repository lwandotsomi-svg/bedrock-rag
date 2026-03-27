"""
Lambda handler for the RAG query API.
Receives a question via GET (?q=...) or POST ({"query": "..."}),
retrieves relevant document chunks from FAISS, and generates an answer
using Amazon Bedrock Titan Text Express.
"""

import json
import os

import boto3
import faiss
import numpy as np

REGION = os.environ.get("AWS_REGION", "us-east-1")
BUCKET_NAME = os.environ.get("BUCKET_NAME", "")
INDEX_S3_KEY = "faiss_index.bin"
META_S3_KEY = "metadatas.json"
LOCAL_INDEX = "/tmp/faiss_index.bin"
LOCAL_META = "/tmp/metadatas.json"
TOP_K = 3

s3 = boto3.client("s3", region_name=REGION)
bedrock = boto3.client("bedrock-runtime", region_name=REGION)

# Module-level cache — populated once per cold start.
_index = None
_metadatas: list[dict] = []


def _load_artifacts() -> None:
    global _index, _metadatas
    if _index is not None:
        return
    s3.download_file(BUCKET_NAME, INDEX_S3_KEY, LOCAL_INDEX)
    s3.download_file(BUCKET_NAME, META_S3_KEY, LOCAL_META)
    _index = faiss.read_index(LOCAL_INDEX)
    with open(LOCAL_META, "r", encoding="utf-8") as f:
        _metadatas = json.load(f)


try:
    _load_artifacts()
except Exception as exc:
    print(f"[WARN] Cold-start artifact load failed: {exc}")


def _embed(text: str) -> list[float]:
    resp = bedrock.invoke_model(
        modelId="amazon.titan-embed-text-v1",
        contentType="application/json",
        accept="application/json",
        body=json.dumps({"inputText": text}),
    )
    return json.loads(resp["body"].read())["embedding"]


def _retrieve(query: str) -> list[dict]:
    if _index is None or _index.ntotal == 0:
        return []
    vec = np.array([_embed(query)], dtype=np.float32)
    _, indices = _index.search(vec, TOP_K)
    return [_metadatas[i] for i in indices[0] if 0 <= i < len(_metadatas)]


def _generate(query: str, chunks: list[dict]) -> str:
    context = "\n\n".join(c["text"] for c in chunks)
    prompt = (
        "You are a helpful assistant. "
        "Answer the question using only the context provided. "
        "If the answer is not in the context, say you do not know.\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {query}\n"
        "Answer:"
    )
    resp = bedrock.invoke_model(
        modelId="amazon.titan-text-express-v1",
        contentType="application/json",
        accept="application/json",
        body=json.dumps(
            {
                "inputText": prompt,
                "textGenerationConfig": {
                    "maxTokenCount": 512,
                    "temperature": 0.7,
                    "stopSequences": [],
                },
            }
        ),
    )
    body = json.loads(resp["body"].read())
    return body["results"][0]["outputText"].strip()


def _response(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def lambda_handler(event: dict, context) -> dict:  # noqa: ANN001
    method = event.get("httpMethod", "")

    if method == "GET":
        params = event.get("queryStringParameters") or {}
        query = (params.get("q") or "").strip()
    elif method == "POST":
        try:
            body = json.loads(event.get("body") or "{}")
        except (json.JSONDecodeError, TypeError):
            return _response(400, {"error": "Invalid JSON body"})
        query = (body.get("query") or "").strip()
    else:
        return _response(405, {"error": "Method not allowed"})

    if not query:
        return _response(400, {"error": "Missing query. Use ?q= for GET or {\"query\":\"...\"} for POST."})

    try:
        _load_artifacts()
    except Exception as exc:
        return _response(503, {"error": "Index unavailable", "detail": str(exc)})

    chunks = _retrieve(query)
    if not chunks:
        return _response(200, {"answer": "No relevant information found.", "sources": []})

    answer = _generate(query, chunks)
    sources = sorted({c["source"] for c in chunks})
    return _response(200, {"answer": answer, "sources": sources})
