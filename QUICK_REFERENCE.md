# Quick Reference Card

## Deploy

```bash
aws cloudformation create-stack \
  --stack-name fifo-sequential-processor \
  --template-body file://cloudformation-template.yaml \
  --parameters ParameterKey=WaitTimeMinutes,ParameterValue=35 \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-east-2
```

## Test

```bash
python3 test_deployment.py fifo-sequential-processor 3 us-east-2
```

## Monitor

```bash
# Lambda logs
aws logs tail /aws/lambda/fifo-sfn-trigger --follow --region us-east-2

# Step Functions executions
aws stepfunctions list-executions \
  --state-machine-arn $(aws cloudformation describe-stacks \
    --stack-name fifo-sequential-processor \
    --query 'Stacks[0].Outputs[?OutputKey==`StateMachineArn`].OutputValue' \
    --output text --region us-east-2) \
  --region us-east-2

# DynamoDB tracking
aws dynamodb scan --table-name fifo-execution-tracker --region us-east-2
```

## Send Messages (Python)

```python
import boto3, json
sqs = boto3.client('sqs', region_name='us-east-2')
queue_url = 'YOUR_QUEUE_URL'

sqs.send_message(
    QueueUrl=queue_url,
    MessageBody=json.dumps({'id': 1, 'data': 'test'}),
    MessageGroupId='test-group'
)
```

## Send Messages (CLI)

```bash
aws sqs send-message \
  --queue-url YOUR_QUEUE_URL \
  --message-body '{"id":1,"data":"test"}' \
  --message-group-id test-group \
  --region us-east-2
```

## Cleanup

```bash
aws cloudformation delete-stack \
  --stack-name fifo-sequential-processor \
  --region us-east-2
```

## Key Metrics

- **Wait time per message**: 35 minutes (configurable)
- **Gap between messages**: ~1 minute (Lambda processing)
- **Cost per 100 messages**: ~$0.01
- **Max wait time**: Up to 1 year (Step Functions limit)

## Architecture

```
SQS FIFO → Lambda (concurrency=1) → DynamoDB (check previous)
                                          ↓
                                    Step Functions
                                          ↓
                                    Wait 35 minutes
                                          ↓
                                       Complete
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Messages not processing | Check Lambda logs |
| Concurrent executions | Verify Lambda concurrency=1 |
| Long gaps | Check Lambda timeout |
| Failed executions | Review Step Functions history |

## Resources Created

- SQS FIFO Queue: `fifo-durable-test.fifo`
- DynamoDB: `fifo-execution-tracker`
- Lambda: `fifo-sfn-trigger`, `fifo-step-processor`
- Step Functions: `fifo-durable-workflow`
- IAM Roles: 3 roles with minimal permissions

## Customization

**Change wait time**: Update `WaitTimeMinutes` parameter
**Modify processing**: Edit `ProcessorFunction` code
**Multiple groups**: Use different `MessageGroupId` values
