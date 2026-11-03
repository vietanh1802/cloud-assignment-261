#!/usr/bin/env bash
fn=demo
table=$(aws lambda get-function-configuration --function-name $fn --query Environment.Variables.TABLE_NAME --output text)
aws lambda update-function-configuration --function-name $fn \
  --environment "Variables={TABLE_NAME=$table,ERROR_RATE=${1:-0},LATENCY_MS=${2:-0}}" \
  --query Environment.Variables --output text
aws lambda wait function-updated --function-name $fn
