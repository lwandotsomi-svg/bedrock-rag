variable "aws_region" {
  description = "AWS region to deploy resources into."
  type        = string
  default     = "us-east-1"
}

variable "bucket_name" {
  description = "Globally unique S3 bucket name for FAISS index artifacts."
  type        = string
}

variable "lambda_timeout" {
  description = "Lambda execution timeout in seconds."
  type        = number
  default     = 60
}

variable "lambda_memory_mb" {
  description = "Lambda memory allocation in MB."
  type        = number
  default     = 1024
}

variable "lambda_zip_path" {
  description = "Path to the Lambda deployment zip file."
  type        = string
  default     = "../lambda_package.zip"
}

variable "api_stage_name" {
  description = "API Gateway deployment stage name."
  type        = string
  default     = "prod"
}
