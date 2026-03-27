output "api_endpoint" {
  description = "Base URL for the deployed query API."
  value       = "https://${aws_api_gateway_rest_api.rag.id}.execute-api.${var.aws_region}.amazonaws.com/${var.api_stage_name}/query"
}

output "s3_bucket_name" {
  description = "S3 bucket holding FAISS index artifacts."
  value       = aws_s3_bucket.index.id
}

output "lambda_function_name" {
  description = "Name of the deployed Lambda function."
  value       = aws_lambda_function.rag.function_name
}
