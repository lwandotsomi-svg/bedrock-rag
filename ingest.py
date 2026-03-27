"""
Offline ingestion script.
Run locally to chunk documents, generate embeddings, and upload the FAISS index to S3.

Usage:
    pip install -r requirements-ingest.txt
    BUCKET_NAME=<your-bucket> python ingest.py
"""

import json
import os

import boto3
import faiss
import numpy as np
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import DirectoryLoader, TextLoader

REGION = os.environ.get("AWS_REGION", "us-east-1")
BUCKET_NAME = os.environ["BUCKET_NAME"]
DOCUMENTS_DIR = os.environ.get("DOCUMENTS_DIR", "./documents")
CHUNK_SIZE = int(os.environ.get("CHUNK_SIZE", "500"))
CHUNK_OVERLAP = int(os.environ.get("CHUNK_OVERLAP", "50"))
EMBEDDING_DIMENSION = 1536  # amazon.titan-embed-text-v1

bedrock = boto3.client("bedrock-runtime", region_name=REGION)
s3 = boto3.client("s3", region_name=REGION)


def get_embedding(text: str) -> list[float]:
    response = bedrock.invoke_model(
        modelId="amazon.titan-embed-text-v1",
        contentType="application/json",
        accept="application/json",
        body=json.dumps({"inputText": text}),
    )
    return json.loads(response["body"].read())["embedding"]


def main() -> None:
    loader = DirectoryLoader(DOCUMENTS_DIR, glob="**/*.txt", loader_cls=TextLoader)
    docs = loader.load()
    if not docs:
        raise SystemExit(f"No .txt documents found in {DOCUMENTS_DIR}")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )
    chunks = splitter.split_documents(docs)
    print(f"Loaded {len(docs)} document(s), split into {len(chunks)} chunks.")

    index = faiss.IndexFlatL2(EMBEDDING_DIMENSION)
    metadatas: list[dict] = []

    for i, chunk in enumerate(chunks):
        print(f"  Embedding {i + 1}/{len(chunks)}: {chunk.metadata.get('source', '')}")
        embedding = get_embedding(chunk.page_content)
        index.add(np.array([embedding], dtype=np.float32))
        metadatas.append(
            {
                "text": chunk.page_content,
                "source": os.path.basename(chunk.metadata.get("source", "")),
            }
        )

    faiss.write_index(index, "faiss_index.bin")
    with open("metadatas.json", "w", encoding="utf-8") as f:
        json.dump(metadatas, f, ensure_ascii=False, indent=2)

    print(f"\nIndex built: {index.ntotal} vectors.")
    print(f"Uploading to s3://{BUCKET_NAME} ...")
    s3.upload_file("faiss_index.bin", BUCKET_NAME, "faiss_index.bin")
    s3.upload_file("metadatas.json", BUCKET_NAME, "metadatas.json")
    print("Done.")


if __name__ == "__main__":
    main()
