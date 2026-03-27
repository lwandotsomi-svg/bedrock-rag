### Setup

#### Prerequisites
- AWS account with Bedrock model access enabled for `us-east-1`
- AWS CLI configured: `aws configure`
- Python 3.11+
- Terraform 1.3+
- Docker Desktop (for Lambda packaging)

---

### Step 1 — Ingest documents

Add your `.txt` files to the `documents/` folder, then run:

```powershell
# create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# install ingestion dependencies
pip install -r requirements-ingest.txt

# set your bucket name and run
$env:BUCKET_NAME = "your-unique-bucket-name"
python ingest.py
```

This will:
1. Chunk all `.txt` files in `documents/`
2. Generate embeddings with Bedrock Titan Embeddings
3. Build a FAISS index
4. Upload `faiss_index.bin` and `metadatas.json` to S3

---

### Step 2 — Package the Lambda function

```powershell
.\scripts\package.ps1
```

This uses Docker to produce `lambda_package.zip` compiled for the Lambda runtime.

---

### Step 3 — Deploy with Terraform

```powershell
cd terraform

# initialize providers
terraform init

# preview changes
terraform plan -var="bucket_name=your-unique-bucket-name"

# deploy
terraform apply -var="bucket_name=your-unique-bucket-name"
```

After apply, the API endpoint URL will be printed.

---

### Step 4 — Test the API

```powershell
# GET request
$endpoint = "https://<api-id>.execute-api.us-east-1.amazonaws.com/prod/query"
curl "$endpoint?q=What+is+RAG?"

# POST request
curl -X POST $endpoint `
  -H "Content-Type: application/json" `
  -d '{"query": "What is Amazon Bedrock?"}'
```

---

### Tear down

```powershell
cd terraform
terraform destroy -var="bucket_name=your-unique-bucket-name"
```
