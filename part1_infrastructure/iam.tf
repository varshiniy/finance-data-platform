#IAM RBAC
data "aws_iam_policy_document" "assume_role" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

#data_engineer: full access across ALL domain buckets

resource "aws_iam_role" "data_engineer" {
  name               = "data_engineer"
  assume_role_policy = data.aws_iam_policy_document.assume_role.json
}

data "aws_iam_policy_document" "data_engineer_policy" {
  statement {
    sid     = "FullAccessAllDomainBuckets"
    effect  = "Allow"
    actions = ["s3:*"]
    resources = concat(
      [for d in var.domains : "arn:aws:s3:::${d}-data-landing"],
      [for d in var.domains : "arn:aws:s3:::${d}-data-landing/*"],
      [for d in var.domains : "arn:aws:s3:::${d}-data-curated"],
      [for d in var.domains : "arn:aws:s3:::${d}-data-curated/*"],
    )
  }
}

resource "aws_iam_policy" "data_engineer" {
  name   = "data_engineer_full_access"
  policy = data.aws_iam_policy_document.data_engineer_policy.json
}

resource "aws_iam_role_policy_attachment" "data_engineer" {
  role       = aws_iam_role.data_engineer.name
  policy_arn = aws_iam_policy.data_engineer.arn
}

#finance_analyst: read-only, finance curated bucket only

resource "aws_iam_role" "finance_analyst" {
  name               = "finance_analyst"
  assume_role_policy = data.aws_iam_policy_document.assume_role.json
}

data "aws_iam_policy_document" "finance_analyst_policy" {
  statement {
    sid    = "ReadOnlyFinanceCurated"
    effect = "Allow"
    actions = [
      "s3:GetObject",
      "s3:ListBucket",
      "s3:GetBucketLocation",
    ]
    resources = [
      "arn:aws:s3:::finance-data-curated",
      "arn:aws:s3:::finance-data-curated/*",
    ]
  }

  statement {
    sid    = "DenyWrites"
    effect = "Deny"
    actions = [
      "s3:PutObject",
      "s3:DeleteObject",
      "s3:DeleteBucket",
    ]
    resources = [
      "arn:aws:s3:::finance-data-curated",
      "arn:aws:s3:::finance-data-curated/*",
    ]
  }
}

resource "aws_iam_policy" "finance_analyst" {
  name   = "finance_analyst_read_only"
  policy = data.aws_iam_policy_document.finance_analyst_policy.json
}

resource "aws_iam_role_policy_attachment" "finance_analyst" {
  role       = aws_iam_role.finance_analyst.name
  policy_arn = aws_iam_policy.finance_analyst.arn
}

