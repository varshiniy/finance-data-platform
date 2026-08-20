locals {
  domain_set = toset(var.domains)
}

#Landing buckets (raw ingest)

resource "aws_s3_bucket" "landing" {
  for_each = local.domain_set
  bucket   = "${each.key}-data-landing"

  tags = {
    Domain    = each.key
    Layer     = "landing"
    ManagedBy = "terraform"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "landing" {
  for_each = local.domain_set
  bucket   = aws_s3_bucket.landing[each.key].id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256" # SSE-S3
    }
  }
}

resource "aws_s3_bucket_versioning" "landing" {
  for_each = local.domain_set
  bucket   = aws_s3_bucket.landing[each.key].id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_public_access_block" "landing" {
  for_each = local.domain_set
  bucket   = aws_s3_bucket.landing[each.key].id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Landing data

resource "aws_s3_bucket_lifecycle_configuration" "landing" {
  for_each = local.domain_set
  bucket   = aws_s3_bucket.landing[each.key].id

  rule {
    id     = "expire-raw-landing"
    status = "Enabled"

    filter {}

    expiration {
      days = var.landing_expiration_days
    }

    noncurrent_version_expiration {
      noncurrent_days = 30
    }
  }
}

# Curated buckets (validated, transformed output)

resource "aws_s3_bucket" "curated" {
  for_each = local.domain_set
  bucket   = "${each.key}-data-curated"

  tags = {
    Domain    = each.key
    Layer     = "curated"
    ManagedBy = "terraform"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "curated" {
  for_each = local.domain_set
  bucket   = aws_s3_bucket.curated[each.key].id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_versioning" "curated" {
  for_each = local.domain_set
  bucket   = aws_s3_bucket.curated[each.key].id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_public_access_block" "curated" {
  for_each = local.domain_set
  bucket   = aws_s3_bucket.curated[each.key].id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Curated Data

resource "aws_s3_bucket_lifecycle_configuration" "curated" {
  for_each = local.domain_set
  bucket   = aws_s3_bucket.curated[each.key].id

  rule {
    id     = "transition-curated-storage-class"
    status = "Enabled"

    filter {}

    transition {
      days          = var.curated_transition_days
      storage_class = "STANDARD_IA"
    }

    noncurrent_version_expiration {
      noncurrent_days = 90
    }
  }
}