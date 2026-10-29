#!/usr/bin/env bash
for i in $(seq ${1:-10}); do
  aws lambda invoke --function-name demo \
    --cli-binary-format raw-in-base64-out --payload '{"itemId":"demo-001"}' \
    --query FunctionError --output text out.json
done
