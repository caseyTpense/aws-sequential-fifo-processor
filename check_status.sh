#!/bin/bash
# Quick status check for sequential execution

echo "=== Sequential Execution Status ==="
echo ""

# Count executions by status
echo "Step Functions Executions (today):"
aws stepfunctions list-executions \
  --state-machine-arn arn:aws:states:us-east-2:499011538627:stateMachine:fifo-durable-workflow \
  --region us-east-2 \
  --max-results 50 \
  --output json | jq -r '
    .executions[] | 
    select(.startDate > "2026-02-06") | 
    .status' | sort | uniq -c

echo ""
echo "Current Execution (DynamoDB):"
aws dynamodb get-item \
  --table-name fifo-execution-tracker \
  --key '{"messageGroupId": {"S": "test-group"}}' \
  --region us-east-2 \
  --output json | jq -r '
    if .Item then
      "  Name: " + .Item.executionName.S + "\n" +
      "  Status: " + .Item.status.S + "\n" +
      "  Started: " + .Item.startTime.S
    else
      "  No active execution"
    end'

echo ""
echo "Queue Status:"
aws sqs get-queue-attributes \
  --queue-url "https://sqs.us-east-2.amazonaws.com/499011538627/fifo-durable-test-east2.fifo" \
  --attribute-names ApproximateNumberOfMessages ApproximateNumberOfMessagesNotVisible \
  --region us-east-2 \
  --output json | jq -r '
    "  Messages in queue: " + .Attributes.ApproximateNumberOfMessages + "\n" +
    "  Messages in flight: " + .Attributes.ApproximateNumberOfMessagesNotVisible'
