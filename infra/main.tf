resource "random_string" "iris" {
  length  = 8
  upper   = false
  special = false
}

locals {
  model_bucket_name = "model-${var.project_name}-${random_string.iris.result}"
}

resource "aws_s3_bucket" "iris" {
  bucket = local.model_bucket_name
}

resource "aws_s3_bucket_versioning" "iris" {
  bucket = aws_s3_bucket.iris.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "iris" {
  bucket = aws_s3_bucket.iris.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "iris" {
  bucket = aws_s3_bucket.iris.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_ownership_controls" "iris" {
  bucket = aws_s3_bucket.iris.id

  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "iris" {
  bucket = aws_s3_bucket.iris.id

  rule {
    id     = "expire-old-model-versions"
    status = "Enabled"

    filter {}

    noncurrent_version_expiration {
      noncurrent_days = 90
    }

    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }
  }
}
